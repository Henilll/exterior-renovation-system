import {useEffect,useRef,useState} from 'react'
import {Stage,Layer,Image as KImage,Line,Circle,Text} from 'react-konva'
import {MousePointer2,PenTool,Hand,ZoomIn,ZoomOut,Undo2,Redo2,Trash2,Save,Scan,Check,RotateCcw,Sparkles,Plus,CheckCircle2,SlidersHorizontal} from 'lucide-react'
import {api,errorText,media} from '../services/api'
import type {Project,Point,Region} from '../types'
import {Field,ErrorBox} from './ui'
import {useUI} from '../stores/ui'

const labels=['Main exterior wall','Side wall','Boundary wall','Parapet wall','Roof edge','Balcony','Pillar','Window glass','Window frame','Window','Front door','Glass door','Door frame','Door','Garage door','Railing','Glass railing','Metal railing','Gate','Gate pillar','Roof slab','Soffit','Sunshade','Facade panel','Wall cladding','Steps','Terrace','Screen grille','Drainpipe','Other']
type Proposal={points:Point[];label:string;confidence:number|null;outline_method:string;index:number}
const clamp=(v:number)=>Math.max(0,Math.min(1,v))
export function RegionEditor({project,onChange}:{project:Project;onChange:(p:Project)=>void}){
 const images=project.images||[],[imageId,setImageId]=useState(images.at(-1)?.id||'')
 const image=images.find(i=>i.id===imageId)||images.at(-1)
 const [bitmap,setBitmap]=useState<HTMLImageElement|null>(null),[width,setWidth]=useState(700)
 const wrap=useRef<HTMLDivElement>(null),stage=useRef<any>(null)
 const [mode,setMode]=useState<'select'|'draw'|'pan'>('select'),[zoom,setZoom]=useState(1),[pan,setPan]=useState({x:0,y:0})
 const [selected,setSelected]=useState<string|null>(null),[points,setPoints]=useState<Point[]>([]),[label,setLabel]=useState('Main exterior wall')
 const [history,setHistory]=useState<Point[][]>([]),[future,setFuture]=useState<Point[][]>([]),[dirty,setDirty]=useState(false)
 const [overlay,setOverlay]=useState(.24),[outline,setOutline]=useState('#67a7ff')
 const [err,setErr]=useState(''),[busy,setBusy]=useState(false),[suggestions,setSuggestions]=useState<Point[][]>([])
 const [proposals,setProposals]=useState<Proposal[]>([]),[jobId,setJobId]=useState(''),[detectIndex,setDetectIndex]=useState<number|null>(null)
 const [detecting,setDetecting]=useState(false)
 const [picked,setPicked]=useState<number[]>([]),[sizeW,setSizeW]=useState(''),[sizeH,setSizeH]=useState(''),[sizeOpen,setSizeOpen]=useState('0')
 const [sizeBusy,setSizeBusy]=useState(false)
 const notify=useUI(s=>s.notify)
 const regs=(project.regions||[]).filter(r=>r.image_id===image?.id)
 useEffect(()=>{const el=wrap.current;if(!el)return;const ob=new ResizeObserver(e=>setWidth(Math.max(200,e[0].contentRect.width)));ob.observe(el);return()=>ob.disconnect()},[])
 useEffect(()=>{if(!image)return;const im=new window.Image();im.onload=()=>setBitmap(im);im.onerror=()=>setErr('Could not load image');im.src=media(project.id,image.processed);return()=>{im.onload=null}},[image?.processed,project.id])
 useEffect(()=>{const fn=(e:BeforeUnloadEvent)=>{if(dirty){e.preventDefault();e.returnValue=''}};window.addEventListener('beforeunload',fn);return()=>window.removeEventListener('beforeunload',fn)},[dirty])
 useEffect(()=>{
  const check=(e:Event)=>{if(dirty&&!window.confirm('Discard unsaved region changes?'))e.preventDefault()}
  const click=(e:MouseEvent)=>{const a=(e.target as HTMLElement).closest('a');if(a&&dirty&&!window.confirm('Discard unsaved region changes?')){e.preventDefault();e.stopPropagation()}}
  window.addEventListener('studio-check-unsaved',check);document.addEventListener('click',click,true)
  return()=>{window.removeEventListener('studio-check-unsaved',check);document.removeEventListener('click',click,true)}
 },[dirty])
 useEffect(()=>{
  if(!image)return
  let live=true
  setProposals([]);setPicked([]);setJobId('');setDetectIndex(null)
  async function load(){
   try{
    const {data}=await api.get('/projects/'+project.id+'/detection',{params:{image_id:image!.id}})
    if(!live||!data)return
    setJobId(data.id)
    let result=data.result
    if(data.status==='queued'||data.status==='running'){
     setDetecting(true);result=await waitJob(project.id,data.id)
    }else if(data.status==='failed'){setErr(data.error||'Automatic detection failed');return}
    if(live&&result)setProposals((result.proposals||[]).map((p:Proposal,index:number)=>({...p,index})).filter((p:Proposal)=>!(result.reviewed||[]).includes(p.index)))
   }catch(e){if(live)setErr(errorText(e))}finally{if(live)setDetecting(false)}
  }
  load();return()=>{live=false}
 },[image?.id,project.id])
 async function autoDetect(){
  if(!image)return;setDetecting(true);setErr('');setPicked([])
  try{
   const {data}=await api.post('/projects/'+project.id+'/detection',{image_id:image.id})
   setJobId(data.id);const result=await waitJob(project.id,data.id)
   setProposals((result.proposals||[]).map((p:Proposal,index:number)=>({...p,index})).filter((p:Proposal)=>!(result.reviewed||[]).includes(p.index)))
   if(!result.proposals?.length)setErr('No building parts detected. Try a clearer photo or draw a region.')
  }catch(e){setErr(errorText(e))}finally{setDetecting(false)}
 }
 function toggleProposal(index:number){
  setPicked(v=>v.includes(index)?v.filter(i=>i!==index):[...v,index])
 }
 function selectProposal(p:Proposal){
  if(!allow())return
  resetLocal();setDetectIndex(p.index);setPoints(p.points);setLabel(p.label);setDirty(true)
 }
 async function decide(indices:number[],decision:'confirm'|'dismiss'){
  if(!jobId||!indices.length)return
  try{
   const overrides=Object.fromEntries(proposals.filter(p=>indices.includes(p.index)).map(p=>[p.index,{label:p.label,points:p.points}]))
   const {data}=await api.post<Project>('/projects/'+project.id+'/detection/'+jobId+'/'+decision,{indices,...(decision==='confirm'?{overrides}:{})})
   onChange(data);setProposals(v=>v.filter(p=>!indices.includes(p.index)))
   setPicked(v=>v.filter(i=>!indices.includes(i)))
   if(detectIndex!==null&&indices.includes(detectIndex))resetLocal()
   if(decision==='confirm')notify('Added to renovation')
  }catch(e){setErr(errorText(e))}
 }
 const h=Math.round(width*(bitmap?bitmap.height/bitmap.width:0.65))
 function resetLocal(){setSizeW('');setSizeH('');setSizeOpen('0');setDetectIndex(null);setPoints([]);setSelected(null);setHistory([]);setFuture([]);setDirty(false);setMode('select')}
 function allow(){return !dirty||window.confirm('Discard unsaved region changes?')}
 function select(r:Region){if(!allow())return
  const m=r.measurement?.inputs
  const rail=r.label.toLowerCase().includes('rail')
  setSizeW(rail&&r.measurement?.result.length_m?String(+(r.measurement.result.length_m/.3048).toFixed(2)):m?.method==='wall'&&m.unit==='ft'?String(m.width):'')
  setSizeH(m?.method==='wall'&&m.unit==='ft'?String(m.height):'')
  setSizeOpen(String(+((r.measurement?.result.opening_sqm||0)/.09290304).toFixed(2)))
  setDetectIndex(null);setSelected(r.id);setPoints(r.points);setLabel(r.label);setHistory([]);setFuture([]);setDirty(false);setMode('select')}
 function resizeOutline(axis:0|1,percent:number){
  if(!points.length||!Number.isFinite(percent)||percent<=0)return
  const lo=Math.min(...points.map(p=>p[axis])),hi=Math.max(...points.map(p=>p[axis]))
  if(hi===lo)return
  const span=Math.min(1-lo,percent/100)
  change(points.map(p=>{const next:[number,number]=[...p];next[axis]=lo+(p[axis]-lo)*span/(hi-lo);return next}))
 }
 async function saveSize(){
  const rail=label.toLowerCase().includes('rail')
  if(!selected||dirty||!(+sizeW>0)||(!rail&&!(+sizeH>0)))return
  setSizeBusy(true);setErr('')
  try{const r=await api.put<Project>('/projects/'+project.id+'/measurements',{region_id:selected,method:rail?'railing':'wall',unit:'ft',area_unit:'sqft',width:+sizeW,height:+sizeH||1,openings:rail?0:(+sizeOpen||0),segments:rail?[+sizeW]:[]})
   onChange(r.data);notify('Physical size saved')
  }catch(e){setErr(errorText(e))}finally{setSizeBusy(false)}
 }
 function change(next:Point[]){setHistory(v=>[...v,points]);setFuture([]);setPoints(next);setDirty(true)}
 function undo(){if(!history.length)return;setFuture(v=>[points,...v]);setPoints(history[history.length-1]);setHistory(v=>v.slice(0,-1));setDirty(true)}
 function redo(){if(!future.length)return;setHistory(v=>[...v,points]);setPoints(future[0]);setFuture(v=>v.slice(1));setDirty(true)}
 function addPoint(){
  if(mode!=='draw')return
  const p=stage.current?.getPointerPosition();if(!p)return
  change([...points,[clamp((p.x-pan.x)/zoom/width),clamp((p.y-pan.y)/zoom/h)]])
 }
 function draw(){if(!allow())return;resetLocal();setLabel('Main exterior wall');setMode('draw');setDirty(true)}
 async function save(){
  if(!image||points.length<3||!label.trim()){setErr('Enter a label and at least three polygon points.');return}
  if(detectIndex!==null){
   setProposals(v=>v.map(p=>p.index===detectIndex?{...p,label,points}:p))
   setPicked(v=>v.includes(detectIndex)?v:[...v,detectIndex])
   resetLocal();setErr('');notify('Adjusted outline selected');return
  }
  setBusy(true);setErr('')
  try{const body={image_id:image.id,label,points,confirmed:true};const r=selected?await api.patch<Project>('/projects/'+project.id+'/regions/'+selected,body):await api.post<Project>('/projects/'+project.id+'/regions',body);onChange(r.data)
   resetLocal();notify('Region confirmed and saved')}
  catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 async function del(){if(!selected||!window.confirm('Delete this region and its measurement?'))return
  try{const r=await api.delete<Project>('/projects/'+project.id+'/regions/'+selected);onChange(r.data);resetLocal();notify('Region deleted')}catch(e){setErr(errorText(e))}
 }
 async function segment(){if(!image)return;setBusy(true);setErr('')
  try{const {data}=await api.post('/projects/'+project.id+'/segmentation',null,{params:{image_id:image.id}});const result=await waitJob(project.id,data.id);setSuggestions(result.polygons||[]);if(!result.polygons?.length)setErr('No usable masks detected. Draw a region manually.')}
  catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 const flat=(pts:Point[])=>pts.flatMap(([x,y])=>[x*width,y*h])
 return <div className="region-workflow">
 <section className="region-chooser panel">
  <div className="panel-heading"><div><div className="eyebrow">RENOVATION SELECTION</div><h2>Choose building parts</h2></div>
   <button className="primary" onClick={autoDetect} disabled={!image||detecting}><Sparkles size={16}/> {detecting?'Detecting…':'Detect parts'}</button></div>
  <p className="muted">Tap the parts you want to renovate. Adjust any outline before adding it, or draw a part manually.</p>
  {images.length>1&&<Field label="Photograph"><select value={image?.id} onChange={e=>{if(allow()){resetLocal();setImageId(e.target.value);setZoom(1);setPan({x:0,y:0})}}}>{images.map((i,n)=><option key={i.id} value={i.id}>Photo {n+1}</option>)}</select></Field>}
  {!dirty&&!selected&&<ErrorBox message={err}/>}
  {proposals.length>0&&<>
   <div className="horizontal-parts" aria-label="Detected building parts">
    {proposals.map(p=><div key={p.index} className={'part-card '+(picked.includes(p.index)?'part-picked':'')}>
     <button className="part-toggle" aria-pressed={picked.includes(p.index)} onClick={()=>toggleProposal(p.index)}>
      <span className="part-check">{picked.includes(p.index)?<Check size={15}/>:<Plus size={15}/>}</span><strong>{p.label}</strong>
     </button>
     <button className="part-adjust" onClick={()=>selectProposal(p)}><SlidersHorizontal size={13}/> Adjust outline</button>
    </div>)}
   </div>
   <div className="part-actions"><span className="muted">{picked.length} selected</span>
    <button className="secondary" onClick={()=>setPicked(proposals.map(p=>p.index))}>Select all</button>
    <button className="text-btn" onClick={()=>setPicked([])}>Clear selection</button>
    <button className="primary" disabled={!picked.length||busy} onClick={()=>decide(picked,'confirm')}><CheckCircle2 size={16}/> Add selected</button>
   </div>
  </>}
  {regs.length>0&&<><h3>Renovation parts · {regs.length}</h3>
   <div className="horizontal-parts">{regs.map((r,i)=><button key={r.id} className={'saved-part '+(selected===r.id?'part-picked':'')} onClick={()=>select(r)}><span className="region-number">{i+1}</span>{r.label}<SlidersHorizontal size={14}/></button>)}</div>
  </>}
 </section>
 <div className="editor-layout"><div className="editor-main">
  <div className="editor-toolbar"><div className="tool-group">
   {([{m:'select',Icon:MousePointer2,t:'Select'},{m:'draw',Icon:PenTool,t:'Draw polygon'},{m:'pan',Icon:Hand,t:'Pan'}] as const).map(({m,Icon,t})=><button key={m} title={t} className={'tool '+(mode===m?'chosen':'')} onClick={()=>m==='draw'?draw():setMode(m)}><Icon size={17}/><span>{t}</span></button>)}
  </div><div className="tool-group"><button className="tool" title="Zoom out" onClick={()=>setZoom(z=>Math.max(1,z-.25))}><ZoomOut size={17}/></button><button className="tool" title="Zoom in" onClick={()=>setZoom(z=>Math.min(4,z+.25))}><ZoomIn size={17}/></button><button className="tool" title="Reset view" onClick={()=>{setZoom(1);setPan({x:0,y:0})}}><RotateCcw size={16}/></button><button className="tool" title="Undo" disabled={!history.length} onClick={undo}><Undo2 size={17}/></button><button className="tool" title="Redo" disabled={!future.length} onClick={redo}><Redo2 size={17}/></button></div></div>
  <div ref={wrap} className="canvas-wrap">{image&&bitmap?<Stage ref={stage} width={width} height={h} scaleX={zoom} scaleY={zoom} x={pan.x} y={pan.y} draggable={mode==='pan'} onDragEnd={(e:any)=>{if(e.target===stage.current)setPan({x:e.target.x(),y:e.target.y()})}} onMouseDown={addPoint} onTouchStart={addPoint}>
   <Layer><KImage image={bitmap} width={width} height={h} listening={false}/>
    {regs.filter(r=>r.id!==selected).map(r=><Line key={r.id} points={flat(r.points)} closed fill={"rgba(71,145,255,"+overlay+")"} stroke={outline} strokeWidth={2} listening={mode==='select'} onClick={()=>select(r)} onTap={()=>select(r)}/>)}
    {proposals.filter(p=>p.index!==detectIndex).map(p=><Line key={'proposal-'+p.index} points={flat(p.points)} closed fill={picked.includes(p.index)?"rgba(50,205,130,.34)":"rgba(255,190,70,.16)"} stroke={picked.includes(p.index)?"#32cd82":"#ffbe46"} strokeWidth={2} listening={mode==='select'} onClick={()=>toggleProposal(p.index)} onTap={()=>toggleProposal(p.index)}/>)}
    {points.length>0&&<Line points={flat(points)} closed={points.length>=3} fill={"rgba(75,153,255,"+overlay+")"} stroke={outline} strokeWidth={2.5} draggable={mode==='select'&&(!!selected||detectIndex!==null)} listening={mode==='select'} onDragEnd={(e:any)=>{const dx=e.target.x()/width,dy=e.target.y()/h;e.target.position({x:0,y:0});change(points.map(([x,y])=>[clamp(x+dx),clamp(y+dy)]))}}/>}
    {mode==='select'&&(selected||detectIndex!==null)&&points.map(([x,y],i)=><Circle key={i} x={x*width} y={y*h} radius={6} fill="#fff" stroke="#327be9" strokeWidth={2} draggable onDragEnd={(e:any)=>{const n=[...points];n[i]=[clamp(e.target.x()/width),clamp(e.target.y()/h)];change(n)}}/>)}
    {mode==='draw'&&points.map(([x,y],i)=><Circle key={i} x={x*width} y={y*h} radius={4} fill="#fff" stroke="#327be9"/>)}
    {regs.filter(r=>r.id!==selected).map(r=><Text key={r.id} x={r.points[0][0]*width} y={r.points[0][1]*h-16} text={r.label} fontSize={12} fill="white" listening={false}/>)}
   </Layer></Stage>:<div className="canvas-empty">Upload a photograph to begin.</div>}</div>
  <div className="editor-hint">{mode==='draw'?'Click each corner of the surface, then confirm the region.':mode==='pan'?'Drag the image to pan.':'Select an outlined region to move it or drag its corner handles.'}</div>
  {suggestions.length>0&&<div className="panel"><h3>Suggested masks</h3><p className="muted">Choose a mask, assign a label and confirm it.</p><div className="suggestions">{suggestions.map((p,i)=><button className="secondary" key={i} onClick={()=>{if(allow()){resetLocal();setPoints(p);setDirty(true);setLabel('Other');setMode('select');setSuggestions([])}}}>Mask {i+1}</button>)}</div></div>}
 </div><aside className="editor-side"><div className="panel"><h3>Building regions</h3><p className="muted">Outline and confirm each surface.</p>
  <details><summary>Outline display options</summary>
  <Field label="Overlay opacity"><input type="range" min="0" max="1" step=".05" value={overlay} onChange={e=>setOverlay(+e.target.value)}/></Field><Field label="Outline color"><input type="color" value={outline} onChange={e=>setOutline(e.target.value)}/></Field></details>
  <button className="secondary full" onClick={draw} disabled={!image}><PenTool size={16}/> Draw region</button>
  <button className="secondary full" onClick={segment} disabled={!image||busy}><Scan size={16}/> {busy?'Processing…':'Suggest masks with local SAM'}</button>
 </div>
 {(dirty||selected||mode==='draw')&&<div className="panel form-stack"><h3>{selected?'Edit region':'Confirm region'}</h3><Field label="Region label"><input list="region-labels" value={label} onChange={e=>{setLabel(e.target.value);setDirty(true)}}/><datalist id="region-labels">{labels.map(l=><option key={l} value={l}/>)}</datalist></Field>
 {points.length>=3&&<><p className="muted">Drag the handles on the photo or adjust the outline size.</p>
 <div className="form-grid">{([0,1] as const).map(axis=>{
  const span=(Math.max(...points.map(p=>p[axis]))-Math.min(...points.map(p=>p[axis])))*100
  return <Field key={axis} label={axis===0?'Photo width (%)':'Photo height (%)'}><input type="number" min=".1" max="100" step=".1" value={Number(span.toFixed(1))} onChange={e=>resizeOutline(axis,+e.target.value)}/></Field>
 })}</div></>}
 <ErrorBox message={err}/>
 <button className="primary full" disabled={busy||points.length<3} onClick={save}><Save size={16}/> {detectIndex!==null?'Save outline adjustment':'Save region'}</button>
 {selected&&<button className="secondary full danger" onClick={del}><Trash2 size={16}/> Delete region</button>}
 <button className="text-btn" onClick={()=>{if(allow())resetLocal()}}>Cancel editing</button>
 {selected&&<><h3>Physical size</h3><p className="muted">Enter measured width and height in feet to override the automatic area.</p>
 <div className="form-grid"><Field label={label.toLowerCase().includes('rail')?'Length (ft)':'Width (ft)'}><input type="number" min=".01" step="any" value={sizeW} onChange={e=>setSizeW(e.target.value)}/></Field>
 {!label.toLowerCase().includes('rail')&&<Field label="Height (ft)"><input type="number" min=".01" step="any" value={sizeH} onChange={e=>setSizeH(e.target.value)}/></Field>}</div>
 {!label.toLowerCase().includes('rail')&&<Field label="Openings (sq ft)"><input type="number" min="0" step="any" value={sizeOpen} onChange={e=>setSizeOpen(e.target.value)}/></Field>}
 <button className="secondary" disabled={dirty||sizeBusy||!(+sizeW>0)||(!label.toLowerCase().includes('rail')&&!(+sizeH>0))} onClick={saveSize}>Save physical size</button></>}
 </div>}
 </aside></div></div>
}
export async function waitJob(pid:string,id:string){
 for(let i=0;i<150;i++){const {data}=await api.get('/projects/'+pid+'/jobs/'+id);if(data.status==='completed')return data.result;if(data.status==='failed')throw new Error(data.error||'Processing failed');await new Promise(r=>setTimeout(r,2000))}
 throw new Error('Processing is taking longer than expected. Reopen the workspace to check saved designs.')
}
