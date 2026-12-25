import {useState} from 'react'
import {useQuery,useQueryClient} from '@tanstack/react-query'
import {Plus,Copy,Pencil,Trash2,Layers3} from 'lucide-react'
import {api,getMaterials,errorText,money} from '../services/api'
import type {Material} from '../types'
import {Field,Modal,ErrorBox,Busy} from '../components/ui'
import {useUI} from '../stores/ui'
const categories=['Exterior paint','Stone cladding','Wall tiles','Texture finish','Glass railing','Metal railing','Decorative panels','Exterior wood finish','Waterproof coating','Window glass','Door finish','Gate finish']
export function MaterialForm({initial,onClose}:{initial?:Material;onClose:()=>void}){
 const qc=useQueryClient(),notify=useUI(s=>s.notify)
 const [err,setErr]=useState(''),[busy,setBusy]=useState(false)
 const editing=!!initial?.owner_id
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const f=new FormData(e.currentTarget)
  const data={name:f.get('name'),category:f.get('category'),description:f.get('description'),color:f.get('color'),unit:f.get('unit'),coverage:Number(f.get('coverage')),rate:Number(f.get('rate')),labour:Number(f.get('labour')),wastage:Number(f.get('wastage')),available:f.get('available')==='on'}
  setBusy(true);setErr('')
  try{const r=editing?await api.patch('/materials/'+initial!.id,data):await api.post('/materials',data)
   const file=f.get('texture') as File;if(file?.size){const fd=new FormData();fd.append('file',file);await api.post('/materials/'+r.data.id+'/texture',fd)}
   qc.invalidateQueries({queryKey:['materials']});notify('Material saved');onClose()
  }catch(e){setErr(errorText(e))}finally{setBusy(false)}
 }
 return <Modal title={editing?'Edit material':initial?'Customize material':'Add material'} onClose={onClose}><form className="form-stack" onSubmit={submit}>
 <Field label="Material name"><input name="name" defaultValue={initial?.name} required maxLength={120}/></Field>
 <div className="form-grid"><Field label="Category"><select name="category" defaultValue={initial?.category}>{categories.map(c=><option key={c}>{c}</option>)}</select></Field><Field label="Purchase unit"><select name="unit" defaultValue={initial?.unit||'L'}>{['L','box','unit','panel','rft','kg'].map(x=><option key={x}>{x}</option>)}</select></Field></div>
 <Field label="Description"><textarea name="description" defaultValue={initial?.description}/></Field>
 <div className="form-grid"><Field label="Color"><input type="color" name="color" defaultValue={initial?.color||'#b9a48a'}/></Field><Field label="Coverage per unit" hint="sq ft, or running ft for railing"><input name="coverage" type="number" min=".01" step="any" required defaultValue={initial?.coverage||100}/></Field></div>
 <div className="form-grid"><Field label="Material rate (₹)"><input name="rate" type="number" min="0" step="any" required defaultValue={initial?.rate||0}/></Field><Field label="Labour rate (₹ / sq ft or rft)"><input name="labour" type="number" min="0" step="any" required defaultValue={initial?.labour||0}/></Field></div>
 <Field label="Wastage (%)"><input name="wastage" type="number" min="0" max="100" step="any" required defaultValue={initial?.wastage??10}/></Field>
 <Field label="Texture image (optional)"><input type="file" name="texture" accept="image/jpeg,image/png,image/webp"/></Field>
 <label className="check-label"><input name="available" type="checkbox" defaultChecked={initial?.available??true}/> Available for assignment</label>
 <ErrorBox message={err}/><button className="primary" disabled={busy}>{busy?'Saving…':'Save material'}</button></form></Modal>
}
export function Materials(){
 const {data,isLoading,error}=useQuery({queryKey:['materials'],queryFn:getMaterials})
 const [form,setForm]=useState<Material|true|null>(null),[category,setCategory]=useState(''),[err,setErr]=useState(''),[search,setSearch]=useState('')
 const qc=useQueryClient(),notify=useUI(s=>s.notify)
 async function remove(m:Material){if(!window.confirm('Delete '+m.name+'?'))return;try{await api.delete('/materials/'+m.id);qc.invalidateQueries({queryKey:['materials']});notify('Material deleted')}catch(e){setErr(errorText(e))}}
 return <div className="page"><div className="page-heading heading-row"><div><div className="eyebrow">RESOURCE LIBRARY</div><h1>Material library</h1><p>Browse finishes and customize your own rates. Catalogue rates are illustrative.</p></div><button className="primary" onClick={()=>setForm(true)}><Plus size={17}/> Add material</button></div>
 <div className="filter-bar"><input aria-label="Search materials" placeholder="Search materials…" value={search} onChange={e=>setSearch(e.target.value)}/><select value={category} onChange={e=>setCategory(e.target.value)}><option value="">All categories</option>{categories.map(c=><option key={c}>{c}</option>)}</select></div>
 <ErrorBox message={err|| (error?errorText(error):'')}/>{isLoading?<Busy/>:<div className="material-grid">{data?.filter(m=>(!category||m.category===category)&&[m.name,m.category,m.description].join(' ').toLowerCase().includes(search.toLowerCase())).map(m=><article className="material-card" key={m.id}><div className="material-swatch" style={{backgroundColor:m.color}}><Layers3 size={25}/></div><div className="material-body"><div className="eyebrow">{m.category}</div><h3>{m.name}</h3><p>{m.description}</p><div className="material-rate">{money(m.rate)} <small>/ {m.unit}</small></div><div className="material-actions"><button className="text-btn" onClick={()=>setForm(m)}>{m.owner_id?<Pencil size={15}/>:<Copy size={15}/>} {m.owner_id?'Edit':'Customize'}</button>{m.owner_id&&<button className="icon-btn danger" onClick={()=>remove(m)} aria-label="Delete material"><Trash2 size={16}/></button>}</div></div></article>)}</div>}
 {form&&<MaterialForm initial={form===true?undefined:form} onClose={()=>setForm(null)}/>}</div>
}
