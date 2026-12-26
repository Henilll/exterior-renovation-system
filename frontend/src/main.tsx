import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {BrowserRouter,Routes,Route,Navigate} from 'react-router-dom'
import {QueryClient,QueryClientProvider} from '@tanstack/react-query'
import {Shell} from './components/Shell'
import {Overview,Projects,NewProjectModal,WorkflowModal} from './pages/Overview'
import {Workspace} from './pages/Workspace'
import {Materials} from './pages/Materials'
import {Reports} from './pages/Reports'
import {api,me,errorText} from './services/api'
import {Busy,ErrorBox,Field} from './components/ui'
import {useUI} from './stores/ui'
import type {User} from './types'
import './styles.css'
const client=new QueryClient({defaultOptions:{queries:{retry:1,refetchOnWindowFocus:false}}})
function App(){
 const [user,setUser]=useState<User|null>(null),[loading,setLoading]=useState(true),[err,setErr]=useState(''),[login,setLogin]=useState(false)
 const [publicWorkspace,setPublicWorkspace]=useState(false)
 const toast=useUI(s=>s.toast)
 useEffect(()=>{let live=true;async function init(){
  try {
   const h=await api.get('/health')
   if(live)setPublicWorkspace(!!h.data.public_workspace)
   try {const u=await me();if(live)setUser(u)}
   catch {
    if(h.data.public_workspace||(h.data.demo&&!sessionStorage.getItem('signedOut'))){
     const r=await api.post('/auth/guest');if(live)setUser(r.data)
    }
   }
  }catch(e){if(live)setErr(errorText(e))}
  finally{if(live)setLoading(false)}
 }init();return()=>{live=false}},[])
 async function submit(e:React.FormEvent<HTMLFormElement>){e.preventDefault();const f=new FormData(e.currentTarget);try{const r=await api.post('/auth/'+(login?'login':'register'),Object.fromEntries(f));setUser(r.data);setErr('');sessionStorage.removeItem('signedOut')}catch(e){setErr(errorText(e))}}
 async function guest(){try{const r=await api.post('/auth/guest');setUser(r.data);setErr('');sessionStorage.removeItem('signedOut')}catch(e){setErr(errorText(e))}}
 if(loading)return <Busy/>
 if(publicWorkspace&&!user)return <div className="auth-page"><div className="auth-card"><h1>Open workspace</h1><ErrorBox message={err}/><button className="primary" onClick={guest}>Retry</button></div></div>
 if(!user)return <div className="auth-page"><div className="auth-card"><div className="eyebrow">RENOVASCOPE</div><h1>{login?'Sign in':'Create an account'}</h1><p className="muted">Access your renovation workspace.</p><form className="form-stack" onSubmit={submit}>
 {!login&&<Field label="Full name"><input name="name" required/></Field>}<Field label="Email"><input type="email" name="email" required/></Field><Field label="Password"><input type="password" name="password" minLength={8} required/></Field><ErrorBox message={err}/><button className="primary">{login?'Sign in':'Create account'}</button></form>
 <button className="text-btn" onClick={()=>setLogin(!login)}>{login?'Create an account':'Sign in instead'}</button><button className="secondary full" onClick={guest}>Open demo workspace</button></div></div>
 return <BrowserRouter><Routes><Route element={<Shell user={user} publicWorkspace={publicWorkspace} setUser={u=>{setUser(u);if(!u)sessionStorage.setItem('signedOut','1')}}/>}>
 <Route path="/" element={<Overview/>}/><Route path="/projects" element={<Projects/>}/><Route path="/projects/:id" element={<Workspace/>}/><Route path="/materials" element={<Materials/>}/><Route path="/reports" element={<Reports/>}/><Route path="*" element={<Navigate to="/"/>}/></Route></Routes>
 <NewProjectModal/><WorkflowModal/>{toast&&<div className="toast">{toast}</div>}</BrowserRouter>
}
// Routes are supplied through the shell's outlet.
function Root(){return <QueryClientProvider client={client}><App/></QueryClientProvider>}
createRoot(document.getElementById('root')!).render(<Root/>)
