import {ResponsiveContainer,PieChart,Pie,Cell,Tooltip} from 'recharts'
import {money} from '../services/api'
import type {Estimate} from '../types'
export default function CostChart({result}:{result:Estimate['result']}){
 const rows=[{name:'Materials',value:result.material_cost,color:'#3972e9'},
 {name:'Labour',value:result.labour_cost,color:'#63a39b'},
 {name:'Additional',value:result.additional,color:'#a3b4cb'},
 {name:'Tax',value:result.tax_included?0:result.tax,color:'#d9a351'}].filter(x=>x.value>0)
 if(!rows.length)return null
 return <div className="cost-chart"><div className="chart-plot"><ResponsiveContainer width="100%" height={155}><PieChart>
 <Pie data={rows} dataKey="value" nameKey="name" innerRadius={43} outerRadius={65} paddingAngle={2}>
 {rows.map(r=><Cell key={r.name} fill={r.color}/>)}</Pie><Tooltip formatter={v=>money(Number(v))}/></PieChart></ResponsiveContainer></div>
 <div className="chart-legend">{rows.map(r=><div key={r.name}><i style={{background:r.color}}/><span>{r.name}</span><strong>{money(r.value)}</strong></div>)}</div></div>
}
