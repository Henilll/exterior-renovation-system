import json
import shutil
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request, Response, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import select, func, text, delete as sql_delete
from sqlalchemy.orm import Session, object_session
from . import config, models as M, schemas as S, security
from .db import db, Session as SessionLocal, Base, engine as db_engine
from .services import storage, visual, engine, report, detection
from .seed import seed_catalogue, sample_project
import io

app=FastAPI(title="RenovaScope API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=config.ALLOWED_ORIGINS,allow_credentials=True,allow_methods=["GET","POST","PATCH","PUT","DELETE"],allow_headers=["Content-Type","Authorization"])

@app.on_event("startup")
def startup():
    # Local bootstrap; production deployments run Alembic before starting.
    if config.ENV != "production": Base.metadata.create_all(db_engine)
    if config.ENV != "production":
        with SessionLocal() as s: seed_catalogue(s)

@app.middleware("http")
async def origin_guard(request, call_next):
    origin=request.headers.get("origin")
    if request.method in ("POST","PUT","PATCH","DELETE") and origin and origin not in config.ALLOWED_ORIGINS:
        return Response("Origin not allowed",status_code=403)
    return await call_next(request)

_hits=defaultdict(deque)
_lock=threading.Lock()
def limit(key, count=5, seconds=60):
    if config.VERCEL:
        import hashlib
        digest = hashlib.sha256(f"{key}:{seconds}".encode()).hexdigest()
        window = int(time.time()) // seconds * seconds
        with db_engine.begin() as connection:
            hits = connection.execute(text("""
                INSERT INTO rate_limits (key, window_start, hits) VALUES (:key, :window, 1)
                ON CONFLICT (key) DO UPDATE SET
                  hits = CASE WHEN rate_limits.window_start = EXCLUDED.window_start
                         THEN rate_limits.hits + 1 ELSE 1 END,
                  window_start = EXCLUDED.window_start
                RETURNING hits
            """), {"key": digest, "window": window}).scalar_one()
        if hits > count: raise HTTPException(429,"Too many requests. Try again shortly.")
        return
    with _lock:
        q=_hits[key]; t=time.monotonic()
        while q and q[0]<t-seconds: q.popleft()
        if len(q)>=count: raise HTTPException(429,"Too many requests. Try again shortly.")
        q.append(t)

def owned(s, user, pid):
    p=s.get(M.Project,pid)
    if not p or p.user_id!=user.id: raise HTTPException(404,"Project not found")
    return p

def region(s,p,rid):
    r=s.get(M.Region,rid)
    if not r or r.project_id!=p.id: raise HTTPException(404,"Region not found")
    return r

def touch(p, action="Project updated"):
    p.updated_at=M.now()
    object_session(p).add(M.Activity(project_id=p.id,action=action))
def material(s,user,mid):
    m=s.get(M.Material,mid)
    if not m or m.owner_id not in (None,user.id): raise HTTPException(404,"Material not found")
    return m

def mat_out(m):
    return {k:getattr(m,k) for k in ("id","name","category","description","color","unit","coverage","rate","labour","wastage","available","owner_id")} | {"has_texture":bool(m.texture)}

def region_out(r):
    a=r.assignment
    return {"id":r.id,"image_id":r.image_id,"label":r.label,"points":r.points,"confirmed":r.confirmed,
        "assignment":({"material_id":a.material_id,"color":a.color,"opacity":a.opacity} if a else None),
        "measurement":({"inputs":r.measurement.inputs,"result":r.measurement.result} if r.measurement else None)}

def current_estimate(p, settings):
    rows=[]
    for r in p.regions:
        if not r.confirmed or not r.assignment: continue
        if not r.measurement: raise HTTPException(422,f"Add a measurement for {r.label}")
        rows.append((r,r.assignment.material,r.measurement))
    if not rows: raise HTTPException(422,"Assign materials and measurements to confirmed regions first")
    return engine.estimate(rows,settings)

def is_stale(p, e):
    try: return current_estimate(p,e.settings) != e.result
    except HTTPException: return True

def inferred_reference(regs):
    ref=door_reference(regs)
    if ref: return ref,"ft"
    window=next((r for r in regs if r.label.lower() in ("window","window glass")),None)
    wall=next((r for r in regs if "wall" in r.label.lower()),None)
    target=window or wall
    if target:
        xs=[pt[0] for pt in target.points];ys=[pt[1] for pt in target.points]
        box=[min(xs),min(ys),max(xs),max(ys)]
        if box[2]-box[0]>=.002 and box[3]-box[1]>=.002:
            return {"box":box,"width":4 if window else 30,"height":4 if window else 12,
                    "source":"an assumed 4 × 4 ft window" if window else "an assumed 30 × 12 ft wall"},"ft"
    return {"box":[0,0,1,1],"width":30,"height":20,
            "source":"an assumed 30 × 20 ft image extent"},"ft"


def ensure_estimate_measurements(s,p):
    """Fill missing dimensions for assigned surfaces using a shared, disclosed scale."""
    s.flush();s.expire(p,["regions"])
    image_ids={r.image_id for r in p.regions if r.confirmed and r.assignment}
    for image_id in image_ids:
        regs=[r for r in p.regions if r.image_id==image_id and r.confirmed]
        existing=next((r.measurement for r in regs if r.measurement and r.measurement.inputs.get("method")=="auto"),None)
        if existing:
            ref=existing.inputs.get("reference",{});unit=existing.inputs.get("unit","ft")
            try: engine.automatic_measurements(regs,ref,unit)
            except HTTPException: ref,unit=inferred_reference(regs)
        else: ref,unit=inferred_reference(regs)
        results=engine.automatic_measurements(regs,ref,unit)
        for r in regs:
            result=results[r.id]
            if not r.measurement:
                inputs={"region_id":r.id,"method":"auto","unit":unit,"area_unit":"sqft",
                        "width":0,"height":0,"openings":0,"perimeter":0,"segments":[],"reference":ref}
                s.add(M.Measurement(project_id=p.id,region_id=r.id,inputs=inputs,result=result))
            elif r.measurement.inputs.get("method")=="auto":
                r.measurement.result=result
            else:
                # Keep manually entered dimensions. Supply a missing width or area for pricing.
                saved=dict(r.measurement.result)
                if not saved.get("length_m"):
                    inputs=r.measurement.inputs
                    if inputs.get("method")=="wall" and inputs.get("width",0)>0 and inputs.get("unit") in engine.LENGTH:
                        saved["estimated_width_m"]=inputs["width"]*engine.LENGTH[inputs["unit"]]
                    else:
                        saved["estimated_width_m"]=result["estimated_width_m"]
                if not saved.get("net_sqm"):
                    saved["estimated_area_sqm"]=result["estimated_area_sqm"]
                r.measurement.result=saved
    s.flush();s.expire_all()


def refresh_estimate(s,p):
    """Save updated costs when every assigned region has a measurement."""
    ensure_estimate_measurements(s,p)
    s.flush();s.expire(p,["regions","estimates"])
    previous=p.estimates[-1] if p.estimates else None
    settings=previous.settings if previous else {}
    try: result=current_estimate(p,settings)
    except HTTPException: return
    if previous and previous.result==result: return
    s.add(M.Estimate(project_id=p.id,settings=settings,result=result,
        items=[M.EstimateItem(data=i) for i in result["items"]]))
    s.flush();s.expire(p,["estimates"])


def project_out(p, detail=False):
    d={k:getattr(p,k) for k in ("id","name","description","house_type","location","customer","status","sample","created_at","updated_at")}
    d.update(image_count=len(p.images),region_count=len(p.regions),estimate_count=len(p.estimates),
        cover=(p.images[-1].processed if p.images else None))
    if detail:
        d.update(images=[{"id":i.id,"original":i.original,"processed":i.processed,"width":i.width,"height":i.height} for i in p.images],
            regions=[region_out(r) for r in p.regions],
            designs=[{"id":x.id,"image_id":x.image_id,"path":x.path,"method":x.method,"instructions":x.instructions,"selected":x.selected,"created_at":x.created_at} for x in p.designs],
            estimate=({"id":p.estimates[-1].id,"settings":p.estimates[-1].settings,"result":p.estimates[-1].result,"stale":is_stale(p,p.estimates[-1])} if p.estimates else None))
    return d

@app.get("/api/health")
def health(): return {"status":"ok","max_upload_bytes":config.MAX_UPLOAD,"ai":config.ai_ready(),"ai_provider":"local","vision_provider":config.detection_provider() if config.detection_provider() in ("gemini","groq") else "none","preview_mode":"inpaint" if config.LOCAL_INPAINT else "simulation","segmentation":config.local_detection_ready(),"detection":config.detection_ready(),"detection_provider":config.detection_provider(),"demo":config.DEMO_MODE,"public_workspace":config.PUBLIC_WORKSPACE}

@app.post("/api/auth/guest")
def guest(response:Response,request:Request,s:Session=Depends(db)):
    if not (config.DEMO_MODE or config.PUBLIC_WORKSPACE): raise HTTPException(403,"Guest workspace disabled")
    limit("guest:"+str(request.client.host),30,60)
    u=M.User(name="Guest workspace",role="guest");s.add(u);s.commit()
    if config.DEMO_MODE and not config.PUBLIC_WORKSPACE:
        sample_project(s,u)
    return security.issue(u,response)

@app.post("/api/auth/register")
def register(body:S.Credentials,response:Response,request:Request,s:Session=Depends(db)):
    limit("register:"+str(request.client.host),15,60)
    if not body.name.strip(): raise HTTPException(422,"Name is required")
    if s.scalar(select(M.User).where(M.User.email==body.email)): raise HTTPException(409,"Email already registered")
    # Upgrade a guest in place so their existing projects remain owned by them.
    u=None
    try:
        import jwt
        token=request.cookies.get("studio_session","")
        payload=jwt.decode(token,config.SECRET,algorithms=["HS256"])
        candidate=s.get(M.User,payload["sub"])
        if candidate and candidate.role=="guest": u=candidate
    except (jwt.PyJWTError,KeyError): pass
    if not u: u=M.User();s.add(u)
    u.name=body.name.strip();u.email=body.email;u.password_hash=security.hash_password(body.password);u.role="user"
    s.commit()
    return security.issue(u,response)

@app.post("/api/auth/login")
def login(body:S.Credentials,response:Response,request:Request,s:Session=Depends(db)):
    limit("login:"+str(request.client.host),15,60)
    u=s.scalar(select(M.User).where(M.User.email==body.email))
    if not u or not security.check_password(body.password,u.password_hash): raise HTTPException(401,"Invalid email or password")
    return security.issue(u,response)

@app.post("/api/auth/logout")
def logout(response:Response):
    response.delete_cookie("studio_session",path="/");return {"ok":True}

@app.get("/api/auth/me")
def me(u:M.User=Depends(security.current)):
    return {"id":u.id,"name":u.name,"email":u.email,"role":u.role}

@app.get("/api/projects")
def projects(q:str="",status:str="",offset:int=0,limit_count:int=30,u:M.User=Depends(security.current),s:Session=Depends(db)):
    allp=list(s.scalars(select(M.Project).where(M.Project.user_id==u.id).order_by(M.Project.updated_at.desc())))
    filtered=[p for p in allp if q.lower() in (p.name+" "+p.location).lower() and (not status or p.status==status)]
    stats={"projects":len(allp),"drafts":sum(p.status=="Draft" for p in allp),"estimates":sum(bool(p.estimates) for p in allp),"in_progress":sum(p.status=="In progress" for p in allp)}
    return {"items":[project_out(p) for p in filtered[max(offset,0):max(offset,0)+min(max(limit_count,1),100)]],"total":len(filtered),"stats":stats}

@app.get("/api/activity")
def activity(u:M.User=Depends(security.current),s:Session=Depends(db)):
    rows=s.execute(select(M.Activity,M.Project.name).join(M.Project,M.Activity.project_id==M.Project.id)
        .where(M.Project.user_id==u.id).order_by(M.Activity.created_at.desc()).limit(8))
    return [{"id":a.id,"project_id":a.project_id,"project_name":name,"action":a.action,"created_at":a.created_at} for a,name in rows]

@app.post("/api/projects",status_code=201)
def create(body:S.ProjectInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=M.Project(user_id=u.id,**body.model_dump());s.add(p);s.flush();touch(p,"Project created");s.commit()
    return project_out(p,True)

@app.get("/api/projects/{pid}")
def get_project(pid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    return project_out(owned(s,u,pid),True)

@app.patch("/api/projects/{pid}")
def update(pid:str,body:S.ProjectInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    for k,v in body.model_dump().items(): setattr(p,k,v)
    touch(p);s.commit();return project_out(p,True)

def files(p):
    return [n for i in p.images for n in (i.original,i.processed)]+[d.path for d in p.designs]

@app.delete("/api/projects/{pid}")
def delete(pid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);names=files(p);s.execute(sql_delete(M.Project).where(M.Project.id==pid));s.commit();storage.remove(names)
    return {"ok":True}

@app.post("/api/projects/{pid}/duplicate")
def duplicate(pid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    n=M.Project(user_id=u.id,name=(p.name+" (copy)")[:160],description=p.description,house_type=p.house_type,location=p.location,customer=p.customer,status="Draft")
    s.add(n);s.flush(); mapping={}
    for im in p.images:
        def copy(name): return storage.save_bytes(storage.path(name).read_bytes(),Path(name).suffix)
        ni=M.ProjectImage(project_id=n.id,original=copy(im.original),processed=copy(im.processed),width=im.width,height=im.height)
        s.add(ni);s.flush();mapping[im.id]=ni.id
    for r in p.regions:
        nr=M.Region(project_id=n.id,image_id=mapping[r.image_id],label=r.label,points=r.points,confirmed=r.confirmed)
        s.add(nr);s.flush()
        if r.assignment: nr.assignment=M.Assignment(material_id=r.assignment.material_id,color=r.assignment.color,opacity=r.assignment.opacity)
        if r.measurement: s.add(M.Measurement(project_id=n.id,region_id=nr.id,inputs=r.measurement.inputs,result=r.measurement.result))
    for d in p.designs:
        s.add(M.Design(project_id=n.id,image_id=mapping.get(d.image_id),path=copy(d.path),method=d.method,instructions=d.instructions,selected=d.selected))
    # Estimates refer to region IDs; regenerate after duplication.
    touch(n,"Project duplicated");s.commit();return project_out(n,True)

@app.post("/api/projects/{pid}/images")
async def image_upload(pid:str,background:BackgroundTasks,file:UploadFile=File(...),u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    data=await file.read(config.MAX_UPLOAD+1)
    info=storage.upload(data)
    im=M.ProjectImage(project_id=p.id,**info);s.add(im);touch(p,"Photo uploaded");s.commit()
    if config.detection_ready():
        try:
            limit("detect:"+u.id,4,60)
            queue_detection(s,p,im.id,background)
        except HTTPException as exc:
            if exc.status_code!=429: raise
    return project_out(p,True)

def queue_detection(s,p,image_id,background):
    if not config.detection_ready():
        raise HTTPException(503,"Configure Gemini or Groq, or install backend/requirements-local-ai.txt for local detection.")
    if not any(i.id==image_id for i in p.images): raise HTTPException(404,"Image not found")
    existing=latest_detection(s,p.id,image_id)
    if existing and existing.status in ("queued","running"): return existing
    j=M.Job(project_id=p.id,kind="detection",result={"image_id":image_id})
    s.add(j);s.commit()
    schedule_job(background,s,j,p.id,"detection","")
    return j

def latest_detection(s,pid,image_id):
    jobs=s.scalars(select(M.Job).where(M.Job.project_id==pid,M.Job.kind=="detection").order_by(M.Job.created_at.desc()))
    return next((j for j in jobs if j.result and j.result.get("image_id")==image_id),None)

@app.post("/api/projects/{pid}/detection")
def start_detection(pid:str,body:S.DetectionRequest,background:BackgroundTasks,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);limit("detect:"+u.id,4,60)
    j=queue_detection(s,p,body.image_id,background)
    return {"id":j.id,"status":j.status}

@app.get("/api/projects/{pid}/detection")
def get_detection(pid:str,image_id:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not any(i.id==image_id for i in p.images): raise HTTPException(404,"Image not found")
    j=latest_detection(s,pid,image_id)
    return {"id":j.id,"status":j.status,"result":j.result,"error":j.error} if j else None

@app.post("/api/projects/{pid}/detection/{jid}/{decision}")
def decide_detection(pid:str,jid:str,decision:str,body:S.DetectionDecision,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);j=s.get(M.Job,jid)
    if not j or j.project_id!=pid or j.kind!="detection" or j.status!="completed":
        raise HTTPException(404,"Detection not found")
    if decision not in ("confirm","dismiss"): raise HTTPException(422,"Invalid decision")
    result=dict(j.result or {});proposals=result.get("proposals",[]);done=set(result.get("reviewed",[]))
    if any(i<0 or i>=len(proposals) for i in body.indices): raise HTTPException(422,"Invalid outline index")
    for i in set(body.indices)-done:
        if decision=="confirm":
            prop=proposals[i]
            edit=body.overrides.get(i,{})
            from pydantic import ValidationError
            try:
                validated=S.RegionInput(image_id=result["image_id"],label=edit.get("label",prop["label"]),
                    points=edit.get("points",prop["points"]),confirmed=True)
            except ValidationError:
                raise HTTPException(422,"Invalid adjusted outline.")
            proposals[i]={**prop,"label":validated.label,"points":validated.points}
            s.add(M.Region(project_id=pid,**validated.model_dump()))
        done.add(i)
    result["reviewed"]=sorted(done);j.result=result
    if decision=="confirm":
        s.flush();s.expire(p,["regions"])
        regs=[r for r in p.regions if r.image_id==result["image_id"] and r.confirmed]
        if not refresh_auto_measure(s,p,result["image_id"]):
            ref=door_reference(regs)
            if ref: apply_auto_measure(s,p,regs,ref,"ft")
    if decision=="confirm": refresh_estimate(s,p)
    touch(p,"Outlines reviewed");s.commit();s.expire_all()
    return project_out(p,True)

@app.get("/api/projects/{pid}/media/{name}")
def media(pid:str,name:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if name not in files(p): raise HTTPException(404,"Image not found")
    return FileResponse(storage.path(name),headers={"Cache-Control":"private, max-age=3600"})

@app.post("/api/projects/{pid}/regions")
def add_region(pid:str,body:S.RegionInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not any(i.id==body.image_id for i in p.images): raise HTTPException(404,"Image not found")
    s.add(M.Region(project_id=pid,**body.model_dump()))
    if not refresh_auto_measure(s,p,body.image_id):
        regs=[r for r in p.regions if r.image_id==body.image_id and r.confirmed]
        ref=door_reference(regs)
        if ref: apply_auto_measure(s,p,regs,ref,"ft")
    refresh_estimate(s,p);touch(p,"Region confirmed");s.commit();s.expire_all()
    return project_out(p,True)

@app.patch("/api/projects/{pid}/regions/{rid}")
def edit_region(pid:str,rid:str,body:S.RegionInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);r=region(s,p,rid)
    if body.image_id!=r.image_id: raise HTTPException(422,"Region image cannot change")
    for k,v in body.model_dump().items(): setattr(r,k,v)
    if r.measurement and r.measurement.inputs.get("method")=="reference":
        im=s.get(M.ProjectImage,r.image_id)
        r.measurement.result=engine.measure(r.measurement.inputs,r.points,(im.width,im.height))
    refresh_auto_measure(s,p,r.image_id)
    refresh_estimate(s,p)
    touch(p,"Region updated");s.commit();s.expire_all();return project_out(p,True)

@app.delete("/api/projects/{pid}/regions/{rid}")
def delete_region(pid:str,rid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);r=region(s,p,rid)
    if r.measurement: s.delete(r.measurement);s.flush()
    image_id=r.image_id
    s.delete(r);refresh_auto_measure(s,p,image_id);refresh_estimate(s,p);touch(p,"Region deleted");s.commit();s.expire_all()
    return project_out(p,True)

@app.get("/api/materials")
def materials(u:M.User=Depends(security.current),s:Session=Depends(db)):
    return [mat_out(m) for m in s.scalars(select(M.Material).where((M.Material.owner_id==None)|(M.Material.owner_id==u.id)).order_by(M.Material.category))]

@app.post("/api/materials")
def add_material(body:S.MaterialInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    m=M.Material(owner_id=u.id,**body.model_dump());s.add(m);s.commit();return mat_out(m)

@app.patch("/api/materials/{mid}")
def edit_material(mid:str,body:S.MaterialInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    m=material(s,u,mid)
    if m.owner_id!=u.id: raise HTTPException(403,"Copy a catalogue material to customize its rates")
    for k,v in body.model_dump().items(): setattr(m,k,v)
    projects=s.scalars(select(M.Project).where(M.Project.user_id==u.id).join(M.Region,M.Region.project_id==M.Project.id)
        .join(M.Assignment,M.Assignment.region_id==M.Region.id).where(M.Assignment.material_id==mid).distinct()).all()
    for p in projects: refresh_estimate(s,p);touch(p,"Material rates updated")
    s.commit();return mat_out(m)

@app.delete("/api/materials/{mid}")
def delete_material(mid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    m=material(s,u,mid)
    if m.owner_id!=u.id: raise HTTPException(403,"Shared catalogue materials cannot be deleted")
    if s.scalar(select(M.Assignment).where(M.Assignment.material_id==mid)): raise HTTPException(409,"Material is assigned to a region")
    name=m.texture;s.delete(m);s.commit()
    if name: storage.remove([name])
    return {"ok":True}

@app.get("/api/materials/{mid}/texture")
def get_texture(mid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    m=material(s,u,mid)
    if not m.texture: raise HTTPException(404,"Material has no texture.")
    return FileResponse(storage.path(m.texture),media_type="image/png")


@app.post("/api/materials/{mid}/texture")
async def texture(mid:str,file:UploadFile=File(...),u:M.User=Depends(security.current),s:Session=Depends(db)):
    m=material(s,u,mid)
    if m.owner_id!=u.id: raise HTTPException(403,"Only your materials can be edited")
    info=storage.upload(await file.read(config.MAX_UPLOAD+1))
    storage.remove([info["original"]])
    if m.texture: storage.remove([m.texture])
    m.texture=info["processed"];s.commit();return mat_out(m)

@app.put("/api/projects/{pid}/regions/{rid}/assignment")
def assign(pid:str,rid:str,body:S.AssignmentInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);r=region(s,p,rid);m=material(s,u,body.material_id)
    if not m.available: raise HTTPException(422,"Material unavailable")
    if r.assignment:
        for k,v in body.model_dump().items(): setattr(r.assignment,k,v)
    else: r.assignment=M.Assignment(**body.model_dump())
    refresh_estimate(s,p)
    touch(p,"Material assigned");s.commit();return project_out(p,True)

@app.delete("/api/projects/{pid}/regions/{rid}/assignment")
def unassign(pid:str,rid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);r=region(s,p,rid);r.assignment=None;touch(p,"Material removed");s.commit()
    return project_out(p,True)

def door_reference(regs):
    door=next((r for r in regs if r.label.lower() in ("door","front door","glass door")),None)
    if not door: return None
    xs=[pt[0] for pt in door.points];ys=[pt[1] for pt in door.points]
    return {"box":[min(xs),min(ys),max(xs),max(ys)],"width":3,"height":7,
            "source":"an assumed 3 × 7 ft door"}


def apply_auto_measure(s,p,regs,ref,unit,overwrite=False,refresh_existing=False):
    results=engine.automatic_measurements(regs,ref,unit)
    for r in regs:
        if r.measurement and not overwrite and not (refresh_existing and r.measurement.inputs.get("method")=="auto"): continue
        inputs={"region_id":r.id,"method":"auto","unit":unit,"area_unit":"sqft",
                "width":0,"height":0,"openings":0,"perimeter":0,"segments":[],"reference":ref}
        if r.measurement:
            r.measurement.inputs=inputs;r.measurement.result=results[r.id]
        else:
            s.add(M.Measurement(project_id=p.id,region_id=r.id,inputs=inputs,result=results[r.id]))


def refresh_auto_measure(s,p,image_id):
    s.flush();s.expire(p,["regions"])
    regs=[r for r in p.regions if r.image_id==image_id and r.confirmed]
    existing=next((r.measurement for r in regs if r.measurement and r.measurement.inputs.get("method")=="auto"),None)
    if not existing: return False
    ref=existing.inputs["reference"];unit=existing.inputs["unit"]
    if ref.get("source","").startswith("an assumed "):
        ref,unit=inferred_reference(regs)
    apply_auto_measure(s,p,regs,ref,unit,refresh_existing=True)
    return True


@app.post("/api/projects/{pid}/measurements/auto")
def auto_measure(pid:str, body:S.AutoMeasureInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not any(i.id==body.image_id for i in p.images): raise HTTPException(404,"Image not found")
    regs=[r for r in p.regions if r.image_id==body.image_id and r.confirmed]
    if not regs: raise HTTPException(422,"Confirm building regions first.")
    ref=body.reference
    unit=body.unit
    if ref is None:
        ref=door_reference(regs)
        if not ref: raise HTTPException(422,"No confirmed door for scale. Mark a known reference rectangle first.")
        unit="ft"
    else:
        ref={**ref,"source":"the supplied reference rectangle"}
    apply_auto_measure(s,p,regs,ref,unit,body.overwrite,refresh_existing=True)
    refresh_estimate(s,p)
    touch(p,"Automatic measurements saved");s.commit();s.expire_all()
    return project_out(p,True)


@app.put("/api/projects/{pid}/measurements")
def measurement(pid:str,body:S.MeasurementInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);r=region(s,p,body.region_id);im=s.get(M.ProjectImage,r.image_id)
    inputs=body.model_dump();result=engine.measure(inputs,r.points,(im.width,im.height))
    if r.measurement: r.measurement.inputs=inputs;r.measurement.result=result
    else: s.add(M.Measurement(project_id=pid,region_id=r.id,inputs=inputs,result=result))
    refresh_estimate(s,p)
    touch(p,"Measurement saved");s.commit();s.expire_all();return project_out(p,True)

@app.post("/api/projects/{pid}/estimation")
def estimation(pid:str,body:S.EstimateInput,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    ensure_estimate_measurements(s,p)
    result=current_estimate(p,body.model_dump())
    e=M.Estimate(project_id=pid,settings=body.model_dump(),result=result,items=[M.EstimateItem(data=i) for i in result["items"]])
    s.add(e);touch(p,"Estimate calculated");s.commit();return {"id":e.id,"settings":e.settings,"result":e.result}

@app.get("/api/projects/{pid}/estimation")
def last_estimate(pid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not p.estimates: raise HTTPException(404,"No estimate yet")
    e=p.estimates[-1];return {"id":e.id,"settings":e.settings,"result":e.result}

def schedule_job(background, session, job, pid, kind, instructions):
    if config.VERCEL:
        run_job(job.id, pid, kind, instructions)
        session.refresh(job)
    else:
        background.add_task(run_job, job.id, pid, kind, instructions)

def run_job(jid,pid,kind,instructions):
    with SessionLocal() as s:
        j=s.get(M.Job,jid)
        if not j: return
        j.status="running";s.commit()
        try:
            p=s.get(M.Project,pid)
            if not p or not p.images: raise HTTPException(422,"Upload an image first")
            im=p.images[-1]
            if kind=="detection" or (j.result or {}).get("image_id"):
                im=next((i for i in p.images if i.id==(j.result or {}).get("image_id")),None)
                if not im: raise HTTPException(404,"Image not found")
            regs=[r for r in p.regions if r.image_id==im.id and r.confirmed and r.assignment]
            if kind=="detection":
                j.result={"image_id":im.id,"proposals":detection.detect(im),"reviewed":[]}
            elif kind=="segmentation":
                j.result={"polygons":visual.segment(im)}
            else:
                if not regs: raise HTTPException(422,"Confirm regions and assign materials first")
                name=visual.simulation(im,regs) if kind=="simulation" else visual.ai_edit(im,regs,instructions)
                d=M.Design(project_id=pid,image_id=im.id,path=name,method=kind,instructions=instructions);s.add(d);s.flush()
                j.result={"design_id":d.id};touch(p,"Design generated")
            j.status="completed";s.commit()
        except Exception as exc:
            s.rollback();j=s.get(M.Job,jid)
            if j:
                j.status="failed";j.error=exc.detail if isinstance(exc,HTTPException) else "Processing failed. Please try again."
                s.commit()

@app.post("/api/projects/{pid}/palette")
def suggest_palette(pid:str, body:S.DesignInput, u:M.User=Depends(security.current), s:Session=Depends(db)):
    from .services import vision
    from PIL import Image
    import re
    p=owned(s,u,pid)
    limit("palette:"+u.id,6,60)
    if config.detection_provider() not in ("gemini","groq"):
        raise HTTPException(503,"Configure a free-tier Gemini or Groq vision key first.")
    if not p.images: raise HTTPException(422,"Upload a photograph first.")
    im=next((i for i in p.images if i.id==body.image_id),None) if body.image_id else p.images[-1]
    if not im: raise HTTPException(404,"Image not found")
    regs=[r for r in p.regions if r.image_id==im.id and r.confirmed and r.assignment]
    if not regs: raise HTTPException(422,"Assign materials to confirmed regions first.")
    description=[{"index":i,"region":r.label,"material":r.assignment.material.name,
                  "color":r.assignment.color or r.assignment.material.color} for i,r in enumerate(regs)]
    prompt=("Suggest a coordinated exterior color palette for the photographed house. "
            "Respect the selected materials. Return only a JSON array of objects with index and color "
            "(a hex color such as #AABBCC), one per listed region. Regions: "+json.dumps(description)
            +". User preferences: "+body.instructions)
    with Image.open(storage.path(im.processed)) as opened:
        photo=opened.convert("RGB")
        photo.thumbnail((1200,1200))
        result=vision.analyze(photo,prompt)
    if not isinstance(result,list): raise HTTPException(502,"Invalid palette response.")
    colors={}
    for entry in result:
        if not isinstance(entry,dict): continue
        i=entry.get("index"); color=entry.get("color")
        if type(i) is int and 0<=i<len(regs) and isinstance(color,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",color):
            colors[regs[i].id]=color
    if not colors: raise HTTPException(502,"No usable colors returned. Retry.")
    return [{"region_id":r.id,"label":r.label,"color":colors[r.id]} for r in regs if r.id in colors]


@app.post("/api/projects/{pid}/jobs")
def start_job(pid:str,body:S.DesignInput,background:BackgroundTasks,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);limit("ai:"+u.id,8,60)
    if body.image_id and not any(i.id==body.image_id for i in p.images): raise HTTPException(404,"Image not found")
    j=M.Job(project_id=pid,kind=body.method,result={"image_id":body.image_id} if body.image_id else None);s.add(j);s.commit()
    schedule_job(background,s,j,pid,body.method,body.instructions)
    return {"id":j.id,"status":j.status}

@app.post("/api/projects/{pid}/segmentation")
def start_seg(pid:str,background:BackgroundTasks,image_id:str|None=None,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid);limit("seg:"+u.id,4,60)
    if image_id and not any(i.id==image_id for i in p.images): raise HTTPException(404,"Image not found")
    j=M.Job(project_id=pid,kind="segmentation",result={"image_id":image_id} if image_id else None);s.add(j);s.commit()
    schedule_job(background,s,j,pid,"segmentation","")
    return {"id":j.id,"status":j.status}

@app.get("/api/projects/{pid}/jobs/{jid}")
def job(pid:str,jid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    owned(s,u,pid);j=s.get(M.Job,jid)
    if not j or j.project_id!=pid: raise HTTPException(404,"Job not found")
    return {"id":j.id,"status":j.status,"result":j.result,"error":j.error}

def live_signature(regs):
    import hashlib
    payload=[{"id":r.id,"points":r.points,"material":r.assignment.material_id,
              "color":r.assignment.color or r.assignment.material.color,
              "opacity":r.assignment.opacity,"texture":r.assignment.material.texture}
             for r in sorted(regs,key=lambda r:r.id)]
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def live_regions(p,image_id):
    return [r for r in p.regions if r.image_id==image_id and r.confirmed and r.assignment]


@app.post("/api/projects/{pid}/designs/live")
async def save_live_design(pid:str,image_id:str,file:UploadFile=File(...),
        u:M.User=Depends(security.current),s:Session=Depends(db)):
    from PIL import Image
    p=owned(s,u,pid);limit("live:"+u.id,30,60)
    im=next((i for i in p.images if i.id==image_id),None)
    if not im: raise HTTPException(404,"Image not found")
    regs=live_regions(p,image_id)
    if not regs: raise HTTPException(422,"Assign materials first.")
    raw=await file.read(config.MAX_UPLOAD+1)
    if len(raw)>config.MAX_UPLOAD: raise HTTPException(413,"Preview exceeds the upload limit.")
    try:
        with Image.open(io.BytesIO(raw)) as opened:
            if opened.format!="PNG" or min(opened.size)<32 or max(opened.size)>2200:
                raise ValueError()
            with Image.open(storage.path(im.processed)) as original:
                if abs((opened.width/opened.height)/(original.width/original.height)-1)>.015:
                    raise ValueError()
            opened.load()
            buf=io.BytesIO();opened.convert("RGB").save(buf,"PNG")
    except (ValueError,OSError,Image.DecompressionBombError):
        raise HTTPException(422,"Upload a valid PNG preview matching the photograph.")
    signature="live:"+live_signature(regs)
    previous=next((d for d in reversed(p.designs) if d.method=="live" and d.image_id==image_id),None)
    if previous and previous.instructions==signature:
        return {"design_id":previous.id}
    name=storage.save_bytes(buf.getvalue(),".png")
    d=M.Design(project_id=pid,image_id=image_id,path=name,method="live",instructions=signature)
    s.add(d);s.commit()
    return {"design_id":d.id}


def use_live_design(s,p,image_id=None):
    im=next((i for i in p.images if i.id==image_id),None) if image_id else None
    if image_id and not im: raise HTTPException(404,"Image not found")
    if not im:
        latest=next((d for d in reversed(p.designs) if d.method=="live" and
            live_regions(p,d.image_id) and d.instructions=="live:"+live_signature(live_regions(p,d.image_id))),None)
        im=next((i for i in p.images if latest and i.id==latest.image_id),None)
    if not im:
        im=next((i for i in reversed(p.images) if live_regions(p,i.id)),None)
    if not im: raise HTTPException(422,"Assign at least one material before using a preview.")
    regs=live_regions(p,im.id)
    if not regs: raise HTTPException(422,"Assign at least one material before using a preview.")
    signature="live:"+live_signature(regs)
    d=next((d for d in reversed(p.designs) if d.method=="live" and d.image_id==im.id and d.instructions==signature),None)
    if not d:
        name=visual.simulation(im,regs)
        d=M.Design(project_id=p.id,image_id=im.id,path=name,method="live",instructions=signature)
        s.add(d);s.flush()
    for other in p.designs: other.selected=False
    d.selected=True;touch(p,"Live preview selected");s.commit();s.expire_all()
    return project_out(p,True)


@app.post("/api/projects/{pid}/designs/use-live")
def select_live_design(pid:str,image_id:str|None=None,u:M.User=Depends(security.current),s:Session=Depends(db)):
    return use_live_design(s,owned(s,u,pid),image_id)


@app.post("/api/projects/{pid}/designs/{did}/select")
def select_design(pid:str,did:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not any(d.id==did for d in p.designs): raise HTTPException(404,"Design not found")
    for d in p.designs: d.selected=d.id==did
    touch(p,"Final design selected");s.commit();return project_out(p,True)

@app.get("/api/projects/{pid}/report")
def pdf(pid:str,u:M.User=Depends(security.current),s:Session=Depends(db)):
    p=owned(s,u,pid)
    if not p.estimates: raise HTTPException(422,"Calculate an estimate first")
    e=p.estimates[-1]
    if is_stale(p,e): raise HTTPException(409,"Estimate is out of date. Recalculate before downloading.")
    selected=next((d for d in p.designs if d.selected),None)
    if not p.designs:
        use_live_design(s,p)
    elif selected and selected.method=="live":
        regs=live_regions(p,selected.image_id)
        if regs and selected.instructions!="live:"+live_signature(regs):
            use_live_design(s,p,selected.image_id)
    data=report.generate(p,e)
    s.add(M.Report(project_id=pid,estimate_id=e.id));s.commit()
    return StreamingResponse(io.BytesIO(data),media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="renovation-report.pdf"'})
