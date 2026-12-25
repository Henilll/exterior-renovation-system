import io
import uuid
from types import SimpleNamespace as NS
from PIL import Image
from pypdf import PdfReader
from backend.app.services.engine import measure,estimate
from backend.app.db import Session
from backend.app.models import Project

def user(c):
    email=f"{uuid.uuid4().hex}@example.com"
    r=c.post("/api/auth/register",json={"name":"Test Architect","email":email,"password":"test-password-123"})
    assert r.status_code==200,r.text
    return email

def image_bytes():
    from PIL import ImageDraw
    f=io.BytesIO(); im=Image.new("RGB",(640,480),(120,140,160))
    ImageDraw.Draw(im).rectangle((80,60,450,380),fill=(180,160,130))
    im.save(f,"PNG");return f.getvalue()

def project(c):
    r=c.post("/api/projects",json={"name":"Courtyard House","location":"Pune","customer":"Sample Client"})
    assert r.status_code==201,r.text
    return r.json()["id"]

def test_calculations():
    m=measure({"width":20,"height":10,"openings":41,"unit":"ft","area_unit":"sqft"})
    assert abs(m["net_sqft"]-159)<.01
    r=NS(id="a",label="Wall")
    mat=NS(unit="L",coverage=100,rate=200,labour=30,wastage=10,name="Paint")
    meas=NS(result={"net_sqm":200*.09290304,"length_m":0})
    assert estimate([(r,mat,meas)],{"overrides":{"a":{"coats":2}}})["items"][0]["quantity"]==4.4
    meas.result["net_sqm"]=100*.09290304
    res=estimate([(r,mat,meas)],{"overrides":{"a":{"quantity":10,"wastage":0}}})
    assert (res["material_cost"],res["labour_cost"],res["total"])==(2000,3000,5000)

def test_full_workflow(client):
    c=client;email=user(c);pid=project(c);base="/api/projects/"+pid
    assert c.patch(base,json={"name":"Courtyard House","location":"Pune","status":"In progress"}).status_code==200
    assert c.post(base+"/images",files={"file":("bad.png",b"not an image","image/png")}).status_code==422
    resp=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")})
    assert resp.status_code==200,resp.text
    im=resp.json()["images"][0]
    assert c.get(base+"/media/"+im["original"]).status_code==200
    regions=[]
    for label,pts in [("Wall",[[.1,.1],[.5,.1],[.5,.7],[.1,.7]]),("Balcony",[[.55,.2],[.9,.2],[.9,.5],[.55,.5]])]:
        r=c.post(base+"/regions",json={"image_id":im["id"],"label":label,"points":pts})
        assert r.status_code==200,r.text
        regions.append(r.json()["regions"][-1]["id"])
    r=c.patch(base+"/regions/"+regions[0],json={"image_id":im["id"],"label":"Main wall","points":[[.1,.1],[.5,.1],[.5,.7],[.1,.7]]})
    assert r.status_code==200
    mats=c.get("/api/materials").json()
    for rid,cat in zip(regions,["Exterior paint","Stone cladding"]):
        mat=next(m for m in mats if m["category"]==cat)
        assert c.put(base+"/regions/"+rid+"/assignment",json={"material_id":mat["id"]}).status_code==200
        r=c.put(base+"/measurements",json={"region_id":rid,"width":20,"height":10,"openings":41,"unit":"ft","area_unit":"sqft"})
        assert r.status_code==200,r.text
        assert next(x for x in r.json()["regions"] if x["id"]==rid)["measurement"] is not None
    job=c.post(base+"/jobs",json={"method":"simulation"}).json()
    status=c.get(base+"/jobs/"+job["id"]).json()
    assert status["status"]=="completed",status
    p=c.get(base).json()
    assert len(p["designs"])==1
    assert c.post(base+"/designs/"+p["designs"][0]["id"]+"/select").status_code==200
    r=c.post(base+"/estimation",json={"tax_rate":18,"additional":100})
    assert r.status_code==200,r.text
    initial=r.json()["result"]["total"]
    r=c.post(base+"/estimation",json={"tax_rate":18,"additional":100,"overrides":{regions[0]:{"rate":1000}}})
    assert r.status_code==200 and r.json()["result"]["total"]>initial
    total=r.json()["result"]["total"]
    pdf=c.get(base+"/report")
    assert pdf.status_code==200 and pdf.content.startswith(b"%PDF")
    text=" ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf.content)).pages)
    assert "Courtyard House" in text and "Main wall" in text and f"{total:,.2f}" in text
    with Session() as s: assert s.get(Project,pid).name=="Courtyard House"
    assert c.post("/api/auth/logout").status_code==200
    assert c.get(base).status_code==401
    assert c.post("/api/auth/login",json={"email":email,"password":"test-password-123"}).status_code==200
    assert len(c.get(base).json()["regions"])==2
    assert c.get(base+"/estimation").json()["result"]["total"]==total
    copy=c.post(base+"/duplicate")
    assert copy.status_code==200,copy.text
    assert copy.json()["id"]!=pid
    assert c.delete("/api/projects/"+copy.json()["id"]).status_code==200
    assert c.delete(base).status_code==200
    assert c.get(base).status_code==404

def test_ownership_and_provider_failure(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")})
    job=c.post(base+"/segmentation").json()
    result=c.get(base+"/jobs/"+job["id"]).json()
    assert result["status"]=="failed" and "configured" in result["error"]
    user(c)
    assert c.get(base).status_code==404
    assert c.delete(base).status_code==404
    assert c.get(base+"/media/anything.png").status_code==404

def test_automatic_outlines(client,monkeypatch):
    import numpy as np
    from backend.app import config
    from backend.app.services import detection
    frame=np.full((480,640,3),130,np.uint8)
    proposals=detection.proposals_from_detections(frame,[
        {"label":"window","bbox":[100,100,220,250],"confidence":.8},
        {"label":"window","bbox":[100,100,220,250],"confidence":.7},
        {"label":"door","bbox":[300,100,400,350],"confidence":.9},
        {"label":"tree","bbox":[20,20,80,100],"confidence":.9}])
    assert [p["label"] for p in proposals]==["Window","Door"]
    assert all(len(p["points"])>=3 for p in proposals)
    monkeypatch.setattr(config,"VISION_PROVIDER","gemini")
    monkeypatch.setattr(config,"VISION_KEY","test-token")
    monkeypatch.setattr(detection,"detect",lambda image:proposals)
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    uploaded=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")})
    assert uploaded.status_code==200,uploaded.text
    image_id=uploaded.json()["images"][0]["id"]
    result=c.get(base+"/detection",params={"image_id":image_id}).json()
    assert result["status"]=="completed" and len(result["result"]["proposals"])==2
    r=c.post(base+"/detection/"+result["id"]+"/confirm",json={"indices":[0,1]})
    assert r.status_code==200,r.text
    assert {x["label"] for x in r.json()["regions"]}=={"Window","Door"}
    again=c.post(base+"/detection/"+result["id"]+"/confirm",json={"indices":[0,1]})
    assert len(again.json()["regions"])==2

def test_vision_reports_quota_without_exposing_key(monkeypatch):
    import httpx
    import pytest
    from fastapi import HTTPException
    from backend.app import config
    from backend.app.services import vision
    monkeypatch.setattr(config,"VISION_PROVIDER","gemini")
    monkeypatch.setattr(config,"VISION_KEY","test-token")
    client_type=httpx.Client
    transport=httpx.MockTransport(lambda request:httpx.Response(429,json={"error":"quota"}))
    monkeypatch.setattr(vision.httpx,"Client",lambda **kwargs:client_type(transport=transport,**kwargs))
    with pytest.raises(HTTPException) as exc:
        vision.analyze(Image.new("RGB",(100,100),"white"),"test")
    assert "quota" in exc.value.detail
    assert "test-token" not in exc.value.detail


def test_upload_rejects_blank_photo(client):
    c=client;user(c);pid=project(c)
    buf=io.BytesIO();Image.new("RGB",(640,480),"white").save(buf,"PNG")
    response=c.post("/api/projects/"+pid+"/images",files={"file":("blank.png",buf.getvalue(),"image/png")})
    assert response.status_code==422


def test_vision_providers_return_json(monkeypatch):
    import httpx
    from backend.app import config
    from backend.app.services import vision
    client_type=httpx.Client
    requests=[]
    def handler(request):
        requests.append(request)
        if request.url.host=="api.groq.com":
            return httpx.Response(200,json={"choices":[{"message":{"content":'[]'}}]})
        return httpx.Response(200,json={"candidates":[{"content":{"parts":[{"text":"[]"}]}}]})
    monkeypatch.setattr(vision.httpx,"Client",lambda **kw:client_type(transport=httpx.MockTransport(handler),**kw))
    monkeypatch.setattr(config,"VISION_KEY","test-key")
    monkeypatch.setattr(config,"VISION_MODEL","")
    for provider in ("gemini","groq"):
        monkeypatch.setattr(config,"VISION_PROVIDER",provider)
        assert vision.analyze(Image.new("RGB",(100,100)),"test")==[]
    assert requests[0].url.host=="generativelanguage.googleapis.com"
    assert "gemini-3.5-flash-lite" in str(requests[0].url)
    import json
    assert "temperature" not in json.loads(requests[0].content)["generationConfig"]
    assert requests[1].url.host=="api.groq.com"


def test_palette_and_local_preview(client,monkeypatch):
    from backend.app import config
    from backend.app.services import vision
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    im=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    region=c.post(base+"/regions",json={"image_id":im["id"],"label":"Wall",
        "points":[[.1,.1],[.5,.1],[.5,.7],[.1,.7]]}).json()["regions"][0]
    mat=c.get("/api/materials").json()[0]
    assert c.put(base+"/regions/"+region["id"]+"/assignment",json={"material_id":mat["id"]}).status_code==200
    monkeypatch.setattr(config,"VISION_PROVIDER","groq")
    monkeypatch.setattr(config,"VISION_KEY","test-key")
    monkeypatch.setattr(vision,"analyze",lambda *args:[{"index":0,"color":"#abcdef"}])
    result=c.post(base+"/palette",json={"instructions":"Warm palette"})
    assert result.status_code==200
    assert result.json()==[{"region_id":region["id"],"label":"Wall","color":"#abcdef"}]
    job=c.post(base+"/jobs",json={"method":"ai"}).json()
    assert c.get(base+"/jobs/"+job["id"]).json()["status"]=="completed"


def test_gemini_model_not_found_message(monkeypatch):
    import httpx
    import pytest
    from fastapi import HTTPException
    from backend.app import config
    from backend.app.services import vision
    monkeypatch.setattr(config,"VISION_PROVIDER","gemini")
    monkeypatch.setattr(config,"VISION_KEY","test-key")
    monkeypatch.setattr(config,"VISION_MODEL","missing-model")
    client_type=httpx.Client
    monkeypatch.setattr(vision.httpx,"Client",lambda **kw:client_type(
        transport=httpx.MockTransport(lambda req:httpx.Response(404)),**kw))
    with pytest.raises(HTTPException) as exc:
        vision.analyze(Image.new("RGB",(100,100)),"test")
    assert "missing-model" in exc.value.detail
    assert "VISION_MODEL" in exc.value.detail
    assert "test-key" not in exc.value.detail


def test_auto_measure_all_and_recalculate(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    im=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    def add(label,points):
        res=c.post(base+"/regions",json={"image_id":im["id"],"label":label,"points":points})
        assert res.status_code==200,res.text
        return res.json()["regions"][-1]["id"]
    wall=add("Main exterior wall",[[.1,.1],[.9,.1],[.9,.9],[.1,.9]])
    door=add("Door",[[.2,.3],[.3,.3],[.3,.7],[.2,.7]])
    rail=add("Glass railing",[[.5,.2],[.8,.2],[.8,.3],[.5,.3]])
    response=c.post(base+"/measurements/auto",json={"image_id":im["id"]})
    assert response.status_code==200,response.text
    regions={r["id"]:r for r in response.json()["regions"]}
    assert all(r["measurement"]["result"]["method"]=="auto" for r in regions.values())
    assert abs(regions[door]["measurement"]["result"]["net_sqft"]-21)<.01
    assert regions[wall]["measurement"]["result"]["opening_sqm"]>0
    assert regions[rail]["measurement"]["result"]["length_m"]>0
    changed=c.patch(base+"/regions/"+wall,json={"image_id":im["id"],"label":"Main exterior wall",
        "points":[[.1,.1],[.8,.1],[.8,.9],[.1,.9]]})
    assert changed.status_code==200,changed.text
    updated=next(r for r in changed.json()["regions"] if r["id"]==wall)
    assert updated["measurement"]["result"]["net_sqft"]<regions[wall]["measurement"]["result"]["net_sqft"]


def test_auto_measure_requires_reference_and_keeps_manual(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    im=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    r=c.post(base+"/regions",json={"image_id":im["id"],"label":"Wall",
        "points":[[.1,.1],[.8,.1],[.8,.8],[.1,.8]]}).json()["regions"][0]
    assert c.post(base+"/measurements/auto",json={"image_id":im["id"]}).status_code==422
    manual=c.put(base+"/measurements",json={"region_id":r["id"],"width":20,"height":10}).json()
    response=c.post(base+"/measurements/auto",json={"image_id":im["id"],
        "reference":{"box":[.2,.2,.3,.5],"width":3,"height":7}})
    assert response.status_code==200,response.text
    assert response.json()["regions"][0]["measurement"]==manual["regions"][0]["measurement"]
    assert len(c.get("/api/materials").json())>=35


def test_confirm_adjusted_detection(client,monkeypatch):
    from backend.app import config
    from backend.app.services import detection
    monkeypatch.setattr(config,"VISION_PROVIDER","gemini")
    monkeypatch.setattr(config,"VISION_KEY","test-key")
    monkeypatch.setattr(detection,"detect",lambda image:[{
        "label":"Door","points":[[.1,.1],[.2,.1],[.2,.4],[.1,.4]],"confidence":None}])
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    image=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    job=c.get(base+"/detection",params={"image_id":image["id"]}).json()
    points=[[.2,.2],[.3,.2],[.3,.5],[.2,.5]]
    response=c.post(base+"/detection/"+job["id"]+"/confirm",json={
        "indices":[0],"overrides":{"0":{"label":"Front door","points":points}}})
    assert response.status_code==200,response.text
    region=response.json()["regions"][0]
    assert region["label"]=="Front door" and region["points"]==points


def test_material_texture_is_private(client):
    c=client;user(c)
    response=c.post("/api/materials",json={"name":"Custom stone","category":"Stone cladding",
        "unit":"box","coverage":10,"rate":100,"labour":20})
    assert response.status_code==200,response.text
    mid=response.json()["id"]
    uploaded=c.post("/api/materials/"+mid+"/texture",files={"file":("stone.png",image_bytes(),"image/png")})
    assert uploaded.status_code==200,uploaded.text
    assert c.get("/api/materials/"+mid+"/texture").status_code==200
    user(c)
    assert c.get("/api/materials/"+mid+"/texture").status_code==404


def test_window_length_cost_is_automatic(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    image=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    response=c.post(base+"/regions",json={"image_id":image["id"],"label":"Window",
        "points":[[.2,.2],[.4,.2],[.4,.5],[.2,.5]]})
    rid=response.json()["regions"][0]["id"]
    rail=next(m for m in c.get("/api/materials").json() if m["category"]=="Glass railing")
    assigned=c.put(base+"/regions/"+rid+"/assignment",json={"material_id":rail["id"]})
    assert assigned.status_code==200,assigned.text
    estimate=assigned.json()["estimate"]
    assert estimate and estimate["result"]["items"][0]["applicable_unit"]=="rft"
    assert abs(estimate["result"]["items"][0]["applicable"]-4)<.01
    assert "assumed 4" in estimate["result"]["items"][0]["measurement_note"]
    recalculated=c.post(base+"/estimation",json={})
    assert recalculated.status_code==200,recalculated.text


def test_manual_area_with_length_material_uses_entered_width(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    image=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    rid=c.post(base+"/regions",json={"image_id":image["id"],"label":"Window",
        "points":[[.2,.2],[.4,.2],[.4,.5],[.2,.5]]}).json()["regions"][0]["id"]
    assert c.put(base+"/measurements",json={"region_id":rid,"width":6,"height":4}).status_code==200
    mat=next(m for m in c.get("/api/materials").json() if m["unit"]=="rft")
    assigned=c.put(base+"/regions/"+rid+"/assignment",json={"material_id":mat["id"]})
    assert assigned.status_code==200,assigned.text
    assert assigned.json()["estimate"]["result"]["items"][0]["applicable"]==6


def test_skip_design_uses_saved_live_preview_in_pdf(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    photo=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    rid=c.post(base+"/regions",json={"image_id":photo["id"],"label":"Wall",
        "points":[[.1,.1],[.7,.1],[.7,.7],[.1,.7]]}).json()["regions"][0]["id"]
    mat=c.get("/api/materials").json()[0]
    assert c.put(base+"/regions/"+rid+"/assignment",json={"material_id":mat["id"]}).status_code==200
    preview=io.BytesIO();Image.new("RGB",(640,480),(180,70,40)).save(preview,"PNG")
    saved=c.post(base+"/designs/live",params={"image_id":photo["id"]},
        files={"file":("preview.png",preview.getvalue(),"image/png")})
    assert saved.status_code==200,saved.text
    selected=c.post(base+"/designs/use-live")
    assert selected.status_code==200,selected.text
    design=next(d for d in selected.json()["designs"] if d["selected"])
    assert design["id"]==saved.json()["design_id"]
    report=c.get(base+"/report")
    assert report.status_code==200,report.text[:100]
    pdf=PdfReader(io.BytesIO(report.content))
    text=" ".join(page.extract_text() for page in pdf.pages)
    assert "Original photograph" in text and "Renovated preview" in text
    assert sum(len(page.images) for page in pdf.pages)>=2


def test_report_creates_preview_and_category_totals_without_design_step(client):
    c=client;user(c);pid=project(c);base="/api/projects/"+pid
    im=c.post(base+"/images",files={"file":("house.png",image_bytes(),"image/png")}).json()["images"][0]
    rid=c.post(base+"/regions",json={"image_id":im["id"],"label":"Wall",
        "points":[[.1,.1],[.7,.1],[.7,.7],[.1,.7]]}).json()["regions"][0]["id"]
    mat=next(m for m in c.get("/api/materials").json() if m["category"]=="Exterior paint")
    assert c.put(base+"/regions/"+rid+"/assignment",json={"material_id":mat["id"]}).status_code==200
    pdf_response=c.get(base+"/report")
    assert pdf_response.status_code==200,pdf_response.text[:100]
    pdf=PdfReader(io.BytesIO(pdf_response.content))
    text=" ".join(page.extract_text() for page in pdf.pages)
    assert "Original photograph" in text and "Renovated preview" in text
    assert "Cost by category" in text and "Exterior paint" in text
    assert sum(len(page.images) for page in pdf.pages)>=2
