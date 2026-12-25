import {useEffect,useRef,type ReactNode} from 'react'
import {X, LoaderCircle, AlertCircle, Check} from 'lucide-react'
export function Modal({title,children,onClose,wide=false}:{title:string;children:ReactNode;onClose:()=>void;wide?:boolean}){
 const ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{const prev=document.activeElement as HTMLElement;ref.current?.focus();const key=(e:KeyboardEvent)=>{if(e.key==='Escape')onClose()};document.addEventListener('keydown',key);return()=>{document.removeEventListener('keydown',key);prev?.focus()}},[onClose])
 return <div className="modal-back" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><div className={'modal '+(wide?'wide':'')} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={ref}><div className="modal-head"><h2>{title}</h2><button className="icon-btn" onClick={onClose} aria-label="Close"><X size={19}/></button></div>{children}</div></div>
}
export function Busy(){return <div className="busy"><LoaderCircle size={19} className="spin"/> Loading workspace…</div>}
export function ErrorBox({message}:{message:string}){
 if(!message)return null
 return <div className="error-box" role="alert"><AlertCircle size={17}/><span>{message}</span></div>
}
export function Badge({status}:{status:string}){return <span className={'badge '+(status==='Completed'?'done':status==='Draft'?'draft':'progress')}><i/>{status}</span>}
export function Saved(){return <span className="saved"><Check size={14}/> Saved</span>}
export function Field({label,children,hint}:{label:string;children:ReactNode;hint?:string}){return <label className="field"><span>{label}</span>{children}{hint&&<small>{hint}</small>}</label>}
export function Empty({title,children}:{title:string;children:ReactNode}){return <div className="empty"><h3>{title}</h3><p>{children}</p></div>}
