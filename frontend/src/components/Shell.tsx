import {useState} from 'react'
import {NavLink,Outlet,useNavigate,useLocation} from 'react-router-dom'
import {LayoutDashboard,FolderKanban,Layers3,FileText,ChevronDown,ChevronRight,Search,PanelLeft,Building2,LogOut,UserRound,Menu, X} from 'lucide-react'
import {useQueryClient} from '@tanstack/react-query'
import {api,errorText} from '../services/api'
import type {User} from '../types'
import {Modal,Field,ErrorBox} from './ui'
import {useUI} from '../stores/ui'
const nav=[{to:'/',label:'Overview',icon:LayoutDashboard},{to:'/projects',label:'Projects',icon:FolderKanban},{to:'/materials',label:'Material library',icon:Layers3},{to:'/reports',label:'Reports',icon:FileText}]
export function Brand(){return <div className="brand"><div className="brand-mark"><svg viewBox="0 0 32 32" fill="none" aria-hidden><path d="M5 26V11l11-6 11 6v15M10 26V14l6-3 6 3v12M16 11v15M5 26h22" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round"/></svg></div><div><strong>RenovaScope</strong><small>RENOVATION SUITE</small></div></div>}
export function Shell({user,setUser,publicWorkspace=false}:{user:User|null;setUser:(u:User|null)=>void;publicWorkspace?:boolean}){
 const loc=useLocation(),navto=useNavigate(),qc=useQueryClient()
 const [account,setAccount]=useState(false),[auth,setAuth]=useState<'login'|'register'|null>(null),[err,setErr]=useState(''),[mobile,setMobile]=useState(false),[search,setSearch]=useState('')
 const notify=useUI(s=>s.notify)
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();setErr('');const f=new FormData(e.currentTarget)
  try{const r=await api.post('/auth/'+auth,{email:f.get('email'),password:f.get('password'),name:f.get('name')||''});setUser(r.data);qc.clear();setAuth(null);setAccount(false);navto('/');notify(auth==='register'?'Account created':'Signed in')}
  catch(e){setErr(errorText(e))}
 }
 async function logout(){try{await api.post('/auth/logout');setUser(null);qc.clear();setAccount(false);navto('/');notify('Signed out')}catch(e){setErr(errorText(e))}}
 const section=loc.pathname.startsWith('/projects/')?'Project workspace':nav.find(n=>n.to===loc.pathname)?.label||'Workspace'
 return <div className="app-shell">
  {mobile&&<div className="side-scrim" onClick={()=>setMobile(false)}/>}
  <aside className={'sidebar '+(mobile?'open':'')}><Brand/><button className="mobile-close icon-btn" onClick={()=>setMobile(false)}><X size={20}/></button>
   <div className="side-label">WORKSPACE</div>
   <nav>{nav.map(({to,label,icon:Icon})=><NavLink key={to} title={label} aria-label={label} to={to} end={to==='/'} onClick={()=>setMobile(false)} className={({isActive})=>'nav-link '+(isActive||(to==='/projects'&&loc.pathname.startsWith('/projects/'))?'active':'')}><Icon size={19} strokeWidth={1.8}/><span>{label}</span></NavLink>)}</nav>
   <div className="side-bottom"><div className="side-divider"/>{publicWorkspace?<div className="account-button"><span className="avatar">RS</span><span className="account-text"><strong>Guest workspace</strong><small>Public access</small></span></div>:<button className="account-button" onClick={()=>{setErr('');setAccount(true)}}><span className="avatar">{user?.role==='guest'?'SG':(user?.name||'U').split(' ').map(x=>x[0]).slice(0,2).join('').toUpperCase()}</span><span className="account-text"><strong>{user?.name||'Account'}</strong><small>{user?.role==='guest'?'Demo workspace':'Personal workspace'}</small></span><ChevronDown size={16}/></button>}</div>
  </aside>
  <div className="main-shell"><header className="topbar"><div className="breadcrumbs"><button className="icon-btn menu-toggle" onClick={()=>setMobile(true)} aria-label="Open navigation"><Menu size={20}/></button><PanelLeft size={17}/><span>Workspace</span><ChevronRight size={15}/><strong>{section}</strong></div>
   <div className="top-actions"><form className="top-search" onSubmit={e=>{e.preventDefault();navto('/projects?q='+encodeURIComponent(search))}}><Search size={17}/><input placeholder="Search projects" value={search} onChange={e=>setSearch(e.target.value)} aria-label="Search projects"/><kbd>↵</kbd></form>{!publicWorkspace&&<button className="top-avatar" onClick={()=>setAccount(true)} aria-label="Account menu"><UserRound size={18}/></button>}</div>
  </header><main><Outlet/></main></div>
  {account&&<Modal title="Workspace account" onClose={()=>setAccount(false)}><div className="account-detail"><span className="avatar large"><Building2 size={22}/></span><div><strong>{user?.name||'Guest'}</strong><p>{user?.email||'Temporary demo workspace'}</p></div></div><ErrorBox message={err}/><div className="modal-actions">{user?.role==='guest'&&<button className="primary" onClick={()=>{setAccount(false);setAuth('register');setErr('')}}>Create account</button>}<button className="secondary" onClick={()=>{setAccount(false);setAuth('login');setErr('')}}>Sign in</button><button className="secondary" onClick={logout}><LogOut size={16}/> Sign out</button></div></Modal>}
  {auth&&<Modal title={auth==='register'?'Create your account':'Sign in'} onClose={()=>setAuth(null)}><form onSubmit={submit} className="form-stack">{auth==='register'&&<Field label="Full name"><input name="name" required maxLength={100}/></Field>}<Field label="Email address"><input name="email" type="email" required/></Field><Field label="Password" hint="At least 8 characters"><input name="password" type="password" minLength={8} required/></Field><ErrorBox message={err}/><button className="primary">{auth==='register'?'Create account':'Sign in'}</button><button type="button" className="text-btn" onClick={()=>{setAuth(auth==='login'?'register':'login');setErr('')}}>{auth==='login'?'Create an account instead':'Already have an account? Sign in'}</button></form></Modal>}
 </div>
}
