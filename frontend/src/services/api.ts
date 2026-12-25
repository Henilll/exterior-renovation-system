import axios from 'axios'
import type {Project,ProjectList,User,Material} from '../types'
export const api=axios.create({baseURL:'/api',withCredentials:true,timeout:30000})
export const errorText=(e:unknown)=>axios.isAxiosError(e)?(typeof e.response?.data?.detail==='string'?e.response.data.detail:e.message):e instanceof Error?e.message:'Something went wrong'
export const getProject=async(id:string)=>(await api.get<Project>('/projects/'+id)).data
export const getProjects=async(q='',status='',offset=0)=>(await api.get<ProjectList>('/projects',{params:{q,status,offset,limit_count:30}})).data
export const getMaterials=async()=>(await api.get<Material[]>('/materials')).data
export const me=async()=>(await api.get<User>('/auth/me')).data
export const media=(id:string,name:string)=>'/api/projects/'+id+'/media/'+encodeURIComponent(name)
export const money=(n:number)=>'₹'+n.toLocaleString('en-IN',{maximumFractionDigits:2})
export async function download(url:string,name:string){
 const r=await api.get(url,{responseType:'blob'});const u=URL.createObjectURL(r.data)
 const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)
}
