import {useState} from 'react'
import {useForm} from 'react-hook-form'
import {z} from 'zod'
import {zodResolver} from '@hookform/resolvers/zod'
import {Button} from '../components/ui/button'
import {Link,useNavigate,useSearchParams} from 'react-router-dom'
import {useQuery,useQueryClient} from '@tanstack/react-query'
import {ArrowUpRight,ArrowRight,Plus,FolderOpen,FileCheck2,FilePenLine,ScanLine,MapPin,Layers3,Clock3,MoreHorizontal,Copy,Trash2, Pencil, House, Search, Compass, Image as ImageIcon, Activity} from 'lucide-react'
import {api,getProjects,media,errorText} from '../services/api'
import {useUI} from '../stores/ui'
import type {Project} from '../types'
import {Badge,Busy,ErrorBox,Modal,Field,Empty} from '../components/ui'

const projectSchema=z.object({name:z.string().trim().min(1,'Project name is required').max(160),house_type:z.string(),location:z.string().max(160),customer:z.string().max(160),description:z.string().max(4000)})
type ProjectForm=z.infer<typeof projectSchema>
export function NewProjectModal(){
 const {newProject,setNewProject,notify}=useUI(),nav=useNavigate(),qc=useQueryClient()
 const [err,setErr]=useState('')
 const {register,handleSubmit,reset,formState:{errors,isSubmitting}}=useForm<ProjectForm>({resolver:zodResolver(projectSchema),defaultValues:{name:'',house_type:'Independent house',location:'',customer:'',description:''}})
 if(!newProject)return null
 function close(){reset();setErr('');setNewProject(false)}
 async function submit(data:ProjectForm){
  setErr('')
  try{const r=await api.post<Project>('/projects',data);qc.invalidateQueries({queryKey:['projects']});close();notify('Project created');nav('/projects/'+r.data.id)}
  catch(e){setErr(errorText(e))}
 }
 return <Modal title="Create a renovation project" onClose={close}><p className="muted">Start with the project details. You can add a house photo next.</p><form className="form-stack" onSubmit={handleSubmit(submit)}>
  <Field label="Project name"><input {...register('name')} placeholder="e.g. Courtyard Residence" maxLength={160} autoFocus/></Field>
  <ErrorBox message={errors.name?.message||''}/>
  <div className="form-grid"><Field label="House type"><select {...register('house_type')}>{['Independent house','Villa','Townhouse','Apartment','Other'].map(x=><option key={x}>{x}</option>)}</select></Field><Field label="Location"><input {...register('location')} placeholder="City, state"/></Field></div>
  <Field label="Customer name"><input {...register('customer')} placeholder="Optional"/></Field>
  <Field label="Description"><textarea {...register('description')} rows={3} placeholder="Project notes and goals"/></Field>
  <ErrorBox message={err}/><div className="modal-actions"><Button type="button" variant="secondary" onClick={close}>Cancel</Button><Button disabled={isSubmitting}>{isSubmitting?'Creating…':'Create project'} <ArrowRight size={16}/></Button></div>
 </form></Modal>
}
export function WorkflowModal(){
 const {workflow,setWorkflow}=useUI()
 if(!workflow)return null
 const steps=[['01','Create a project','Add the property details and upload an exterior photograph.'],['02','Outline building regions','Draw and confirm walls, balconies and other surfaces.'],['03','Choose materials','Assign finishes and generate a simulation or an AI preview.'],['04','Measure and estimate','Enter real dimensions, review costs and download a PDF.']]
 return <Modal title="Renovation workflow" onClose={()=>setWorkflow(false)}><div className="workflow-list">{steps.map(([n,t,d])=><div key={n}><span>{n}</span><section><strong>{t}</strong><p>{d}</p></section></div>)}</div><button className="primary" onClick={()=>{setWorkflow(false);useUI.getState().setNewProject(true)}}><Plus size={16}/> Create project</button></Modal>
}
function ProjectMenu({p}:{p:Project}){
 const [open,setOpen]=useState(false),[del,setDel]=useState(false),[err,setErr]=useState('')
 const qc=useQueryClient(),nav=useNavigate(),notify=useUI(s=>s.notify)
 async function duplicate(){try{const r=await api.post<Project>('/projects/'+p.id+'/duplicate');qc.invalidateQueries();nav('/projects/'+r.data.id);notify('Project duplicated')}catch(e){setErr(errorText(e))}setOpen(false)}
 async function remove(){try{await api.delete('/projects/'+p.id);qc.invalidateQueries();setDel(false);notify('Project deleted')}catch(e){setErr(errorText(e))}}
 return <div className="menu-wrap"><button className="icon-btn" aria-label={'Actions for '+p.name} onClick={()=>setOpen(!open)}><MoreHorizontal size={20}/></button>
 {open&&<div className="dropdown"><Link to={'/projects/'+p.id} onClick={()=>setOpen(false)}><Pencil size={15}/> Open workspace</Link><button onClick={duplicate}><Copy size={15}/> Duplicate</button><button className="danger" onClick={()=>{setOpen(false);setDel(true)}}><Trash2 size={15}/> Delete</button></div>}
 {del&&<Modal title="Delete project?" onClose={()=>setDel(false)}><p>Delete “{p.name}” and its saved images, measurements and estimates? This cannot be undone.</p><ErrorBox message={err}/><div className="modal-actions"><button className="secondary" onClick={()=>setDel(false)}>Cancel</button><button className="danger-btn" onClick={remove}>Delete project</button></div></Modal>}
 </div>
}
export function ProjectRow({p}:{p:Project}){
 return <article className="project-row"><Link className="project-thumb" to={'/projects/'+p.id}>{p.cover?<img src={media(p.id,p.cover)} alt={p.name+' exterior'}/>:<House size={30}/>}</Link>
  <div className="project-info"><div className="project-title"><Link to={'/projects/'+p.id}>{p.name}</Link><Badge status={p.status}/>{p.sample&&<span className="sample-tag">Sample</span>}</div>
   <p><MapPin size={14}/>{p.location||'Location not specified'}</p>
   <div className="project-meta"><span><Layers3 size={14}/>{p.house_type}</span><span><Clock3 size={14}/> {new Date(p.updated_at).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})}</span></div>
  </div><ProjectMenu p={p}/></article>
}
export function Overview(){
 const {setNewProject,setWorkflow}=useUI()
 const {data,isLoading,error}=useQuery({queryKey:['projects','overview'],queryFn:()=>getProjects()})
 const {data:activity}=useQuery({queryKey:['projects','activity'],queryFn:async()=>(await api.get<{id:string;project_id:string;project_name:string;action:string;created_at:string}[]>('/activity')).data})
 const stats=data?.stats
 const cards=[{label:'Total projects',value:stats?.projects,icon:FolderOpen,tone:'blue',caption:'Across your workspace'},
 {label:'In progress',value:stats?.in_progress,icon:ScanLine,tone:'amber',caption:'Active renovations'},
 {label:'Estimates',value:stats?.estimates,icon:FileCheck2,tone:'green',caption:'Projects with estimates'},
 {label:'Draft projects',value:stats?.drafts,icon:FilePenLine,tone:'violet',caption:'Ready to continue'}]
 return <div className="page overview"><div className="page-heading"><div><div className="eyebrow">WORKSPACE</div><h1>Overview</h1><p>Your exterior renovation workspace at a glance.</p></div></div>
  <section className="hero"><div className="hero-photo"/><div className="hero-shade"/><div className="hero-content"><div className="hero-kicker"><span/> RENOVATION WORKSPACE</div><h2>From exterior vision<br/>to a clear estimate.</h2><p>Visualize finishes, measure surfaces and plan your renovation in one workspace.</p>
   <div className="hero-actions"><Button onClick={()=>setNewProject(true)}><Plus size={17}/> New project</Button><button className="hero-link" onClick={()=>setWorkflow(true)}>Explore workflow <ArrowRight size={16}/></button></div>
  </div><div className="hero-index"><span className="hero-line"/> EXTERIOR STUDY</div></section>
  <div className="stats-grid">{cards.map(({label,value,icon:Icon,tone,caption})=><div className="stat-card" key={label}><div className="stat-top"><span className={'stat-icon '+tone}><Icon size={19}/></span><span>{label}</span></div><div className="stat-bottom"><strong>{value??'—'}</strong><small>{caption}</small></div></div>)}</div>
  <div className="section-heading"><div><div className="eyebrow">PROJECT ACTIVITY</div><h2>Recent projects</h2></div><Link className="subtle-link" to="/projects">View all projects <ArrowRight size={16}/></Link></div>
  {isLoading?<Busy/>:error?<ErrorBox message={errorText(error)}/>:data?.items.length?<div className="recent-list">{data.items.slice(0,4).map(p=><ProjectRow key={p.id} p={p}/>)}</div>:<Empty title="No projects yet">Create your first project to begin.</Empty>}
  {!!activity?.length&&<section className="activity-section"><div className="section-heading"><div><div className="eyebrow">WORKSPACE HISTORY</div><h2>Recent activity</h2></div></div>
   <div className="recent-list">{activity.slice(0,4).map(a=><Link className="activity-row" to={'/projects/'+a.project_id} key={a.id}><span className="stat-icon blue"><Activity size={17}/></span><span><strong>{a.action}</strong><small>{a.project_name}</small></span><time>{new Date(a.created_at).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})}</time></Link>)}</div></section>}
  <div className="quick-note"><span className="note-icon"><Compass size={18}/></span><span>Working with a new property? <button className="text-btn" onClick={()=>setWorkflow(true)}>See the renovation workflow <ArrowUpRight size={14}/></button></span></div>
 </div>
}
export function Projects(){
 const [params,setParams]=useSearchParams(),q=params.get('q')||'',status=params.get('status')||'',offset=Number(params.get('offset')||0)
 const {data,isLoading,error}=useQuery({queryKey:['projects','list',q,status,offset],queryFn:()=>getProjects(q,status,offset)})
 const setNew=useUI(s=>s.setNewProject)
 function change(k:string,v:string){const n=new URLSearchParams(params);if(v)n.set(k,v);else n.delete(k);if(k!=='offset')n.delete('offset');setParams(n)}
 return <div className="page"><div className="page-heading heading-row"><div><div className="eyebrow">WORKSPACE</div><h1>Projects</h1><p>Manage and reopen your renovation projects.</p></div><button className="primary" onClick={()=>setNew(true)}><Plus size={17}/> New project</button></div>
 <div className="filter-bar"><label className="search-input"><Search size={17}/><input value={q} onChange={e=>change('q',e.target.value)} placeholder="Search by name or location"/></label><select value={status} onChange={e=>change('status',e.target.value)}><option value="">All statuses</option>{['Draft','In progress','Completed'].map(x=><option key={x}>{x}</option>)}</select></div>
 {isLoading?<Busy/>:error?<ErrorBox message={errorText(error)}/>:data?.items.length?<div className="recent-list">{data.items.map(p=><ProjectRow key={p.id} p={p}/>)}</div>:<Empty title="No matching projects">Try another search or create a project.</Empty>}
 {data&&data.total>30&&<div className="pagination"><button className="secondary" disabled={!offset} onClick={()=>change('offset',String(Math.max(0,offset-30)))}>Previous</button><span>{offset+1}–{Math.min(offset+30,data.total)} of {data.total}</span><button className="secondary" disabled={offset+30>=data.total} onClick={()=>change('offset',String(offset+30))}>Next</button></div>}
 </div>
}
