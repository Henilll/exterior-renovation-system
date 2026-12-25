import {afterEach,expect,it,vi} from 'vitest'
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react'
import {RegionEditor} from './RegionEditor'
import {api} from '../services/api'
import type {Project} from '../types'
vi.mock('react-konva',()=>({Stage:()=>null,Layer:()=>null,Image:()=>null,Line:()=>null,Circle:()=>null,Text:()=>null}))
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
it('adds only the detected parts selected for renovation',async()=>{
 vi.stubGlobal('ResizeObserver',class {observe(){} disconnect(){}})
 const points=[[.1,.1],[.4,.1],[.4,.4],[.1,.4]]
 const project={id:'p',images:[{id:'im',processed:'photo.png'}],regions:[]} as unknown as Project
 vi.spyOn(api,'get').mockResolvedValue({data:{id:'job',status:'completed',result:{proposals:[
  {label:'Door',points,confidence:null},{label:'Window',points,confidence:null}
 ],reviewed:[]}}})
 const post=vi.spyOn(api,'post').mockResolvedValue({data:project})
 render(<RegionEditor project={project} onChange={()=>{}}/>)
 const door=await screen.findByRole('button',{name:'Door'})
 fireEvent.click(door)
 expect(door).toHaveAttribute('aria-pressed','true')
 fireEvent.click(screen.getByRole('button',{name:'Add selected'}))
 await waitFor(()=>expect(post).toHaveBeenCalledWith('/projects/p/detection/job/confirm',{indices:[0],overrides:{0:{label:'Door',points}}}))
})
