import {create} from 'zustand'
type UI={newProject:boolean;setNewProject:(v:boolean)=>void;workflow:boolean;setWorkflow:(v:boolean)=>void;toast:string;notify:(s:string)=>void}
let timer:ReturnType<typeof setTimeout>
export const useUI=create<UI>((set)=>({newProject:false,setNewProject:v=>set({newProject:v}),workflow:false,setWorkflow:v=>set({workflow:v}),toast:'',notify:s=>{set({toast:s});clearTimeout(timer);timer=setTimeout(()=>set({toast:''}),3500)}}))
