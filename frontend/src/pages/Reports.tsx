import {useQuery} from '@tanstack/react-query'
import {Link} from 'react-router-dom'
import {FileText,ArrowRight} from 'lucide-react'
import {getProjects,errorText} from '../services/api'
import {Busy,ErrorBox,Empty} from '../components/ui'
export function Reports(){
 const {data,isLoading,error}=useQuery({queryKey:['projects','reports'],queryFn:()=>getProjects()})
 const items=data?.items.filter(p=>p.estimate_count>0)||[]
 return <div className="page"><div className="page-heading"><div className="eyebrow">WORKSPACE</div><h1>Reports</h1><p>Open a project to download its current renovation estimate.</p></div>
 {isLoading?<Busy/>:error?<ErrorBox message={errorText(error)}/>:items.length?<div className="recent-list">{items.map(p=><Link className="report-row" key={p.id} to={'/projects/'+p.id+'?tab=report'}><span className="stat-icon blue"><FileText size={20}/></span><div><strong>{p.name}</strong><p>{p.estimate_count} saved estimate{p.estimate_count===1?'':'s'}</p></div><ArrowRight size={18}/></Link>)}</div>:<Empty title="No reports yet">Calculate an estimate in a project to create a report.</Empty>}</div>
}
