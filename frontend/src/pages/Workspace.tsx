import {useEffect,useState,useMemo,useRef,lazy,Suspense} from 'react'
const CostChart=lazy(()=>import('../components/CostChart'))
import {useParams,useNavigate,useSearchParams,Link} from 'react-router-dom'
import {useQuery,useQueryClient} from '@tanstack/react-query'
import {ArrowLeft,ArrowRight,UploadCloud,Image as ImageIcon,Save,Layers3,ScanLine,Palette,Calculator,FileText,ClipboardList,House,Download, Sparkles,Check, Pencil} from 'lucide-react'
import {api,getProject,getMaterials,media,errorText,money,download} from '../services/api'
import type {Project,Region,Material,MeasureInput,EstimateSettings,Override} from '../types'
import {Busy,ErrorBox,Field,Modal,Badge,Empty} from '../components/ui'
import {RegionEditor,waitJob} from '../components/RegionEditor'
import {RenderBoundary} from '../components/RenderBoundary'
import {MaterialPreview,previewSignature} from '../components/MaterialPreview'
import {useUI} from '../stores/ui'

const tabs=[['overview','Overview',House],['upload','Photo',ImageIcon],['regions','Regions',ScanLine],['materials','Materials',Layers3],['design','Design studio',Palette],['measure','Measurements',ClipboardList],['estimate','Estimation',Calculator],['report','Report',FileText]] as const
export function Workspace(){
 const {id=''}=useParams(),[params,setParams]=useSearchParams(),qc=useQueryClient(),nav=useNavigate(),notify=useUI(s=>s.notify)
 const tab=params.get('tab')||'overview'
 const {data:p,isLoading,error}=useQuery({queryKey:['project',id],queryFn:()=>getProject(id)})
 const [edit,setEdit]=useState(false),[err,setErr]=useState('')
 const livePreviews=useRef(new Map<string,{canvas:HTMLCanvasElement;signature:string}>())
 const [leaving,setLeaving]=useState(false)
 function update(n:Project){qc.setQueryData(['project',id],n);qc.invalidateQueries({queryKey:['projects']})}
 async function persistLive(){
  if(!p)return
  for(const [imageId,preview] of livePreviews.current){
   const regs=(p.regions||[]).filter(r=>r.image_id===imageId)
   if(preview.signature!==previewSignature(regs)||!regs.some(r=>r.assignment))continue
   const blob=await new Promise<Blob>((resolve,reject)=>preview.canvas.toBlob(b=>b?resolve(b):reject(new Error('Could not save preview.')),'image/png'))
   const form=new FormData();form.append('file',blob,'live-preview.png')
   await api.post('/projects/'+id+'/designs/live',form,{params:{image_id:imageId}})
  }
 }
 async function go(t:string){
  if(!window.dispatchEvent(new Event("studio-check-unsaved",{cancelable:true})))return
  if(tab==='materials'&&t!=='materials'&&p){
   setLeaving(true);setErr('')
   try{await persistLive();await qc.invalidateQueries({queryKey:['project',id]})}
   catch(e){setErr(errorText(e));setLeaving(false);return}
   setLeaving(false)
  }
  setParams({tab:t})
 }
 async function skipDesign(){
  setLeaving(true);setErr('')
  try{
   await persistLive()
   const r=await api.post<Project>('/projects/'+id+'/designs/use-live')
   update(r.data);setParams({tab:'measure'})
  }catch(e){setErr(errorText(e))}finally{setLeaving(false)}
 }
 async function save(e:React.FormEvent<HTMLFormElement>){e.preventDefault();try{const r=await api.patch<Project>('/projects/'+id,Object.fromEntries(new FormData(e.currentTarget)));update(r.data);setEdit(false);notify('Project updated')}catch(e){setErr(errorText(e))}}
 if(isLoading)return <Busy/>
 if(error||!p)return <div className="page"><ErrorBox message={errorText(error)}/><Link to="/projects">Back to projects</Link></div>
 const completed=[true,!!p.image_count,!!p.region_count,!!p.regions?.some(r=>r.assignment),!!p.designs?.length,!!p.regions?.some(r=>r.measurement),!!p.estimate&&!p.estimate.stale,!!p.estimate&&!p.estimate.stale]
 const completedCount=completed.filter(Boolean).length
 return <div className="page workspace"><button className="back-link" onClick={()=>nav('/projects')}><ArrowLeft size={15}/> All projects</button>
 <div className="page-heading heading-row"><div><div className="eyebrow">PROJECT WORKSPACE</div><h1>{p.name}</h1><p>{p.location||'Location not specified'} · {p.house_type}</p></div><Badge status={p.status}/></div>
 <div className="workflow-progress"><span>Workspace progress</span><strong>{completedCount} of 8 steps ready</strong><div><i style={{width:completedCount/8*100+"%"}}/></div></div>
 <div className="workspace-tabs">{tabs.map(([k,t,Icon],i)=><button key={k} className={tab===k?'active':''} onClick={()=>go(k)}>{completed[i]&&tab!==k?<Check size={16}/>:<Icon size={16}/>}{t}<small>{i+1}</small></button>)}</div>
 {err&&!edit&&<ErrorBox message={err}/>}
 <RenderBoundary resetKey={id+'|'+tab}>
 {tab==='overview'&&<div className="panel"><div className="panel-heading"><h2>Project details</h2><button className="secondary" onClick={()=>setEdit(true)}><Pencil size={15}/> Edit details</button></div>
 {p.cover&&<img className="workspace-cover" src={media(id,p.cover)} alt="Project exterior"/>}
 <p>{p.description||'No description added.'}</p><div className="detail-grid"><div><small>Customer</small><strong>{p.customer||'Not specified'}</strong></div><div><small>Regions</small><strong>{p.region_count}</strong></div><div><small>Photographs</small><strong>{p.image_count}</strong></div><div><small>Estimates</small><strong>{p.estimate_count}</strong></div></div>
 <button className="primary" onClick={()=>go(p.image_count?'regions':'upload')}> {p.image_count?'Continue to regions':'Upload house photo'} <ArrowRight size={16}/></button></div>}
 {tab==='upload'&&<Upload p={p} update={update} next={()=>go('regions')}/>}
 {tab==='regions'&&(p.image_count?<RegionEditor project={p} onChange={update}/>:<NeedPhoto go={()=>go('upload')}/>)}
 {tab==='materials'&&<AssignMaterials p={p} update={update} next={()=>go('design')} onSkip={skipDesign} leaving={leaving} onPreview={(imageId,canvas,signature)=>livePreviews.current.set(imageId,{canvas,signature})}/>}
 {tab==='design'&&<DesignStudio p={p} update={update} next={()=>go('measure')}/>}
 {tab==='measure'&&<Measurements p={p} update={update} next={()=>go('estimate')}/>}
 {tab==='estimate'&&<Estimation p={p} next={()=>go('report')}/>}
 {tab==='report'&&<ReportPanel p={p} back={()=>go('estimate')}/>}
 </RenderBoundary>
 {tab!=='overview'&&tab!=='report'&&<div className="workflow-nav">
  <button className="secondary" onClick={()=>go(tabs[Math.max(0,tabs.findIndex(t=>t[0]===tab)-1)][0])}><ArrowLeft size={16}/> Previous step</button>
  <span>Step {tabs.findIndex(t=>t[0]===tab)+1} of {tabs.length}</span>
  <button className="primary" disabled={(tab==='upload'&&!p.image_count)||(tab==='regions'&&!p.region_count)||(tab==='materials'&&!p.regions?.some(r=>r.assignment))}
   onClick={()=>go(tabs[Math.min(tabs.length-1,tabs.findIndex(t=>t[0]===tab)+1)][0])}>
   Next · {tabs[Math.min(tabs.length-1,tabs.findIndex(t=>t[0]===tab)+1)][1]} <ArrowRight size={16}/></button>
 </div>}
 {edit&&<Modal title="Edit project" onClose={()=>setEdit(false)}><form className="form-stack" onSubmit={save}><Field label="Project name"><input name="name" defaultValue={p.name} required/></Field>
 <Field label="Location"><input name="location" defaultValue={p.location}/></Field><Field label="House type"><select name="house_type" defaultValue={p.house_type}>{['Independent house','Villa','Townhouse','Apartment','Other'].map(x=><option key={x}>{x}</option>)}</select></Field>
 <Field label="Customer"><input name="customer" defaultValue={p.customer}/></Field><Field label="Description"><textarea name="description" defaultValue={p.description}/></Field>
 <Field label="Status"><select name="status" defaultValue={p.status}>{['Draft','In progress','Completed'].map(x=><option key={x}>{x}</option>)}</select></Field><ErrorBox message={err}/><button className="primary"><Save size={16}/> Save changes</button></form></Modal>}
 </div>
}
function NeedPhoto({go}:{go:()=>void}){return <Empty title="Add a house photograph"><button className="primary" onClick={go}>Upload photo <ArrowRight size={16}/></button></Empty>}
export function Upload({p,update,next}:{p:Project;update:(p:Project)=>void;next:()=>void}){
 const {data:health}=useQuery({queryKey:['health'],queryFn:async()=>(await api.get('/health')).data})
 const [file,setFile]=useState<File|null>(null),[preview,setPreview]=useState(''),[err,setErr]=useState(''),[busy,setBusy]=useState(false),[drag,setDrag]=useState(false)
 function pick(f?:File){if(!f)return;if(health?.max_upload_bytes&&f.size>health.max_upload_bytes){setErr('Image exceeds the upload size limit.');return}if(!['image/jpeg','image/png','image/webp'].includes(f.type)){setErr('Choose a JPG, PNG or WebP image.');return}setErr('');setFile(f)}
 useEffect(()=>{if(!file){setPreview('');return}const u=URL.createObjectURL(file);setPreview(u);return()=>URL.revokeObjectURL(u)},[file])
 async function send(){if(!file)return;setBusy(true);setErr('');try{const f=new FormData();f.append('file',file);const r=await api.post<Project>('/projects/'+p.id+'/images',f);update(r.data);setFile(null);next()}catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 return <div className="panel"><h2>House photograph</h2><p className="muted">Upload a clear exterior view. The original is preserved for every design.</p>
 {health?.detection&&<p className="muted">Automatic outlines send this photograph to {health.detection_provider==='local'?'the local model':health.detection_provider} after upload.</p>}
 <label className={'dropzone '+(drag?'drag':'')} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);pick(e.dataTransfer.files[0])}}>
 <UploadCloud size={28}/><strong>Drop a photograph here</strong><span>or <b>browse files</b></span><small>JPG, PNG or WebP · up to {Math.round((health?.max_upload_bytes||15728640)/1048576)} MB</small><input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>pick(e.target.files?.[0])}/></label>
 {preview&&<div className="upload-preview"><img src={preview} alt="Selected upload"/><span>{file?.name}</span></div>}
 <ErrorBox message={err}/><div className="modal-actions">{file?<button className="primary" disabled={busy} onClick={send}>{busy?'Uploading…':'Upload and continue'} <ArrowRight size={16}/></button>:p.image_count>0&&<button className="primary" onClick={next}>Continue to regions <ArrowRight size={16}/></button>}</div>
 {!!p.images?.length&&<><h3>Saved photographs</h3><div className="photo-strip">{p.images.map(i=><img key={i.id} src={media(p.id,i.processed)} alt="Saved exterior"/>)}</div></>}
 </div>
}
const EMPTY_MATERIALS:Material[]=[]
function AssignMaterials({p,update,next,onPreview,onSkip,leaving}:{p:Project;update:(p:Project)=>void;next:()=>void;onSkip:()=>void;leaving:boolean;onPreview:(imageId:string,canvas:HTMLCanvasElement,signature:string)=>void}){
 const {data,error}=useQuery({queryKey:['materials'],queryFn:getMaterials})
 const materials=data||EMPTY_MATERIALS
 const [rid,setRid]=useState(''),[mid,setMid]=useState(''),[color,setColor]=useState('#c5af91'),[opacity,setOpacity]=useState(.65)
 const [err,setErr]=useState(''),[search,setSearch]=useState(''),[category,setCategory]=useState(''),[busy,setBusy]=useState(false)
 const r=p.regions?.find(x=>x.id===rid)||p.regions?.[0]
 const photo=p.images?.find(i=>i.id===r?.image_id)
 const surfaces=useMemo(()=>(p.regions||[]).filter(x=>x.image_id===photo?.id&&x.confirmed),[p.regions,photo?.id])
 const chosen=materials.find(m=>m.id===mid)
 const draft=useMemo(()=>chosen?{material:chosen,color,opacity}:null,[chosen,color,opacity])
 useEffect(()=>{
  const id=r?.assignment?.material_id||''
  setMid(id);setColor(r?.assignment?.color||materials.find(m=>m.id===id)?.color||'#c5af91')
  setOpacity(r?.assignment?.opacity??.65);setErr('')
 },[r?.id,r?.assignment?.material_id,r?.assignment?.color,r?.assignment?.opacity,materials])
 async function apply(materialId=mid,finishColor=color){
  if(!r||!materialId)return
  setBusy(true);setErr('')
  try{const x=await api.put<Project>('/projects/'+p.id+'/regions/'+r.id+'/assignment',{material_id:materialId,color:finishColor,opacity});update(x.data)}
  catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 async function remove(){
  if(!r)return;setBusy(true)
  try{const x=await api.delete<Project>('/projects/'+p.id+'/regions/'+r.id+'/assignment');update(x.data)}
  catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 function pick(m:Material){setMid(m.id);setColor(m.color);void apply(m.id,m.color)}
 if(!r||!photo)return <Empty title="No renovation parts">Select or draw a building part in Regions first.</Empty>
 const filtered=materials.filter(m=>m.available&&(!category||m.category===category)&&[m.name,m.category,m.description].join(' ').toLowerCase().includes(search.toLowerCase()))
 const area=r.measurement?.result.net_sqft
 const applicable=chosen?.unit==='rft'?(r.measurement?.result.length_m||r.measurement?.result.estimated_width_m||0)/.3048:area||0
 const quantity=chosen&&applicable>0?applicable/chosen.coverage*(1+chosen.wastage/100):0
 const purchase=chosen&&['box','unit','panel'].includes(chosen.unit)?Math.ceil(quantity):Math.ceil(quantity*100)/100
 return <div className="material-workspace">
  <MaterialPreview src={media(p.id,photo.processed)} regions={surfaces} materials={materials} selectedId={r.id} draft={draft} onSelect={setRid}
   onRendered={canvas=>onPreview(photo.id,canvas,previewSignature(surfaces))}/>
  <section className="panel form-stack finish-panel"><div><div className="eyebrow">FINISH SELECTION</div><h2>Choose a material</h2></div>
   <p className="muted">Selected surface · <strong>{r.label}</strong></p>
   <Field label="Surface"><select value={r.id} onChange={e=>setRid(e.target.value)}>{p.regions?.map((x,i)=><option key={x.id} value={x.id}>{x.label} · {i+1}</option>)}</select></Field>
   <Field label="Search finishes"><input placeholder="Stone, glass, oak…" value={search} onChange={e=>setSearch(e.target.value)}/></Field>
   <Field label="Category"><select value={category} onChange={e=>setCategory(e.target.value)}><option value="">All categories</option>{[...new Set(materials.map(m=>m.category))].sort().map(c=><option key={c}>{c}</option>)}</select></Field>
   <div className="finish-options">{filtered.map(m=><button key={m.id} className={'finish-option '+(mid===m.id?'selected':'')} aria-pressed={mid===m.id} disabled={busy} onClick={()=>pick(m)}>
    <span className="finish-swatch" style={{backgroundColor:m.color,backgroundImage:'linear-gradient(135deg,#ffffff35,transparent 50%,#00000018)'}}/>
    <span><strong>{m.name}</strong><small>{m.category} · {money(m.rate)}/{m.unit}</small></span>{mid===m.id&&<Check size={16}/>}
   </button>)}</div>
   {!filtered.length&&<p className="muted">No matching finishes.</p>}
   <div className="form-grid"><Field label="Preview color"><input type="color" value={color} onChange={e=>setColor(e.target.value)}/></Field>
   <Field label="Finish opacity"><input type="range" min="0" max="1" step=".05" value={opacity} onChange={e=>setOpacity(+e.target.value)}/></Field></div>
   {chosen&&<div className="measurement-result"><strong>{chosen.name}</strong><p className="muted">{chosen.description}</p>
    {applicable>0&&<p>Approx. {purchase} {chosen.unit} · {money(purchase*chosen.rate+applicable*chosen.labour)} including labour</p>}</div>}
   <ErrorBox message={err||(error?errorText(error):'')}/>
   <div className="modal-actions"><button className="primary" disabled={!mid||busy} onClick={()=>apply()}><Check size={16}/> Save appearance</button>
    {r.assignment&&<button className="secondary" disabled={busy} onClick={remove}>Remove finish</button>}
    <button className="secondary" onClick={next} disabled={leaving||busy}>Design studio <ArrowRight size={16}/></button>
    <button className="secondary" onClick={onSkip} disabled={leaving||busy||!p.regions?.some(x=>x.assignment)}>Skip Design studio <ArrowRight size={16}/></button></div>
  </section>
 </div>
}
function DesignStudio({p,update,next}:{p:Project;update:(p:Project)=>void;next:()=>void}){
 const [instructions,setInstructions]=useState(''),[busy,setBusy]=useState(false),[err,setErr]=useState(''),[chosen,setChosen]=useState(''),[slider,setSlider]=useState(50)
 const {data:health}=useQuery({queryKey:['health'],queryFn:async()=>(await api.get('/health')).data})
 const [photoId,setPhotoId]=useState(p.images?.at(-1)?.id||'')
 const [palette,setPalette]=useState<{region_id:string;label:string;color:string}[]>([])
 async function suggest(){setBusy(true);setErr('');try{const r=await api.post('/projects/'+p.id+'/palette',{method:'ai',instructions,image_id:photoId});setPalette(r.data)}catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 async function applyPalette(){setBusy(true);setErr('');try{for(const item of palette){const region=p.regions?.find(r=>r.id===item.region_id);if(!region?.assignment)continue;await api.put('/projects/'+p.id+'/regions/'+region.id+'/assignment',{...region.assignment,color:item.color})}update(await getProject(p.id));setPalette([])}catch(e){setErr(errorText(e));update(await getProject(p.id))}finally{setBusy(false)}}
 const designs=p.designs||[],d=designs.find(x=>x.id===chosen)||designs.at(-1),original=p.images?.find(i=>i.id===d?.image_id)||p.images?.at(-1)
 async function generate(method:'simulation'|'ai'){setBusy(true);setErr('');try{const r=await api.post('/projects/'+p.id+'/jobs',{method,instructions,image_id:photoId});const result=await waitJob(p.id,r.data.id);update(await getProject(p.id));setChosen(result.design_id)}catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 async function select(){if(!d)return;try{const r=await api.post<Project>('/projects/'+p.id+'/designs/'+d.id+'/select');update(r.data)}catch(e){setErr(errorText(e))}}
 async function skip(){setBusy(true);setErr('');try{
  const r=await api.post<Project>('/projects/'+p.id+'/designs/use-live')
  update(r.data);next()
 }catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 return <div className="panel form-stack"><div className="panel-heading"><h2>Design studio</h2>
 <button className="primary" disabled={busy||!p.regions?.some(r=>r.assignment)} onClick={skip}>Skip · Use live preview <ArrowRight size={16}/></button></div>
 <p className="muted">Skip to use your latest saved material preview in the report. Previews are conceptual. Verify geometry and materials on site.</p>
 {((p.images?.length||0)>1)&&<Field label="Photograph"><select value={photoId} onChange={e=>{setPhotoId(e.target.value);setPalette([])}}>{p.images?.map((im,i)=><option key={im.id} value={im.id}>Photograph {i+1}</option>)}</select></Field>}
 <Field label="Design instructions"><textarea rows={3} value={instructions} onChange={e=>setInstructions(e.target.value)} placeholder="Describe the finish and lighting you want"/></Field>
 {health?.vision_provider&&health.vision_provider!=='none'&&<div className="modal-actions"><button className="secondary" disabled={busy} onClick={suggest}><Sparkles size={16}/> Suggest colors with {health.vision_provider}</button></div>}
 {!!palette.length&&<div className="form-stack">{palette.map(x=><div key={x.region_id}><span style={{display:'inline-block',width:18,height:18,background:x.color,marginRight:8}}/>{x.label} · {x.color}</div>)}<button className="secondary" disabled={busy} onClick={applyPalette}>Apply suggested colors</button></div>}
 <p className="muted">{health?.preview_mode==='inpaint'?'Local AI rendering is enabled.':'Previews render selected materials locally. Enable local inpainting for generative edits.'}</p>
 <div className="modal-actions"><button className="primary" disabled={busy} onClick={()=>generate('simulation')}><Palette size={16}/> {busy?'Processing…':'Generate simulation'}</button>{health?.preview_mode==='inpaint'&&<button className="secondary" disabled={busy} onClick={()=>generate('ai')}><Sparkles size={16}/> {health?.preview_mode==='inpaint'?'Generate local AI preview':'Generate material preview'}</button>}</div>
 <ErrorBox message={err}/>
 {d&&original&&<><div className="compare"><img src={media(p.id,d.path)} alt="Renovation preview"/><img className="compare-original" style={{clipPath:'inset(0 '+(100-slider)+'% 0 0)'}} src={media(p.id,original.processed)} alt="Original house"/><div className="compare-line" style={{left:slider+'%'}}/><span className="compare-label left">Original</span><span className="compare-label right">{d.method==='ai'?'AI preview':'Material simulation'}</span></div>
 <input aria-label="Compare original and preview" type="range" min="0" max="100" value={slider} onChange={e=>setSlider(+e.target.value)}/>
 <Field label="Design version"><select value={d.id} onChange={e=>setChosen(e.target.value)}>{designs.map((x,i)=><option key={x.id} value={x.id}>Version {i+1} · {x.method}{x.selected?' · Final':''}</option>)}</select></Field>
 <div className="modal-actions"><button className="secondary" onClick={select}><Check size={16}/> {d.selected?'Selected final design':'Select final design'}</button><a className="secondary" href={media(p.id,d.path)} download><Download size={16}/> Download image</a></div></>}
 </div>
}
function Measurements({p,update,next}:{p:Project;update:(p:Project)=>void;next:()=>void}){
 const [rid,setRid]=useState(p.regions?.[0]?.id||''),r=p.regions?.find(x=>x.id===rid)
 const fresh=(id:string):MeasureInput=>({region_id:id,method:'wall',unit:'ft',area_unit:'sqft',width:20,height:10,openings:0,perimeter:0,segments:[],reference:{}})
 const [form,setForm]=useState<MeasureInput>(r?.measurement?.inputs||fresh(rid)),[err,setErr]=useState(''),[busy,setBusy]=useState(false),[segments,setSegments]=useState('')
 function choose(id:string){setRid(id);setRefBox([]);const m=p.regions?.find(x=>x.id===id)?.measurement?.inputs;setForm(m||fresh(id));setSegments(m?.segments.join(', ')||'');setErr('')}
 function patch<K extends keyof MeasureInput>(k:K,v:MeasureInput[K]){setForm(f=>({...f,[k]:v}))}
 const photo=p.images?.find(i=>i.id===r?.image_id)
 const [referenceMode,setReferenceMode]=useState<'door'|'known'>('door'),[refBox,setRefBox]=useState<number[]>([]),[refWidth,setRefWidth]=useState(3),[refHeight,setRefHeight]=useState(7),[overwrite,setOverwrite]=useState(false)
 async function autoMeasure(){
  if(!photo)return
  setBusy(true);setErr('')
  try{
   const data={image_id:photo.id,overwrite,unit:'ft',...(referenceMode==='known'?{reference:{box:refBox,width:refWidth,height:refHeight}}:{})}
   const res=await api.post<Project>('/projects/'+p.id+'/measurements/auto',data)
   update(res.data);const m=res.data.regions?.find(x=>x.id===rid)?.measurement?.inputs;if(m)setForm(m)
  }catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 const totalArea=(p.regions||[]).filter(x=>x.image_id===photo?.id&&x.assignment&&x.measurement).reduce((sum,x)=>sum+(x.measurement?.result.net_sqft||0),0)
 const totalRail=(p.regions||[]).filter(x=>x.image_id===photo?.id&&x.assignment&&x.measurement).reduce((sum,x)=>sum+(x.measurement?.result.length_m||0),0)
 async function save(e:React.FormEvent){e.preventDefault();setBusy(true);setErr('');try{const f={...form,region_id:rid,segments:segments.split(',').map(Number).filter(n=>n>0)};const res=await api.put<Project>('/projects/'+p.id+'/measurements',f);update(res.data);setForm(f)}catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 if(!p.regions?.length)return <Empty title="No regions to measure">Confirm at least one building region first.</Empty>
 return <div className="panel form-stack"><h2>Surface measurements</h2><p className="muted">Enter real dimensions for each surface. A single photograph cannot establish real scale.</p>
 <div className="measurement-result form-stack"><h3>Automatic measurement</h3>
 <p className="muted">Calculate all confirmed regions in this photograph using a standard 3 × 7 ft door or a known reference. Measurements are approximate and assume a shared plane.</p>
 <Field label="Scale reference"><select value={referenceMode} onChange={e=>{setReferenceMode(e.target.value as 'door'|'known');setRefBox([])}}><option value="door">Detected door · assume 3 × 7 ft</option><option value="known">Known rectangle</option></select></Field>
 {referenceMode==='known'&&<><div className="form-grid"><Field label="Reference width (ft)"><input type="number" min=".01" step="any" value={refWidth} onChange={e=>setRefWidth(+e.target.value)}/></Field><Field label="Reference height (ft)"><input type="number" min=".01" step="any" value={refHeight} onChange={e=>setRefHeight(+e.target.value)}/></Field></div>
 <p className="muted">Click opposite corners of the reference on the photo.</p>
 {photo&&<div className="reference-image" onClick={e=>{const rect=e.currentTarget.getBoundingClientRect(),pt=[(e.clientX-rect.left)/rect.width,(e.clientY-rect.top)/rect.height];setRefBox(b=>b.length===2?[...b,...pt]:pt)}}><img src={media(p.id,photo.processed)} alt="Mark scale reference"/>{refBox.length===4&&<span style={{left:Math.min(refBox[0],refBox[2])*100+'%',top:Math.min(refBox[1],refBox[3])*100+'%',width:Math.abs(refBox[2]-refBox[0])*100+'%',height:Math.abs(refBox[3]-refBox[1])*100+'%'}}/>}</div>}</>}
 <label className="check-label"><input type="checkbox" checked={overwrite} onChange={e=>setOverwrite(e.target.checked)}/> Replace manual measurements</label>
 <button className="primary" disabled={busy||(referenceMode==='known'&&refBox.length!==4)} onClick={autoMeasure}><Calculator size={16}/> Calculate all regions</button>
 <div className="detail-grid"><div><small>Assigned measured area</small><strong>{totalArea.toFixed(2)} sq ft</strong></div><div><small>Railing length</small><strong>{(totalRail/.3048).toFixed(2)} ft</strong></div></div>
 </div><ErrorBox message={err}/>
 <form className="form-stack" onSubmit={save}>
 <div className="form-grid"><Field label="Region"><select value={rid} onChange={e=>choose(e.target.value)}>{p.regions.map(x=><option key={x.id} value={x.id}>{x.label}</option>)}</select></Field>
 <Field label="Measurement method"><select value={form.method} onChange={e=>patch('method',e.target.value as MeasureInput['method'])}>{form.method==='auto'&&<option value="auto">Automatic estimate</option>}<option value="wall">Wall / rectangle</option><option value="pillar">Pillar</option><option value="railing">Railing segments</option><option value="reference">Planar reference</option></select></Field></div>
 <div className="form-grid"><Field label="Length unit"><select value={form.unit} onChange={e=>patch('unit',e.target.value as MeasureInput['unit'])}>{['ft','in','m','cm'].map(x=><option key={x}>{x}</option>)}</select></Field>
 <Field label="Opening area unit"><select value={form.area_unit} onChange={e=>patch('area_unit',e.target.value as MeasureInput['area_unit'])}><option value="sqft">Square feet</option><option value="sqm">Square metres</option></select></Field></div>
 {form.method==='wall'&&<div className="form-grid"><Field label="Width"><input type="number" min=".001" step="any" required value={form.width} onChange={e=>patch('width',+e.target.value)}/></Field><Field label="Height"><input type="number" min=".001" step="any" required value={form.height} onChange={e=>patch('height',+e.target.value)}/></Field></div>}
 {form.method==='pillar'&&<div className="form-grid"><Field label="Exposed perimeter"><input type="number" min=".001" step="any" required value={form.perimeter} onChange={e=>patch('perimeter',+e.target.value)}/></Field><Field label="Height"><input type="number" min=".001" step="any" required value={form.height} onChange={e=>patch('height',+e.target.value)}/></Field></div>}
 {form.method==='railing'&&<Field label="Segment lengths" hint="Separate lengths with commas"><input required value={segments} onChange={e=>setSegments(e.target.value)} placeholder="8, 12, 6"/></Field>}
 {form.method==='reference'&&<><div className="form-grid">{(['width','height'] as const).map(k=><Field key={k} label={'Reference '+k}><input type="number" min=".001" step="any" required value={form.reference[k]||''} onChange={e=>patch('reference',{...form.reference,[k]:+e.target.value})}/></Field>)}</div>
 <p className="muted">Click opposite corners of a known rectangular object on the same plane as the region. This assumes an axis aligned plane.</p>
 {photo&&<div className="reference-image" onClick={e=>{const rect=e.currentTarget.getBoundingClientRect(),pt=[(e.clientX-rect.left)/rect.width,(e.clientY-rect.top)/rect.height];const box=form.reference.box;patch('reference',{...form.reference,box:box?.length===2?[...box,...pt]:pt})}}>
 <img src={media(p.id,photo.processed)} alt="Mark reference rectangle"/>{form.reference.box?.length===4&&<span style={{left:Math.min(form.reference.box[0],form.reference.box[2])*100+'%',top:Math.min(form.reference.box[1],form.reference.box[3])*100+'%',width:Math.abs(form.reference.box[2]-form.reference.box[0])*100+'%',height:Math.abs(form.reference.box[3]-form.reference.box[1])*100+'%'}}/>}</div>}</>}
 {form.method!=='railing'&&form.method!=='auto'&&<Field label="Total openings area"><input type="number" min="0" step="any" required value={form.openings} onChange={e=>patch('openings',+e.target.value)}/></Field>}
 {form.method==='auto'&&<p className="muted">Choose a manual method above to replace this automatic estimate.</p>}
 <button className="primary" disabled={busy||form.method==='auto'}><Save size={16}/> {busy?'Calculating…':'Calculate and save measurement'}</button></form>
 {r?.measurement&&<div className="measurement-result"><h3>Saved calculation</h3><div className="detail-grid"><div><small>Gross area</small><strong>{r.measurement.result.gross_sqm.toFixed(2)} m²</strong></div><div><small>Openings</small><strong>{r.measurement.result.opening_sqm.toFixed(2)} m²</strong></div><div><small>Net area</small><strong>{r.measurement.result.net_sqft.toFixed(2)} sq ft</strong></div><div><small>Length</small><strong>{r.measurement.result.length_m.toFixed(2)} m</strong></div></div><p className="muted">{r.measurement.result.note}</p></div>}
 <button className="secondary" onClick={next}>Go to estimation <ArrowRight size={16}/></button></div>
}
const defaults:EstimateSettings={additional:0,tax_rate:0,tax_included:false,overrides:{}}
export function Estimation({p,next}:{p:Project;next:()=>void}){
 const qc=useQueryClient(),[settings,setSettings]=useState<EstimateSettings>(()=>({...defaults,...p.estimate?.settings,overrides:p.estimate?.settings?.overrides||{}})),[result,setResult]=useState(p.estimate?.result),[err,setErr]=useState(''),[busy,setBusy]=useState(false)
 const regs=(p.regions||[]).filter(r=>r.assignment&&r.confirmed)
 const fingerprint=JSON.stringify(regs.map(r=>[r.id,r.assignment,r.measurement]))
 const config=JSON.stringify(settings)
 const [savedKey,setSavedKey]=useState('')
 const currentKey=config+'|'+fingerprint
 useEffect(()=>{
  if(!regs.length)return
  let active=true
  const timer=setTimeout(async()=>{setBusy(true);try{
   const r=await api.post<Project['estimate']>('/projects/'+p.id+'/estimation',JSON.parse(config))
   if(active&&r.data){setResult(r.data.result);setSavedKey(config+'|'+fingerprint);setErr('');qc.setQueryData<Project>(['project',p.id],old=>old?{...old,estimate:r.data}:old);qc.invalidateQueries({queryKey:['projects']})}
  }catch(e){if(active){setErr(errorText(e));setResult(undefined)}}finally{if(active)setBusy(false)}
  },600)
  return()=>{active=false;clearTimeout(timer)}
 },[p.id,config,fingerprint])
 function override(rid:string,k:keyof Override,v:number){setSettings(s=>({...s,overrides:{...s.overrides,[rid]:{...s.overrides[rid],[k]:v}}}))}
 if(!regs.length)return <Empty title="No assigned regions">Assign materials and measurements before estimating costs.</Empty>
 return <div className="panel form-stack"><div className="panel-heading"><h2>Cost estimation</h2><span className="muted">{busy?'Recalculating…':'Calculates automatically'}</span></div>
 <p className="muted">Rates are in Indian rupees. Edit assumptions for each region to update the estimate.</p>
 {regs.map(r=>{const item=result?.items.find(i=>i.region_id===r.id);const o=settings.overrides[r.id]||{};return <div className="estimate-region" key={r.id}><h3>{r.label}</h3>{item?<p className="muted">{item.material} · {item.applicable.toFixed(2)} {item.applicable_unit}</p>:<p className="muted">Calculating approximate dimensions…</p>}
 {item&&<><p className="muted">{item.measurement_note}</p><div className="form-grid three">{([['coverage','Coverage / unit',item.coverage],['coats','Coats',item.coats],['wastage','Wastage %',item.wastage],['rate','Material rate ₹',item.rate],['labour','Labour rate ₹',item.labour_rate],['quantity','Quantity',item.quantity]] as [keyof Override,string,number][]).map(([k,label,def])=><Field key={k} label={label}><input type="number" min={k==='rate'||k==='labour'||k==='wastage'?0:.01} step="any" value={o[k]??def} onChange={e=>override(r.id,k,+e.target.value)}/></Field>)}</div>
 <div className="estimate-line"><span>{item.base} base units + {item.wastage}% wastage</span><strong>{money(item.total)}</strong></div><button className="text-btn" onClick={()=>setSettings(s=>{const n={...s.overrides};delete n[r.id];return {...s,overrides:n}})}>Reset overrides</button></>}</div>})}
 <div className="form-grid"><Field label="Additional charges (₹)"><input type="number" min="0" step="any" value={settings.additional} onChange={e=>setSettings(s=>({...s,additional:+e.target.value}))}/></Field>
 <Field label="Tax rate (%)"><input type="number" min="0" max="100" step="any" value={settings.tax_rate} onChange={e=>setSettings(s=>({...s,tax_rate:+e.target.value}))}/></Field></div>
 <label className="check-label"><input type="checkbox" checked={settings.tax_included} onChange={e=>setSettings(s=>({...s,tax_included:e.target.checked}))}/> Tax included in subtotal</label>
 <ErrorBox message={err}/>
 {result&&<Suspense fallback={null}><CostChart result={result}/></Suspense>}
 {result&&<div className="totals">{([['Materials',result.material_cost],['Labour',result.labour_cost],['Additional',result.additional],['Tax',result.tax]] as [string,number][]).map(([k,v])=><div key={k}><span>{k}</span><strong>{money(v)}</strong></div>)}<div className="grand"><span>Grand total</span><strong>{money(result.total)}</strong></div></div>}
 <button className="primary" disabled={!result||busy||!!err||savedKey!==currentKey} onClick={next}>Review report <ArrowRight size={16}/></button></div>
}
function ReportPanel({p,back}:{p:Project;back:()=>void}){
 const [err,setErr]=useState(''),[busy,setBusy]=useState(false)
 async function save(){setBusy(true);try{await download('/projects/'+p.id+'/report','renovation-report.pdf')}catch(e){setErr(errorText(e))}finally{setBusy(false)}}
 return <div className="panel form-stack"><h2>Renovation report</h2><p className="muted">Download the saved estimate with project details, measurements, selected finishes and assumptions.</p>
 {p.estimate&&!p.estimate.stale?<><div className="totals"><div className="grand"><span>Saved estimate</span><strong>{money(p.estimate.result.total)}</strong></div></div>
 <button className="primary" disabled={busy} onClick={save}><Download size={16}/> Download PDF report</button></>:<Empty title={p.estimate?"Estimate needs updating":"No saved estimate"}>Calculate an estimate before downloading the report.</Empty>}
 <ErrorBox message={err}/><button className="secondary" onClick={back}>Review estimation</button></div>
}
