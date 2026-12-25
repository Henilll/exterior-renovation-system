import {useEffect,useRef,useState} from 'react'
import type {Material,Region,Point} from '../types'

type Finish={material:Material;color:string;opacity:number}
type Props={
 src:string;regions:Region[];materials:Material[];selectedId:string
 draft:Finish|null;onSelect:(id:string)=>void;onRendered?:(canvas:HTMLCanvasElement)=>void
}
export function previewSignature(regions:Region[]){
 return JSON.stringify(regions.filter(r=>r.confirmed&&r.assignment).map(r=>[r.id,r.points,r.assignment]))
}
function contains(points:Point[],x:number,y:number){
 let inside=false
 for(let i=0,j=points.length-1;i<points.length;j=i++){
  const [xi,yi]=points[i],[xj,yj]=points[j]
  if((yi>y)!==(yj>y)&&x<(xj-xi)*(y-yi)/(yj-yi)+xi)inside=!inside
 }
 return inside
}
function trace(ctx:CanvasRenderingContext2D,points:Point[],w:number,h:number){
 ctx.beginPath()
 points.forEach(([x,y],i)=>i?ctx.lineTo(x*w,y*h):ctx.moveTo(x*w,y*h))
 ctx.closePath()
}
function variation(category:string,name:string,x:number,y:number){
 const c=(category+' '+name).toLowerCase()
 const noise=((Math.sin(x*12.9898+y*78.233)*43758.5453)%1)*.025
 if(c.includes('stone')||c.includes('granite')||c.includes('marble')||c.includes('slate')){
  const row=Math.floor(y/24),joint=y%24<2||(x+(row%2)*30)%60<2
  return noise+(joint?-.24:.07*Math.sin(Math.floor((x+(row%2)*30)/60)*7+row*11))
 }
 if(c.includes('tile')||c.includes('ceramic')||c.includes('brick')){
  return noise+(y%32<2||(x+(Math.floor(y/32)%2)*16)%32<2?-.22:0)
 }
 if(c.includes('glass')||c.includes('glazing'))return .12*Math.sin((x+y*.65)/48)+noise*.2
 if(c.includes('wood')||c.includes('oak')||c.includes('teak')||c.includes('timber')||c.includes('panel')){
  return noise+.07*Math.sin(x*.6+Math.sin(y*.045)*2)-(c.includes('panel')&&x%22<2?.2:0)
 }
 if(c.includes('texture')||c.includes('render'))return noise*3
 return noise*.45
}

// Render locally using the source photograph's luminance and a clipped finish layer.
function renderFinishes(image:HTMLImageElement,regions:Region[],materials:Material[],selectedId:string,draft:Finish|null,textures:Record<string,HTMLImageElement>){
 const w=Math.min(1200,image.naturalWidth),h=Math.round(w*image.naturalHeight/image.naturalWidth)
 const out=document.createElement('canvas');out.width=w;out.height=h
 const ctx=out.getContext('2d',{willReadFrequently:true})
 if(!ctx)return out
 ctx.drawImage(image,0,0,w,h)
 const pixels=ctx.getImageData(0,0,w,h),data=pixels.data
 const mask=document.createElement('canvas');mask.width=w;mask.height=h
 const mctx=mask.getContext('2d',{willReadFrequently:true})
 if(!mctx)return out
 const texturePixels:Record<string,Uint8ClampedArray>={}
 for(const [id,img] of Object.entries(textures)){
  const tile=document.createElement('canvas');tile.width=128;tile.height=128
  const tctx=tile.getContext('2d',{willReadFrequently:true})
  if(tctx){tctx.drawImage(img,0,0,128,128);texturePixels[id]=tctx.getImageData(0,0,128,128).data}
 }
 for(const region of regions){
  const assignment=region.assignment
  const mat=materials.find(m=>m.id===assignment?.material_id)
  const finish=region.id===selectedId&&draft?draft:mat&&assignment?{material:mat,color:assignment.color||mat.color,opacity:assignment.opacity}:null
  if(!finish||!region.points.length||!/^#[0-9a-f]{6}$/i.test(finish.color))continue
  const rgb=[1,3,5].map(i=>parseInt(finish.color.slice(i,i+2),16))
  mctx.clearRect(0,0,w,h);trace(mctx,region.points,w,h);mctx.fillStyle='#fff';mctx.fill()
  const alpha=mctx.getImageData(0,0,w,h).data
  const xs=region.points.map(p=>p[0]*w),ys=region.points.map(p=>p[1]*h)
  const left=Math.max(0,Math.floor(Math.min(...xs))),right=Math.min(w,Math.ceil(Math.max(...xs)))
  const top=Math.max(0,Math.floor(Math.min(...ys))),bottom=Math.min(h,Math.ceil(Math.max(...ys)))
  for(let y=top;y<bottom;y++)for(let x=left;x<right;x++){
   const i=(y*w+x)*4,a=alpha[i+3]/255*Math.max(0,Math.min(1,finish.opacity))
   if(!a)continue
   const lum=(data[i]*.2126+data[i+1]*.7152+data[i+2]*.0722)/255
   const shade=(.45+.8*lum)*(1+variation(finish.material.category,finish.material.name,x,y))
   const texture=texturePixels[finish.material.id],ti=((y%128)*128+x%128)*4
   for(let c=0;c<3;c++){
    const tint=Math.min(255,rgb[c]*shade)
    const value=texture?tint*.55+texture[ti+c]*.45:tint
    data[i+c]=data[i+c]*(1-a)+value*a
   }
  }
 }
 ctx.putImageData(pixels,0,0)
 return out
}

export function MaterialPreview({src,regions,materials,selectedId,draft,onSelect,onRendered}:Props){
 const canvas=useRef<HTMLCanvasElement>(null),rendered=useRef<HTMLCanvasElement|null>(null)
 const renderedCallback=useRef(onRendered);renderedCallback.current=onRendered
 const [image,setImage]=useState<HTMLImageElement|null>(null),[version,setVersion]=useState(0)
 const [split,setSplit]=useState(25),[outline,setOutline]=useState(true),[failed,setFailed]=useState(false)
 const [textures,setTextures]=useState<Record<string,HTMLImageElement>>({})
 const textureIds=[...new Set([...regions.map(r=>r.assignment?.material_id),draft?.material.id].filter(
  (id):id is string=>!!id&&!!materials.find(m=>m.id===id&&m.has_texture)))].sort().join('|')
 useEffect(()=>{
  let live=true
  if(!textureIds){setTextures({});return}
  const ids=textureIds.split('|')
  Promise.all(ids.map(id=>new Promise<[string,HTMLImageElement]|null>(resolve=>{
   const img=new Image();img.onload=()=>resolve([id,img]);img.onerror=()=>resolve(null)
   img.src='/api/materials/'+encodeURIComponent(id)+'/texture'
  }))).then(loaded=>{if(live)setTextures(Object.fromEntries(loaded.filter((x):x is [string,HTMLImageElement]=>x!==null)))})
  return()=>{live=false}
 },[textureIds])
 useEffect(()=>{
  setImage(null);setFailed(false)
  const img=new Image()
  img.onload=()=>setImage(img);img.onerror=()=>setFailed(true);img.src=src
  return()=>{img.onload=null;img.onerror=null}
 },[src])
 useEffect(()=>{
  if(!image)return
  try{
   rendered.current=renderFinishes(image,regions,materials,selectedId,draft,textures);setVersion(v=>v+1)
   const active=regions.find(r=>r.id===selectedId)?.assignment
   const matches=!draft||!!active&&active.material_id===draft.material.id&&
    (active.color||draft.material.color).toLowerCase()===draft.color.toLowerCase()&&active.opacity===draft.opacity
   if(matches&&regions.some(r=>r.confirmed&&r.assignment)&&
    (!draft?.material.has_texture||!!textures[draft.material.id])&&
    regions.every(r=>{const m=materials.find(m=>m.id===r.assignment?.material_id);return !m?.has_texture||!!textures[m.id]}))
    renderedCallback.current?.(rendered.current)
  }
  catch{setFailed(true)}
 },[image,regions,materials,selectedId,draft,textures])
 useEffect(()=>{
  const el=canvas.current,output=rendered.current
  if(!el||!image||!output)return
  const ctx=el.getContext('2d');if(!ctx)return
  el.width=output.width;el.height=output.height
  const w=el.width,h=el.height
  ctx.drawImage(output,0,0)
  ctx.save();ctx.beginPath();ctx.rect(0,0,w*split/100,h);ctx.clip();ctx.drawImage(image,0,0,w,h);ctx.restore()
  const x=w*split/100
  ctx.strokeStyle='#fff';ctx.lineWidth=Math.max(2,w/350);ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke()
  const active=regions.find(r=>r.id===selectedId)
  if(outline&&active){trace(ctx,active.points,w,h);ctx.strokeStyle='#4d9bff';ctx.lineWidth=Math.max(2,w/350);ctx.setLineDash([8,5]);ctx.stroke();ctx.setLineDash([])}
 },[image,version,split,outline,regions,selectedId])
 return <section className="material-preview panel">
  <div className="panel-heading"><div><div className="eyebrow">LIVE PREVIEW</div><h3>See finishes on your house</h3></div></div>
  <p className="muted">Click a surface on the photo to select it. Changes appear immediately.</p>
  {failed?<p role="alert">The photo preview could not be loaded.</p>:!image?<p>Loading photo…</p>:<div className="material-canvas-wrap">
   <canvas ref={canvas} aria-label="Interactive material preview" onClick={e=>{
    const rect=e.currentTarget.getBoundingClientRect(),x=(e.clientX-rect.left)/rect.width,y=(e.clientY-rect.top)/rect.height
    const hit=[...regions].reverse().find(r=>contains(r.points,x,y));if(hit)onSelect(hit.id)
   }}/>
   <span className="preview-label preview-before">Original</span><span className="preview-label preview-after">Finish preview</span>
  </div>}
  <label className="field"><span>Original / finish comparison</span><input type="range" min="0" max="100" value={split} onChange={e=>setSplit(+e.target.value)}/></label>
  <label className="check-label"><input type="checkbox" checked={outline} onChange={e=>setOutline(e.target.checked)}/> Show selected outline</label>
  <div className="preview-region-buttons" aria-label="Select a surface">{regions.map(r=><button key={r.id} className={r.id===selectedId?'selected':''} aria-pressed={r.id===selectedId} onClick={()=>onSelect(r.id)}>{r.label}</button>)}</div>
 </section>
}
