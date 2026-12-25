import {afterEach,describe,expect,it,vi} from 'vitest'
import {cleanup,render,screen,waitFor} from '@testing-library/react'
import {QueryClient,QueryClientProvider} from '@tanstack/react-query'
import {Estimation} from './Workspace'
import {api} from '../services/api'
import type {Project} from '../types'
vi.mock('../components/RegionEditor',()=>({RegionEditor:()=>null,waitJob:vi.fn()}))
vi.mock('../components/CostChart',()=>({default:()=> <div>Cost chart</div>}))
afterEach(()=>{cleanup();vi.restoreAllMocks()})
describe('estimate regression',()=>{
 it('renders a saved automatic estimate with empty settings',async()=>{
  const result={items:[{region_id:'wall',region:'Wall',material:'Paint',unit:'L',applicable:100,applicable_unit:'sqft',coverage:100,coats:1,wastage:10,base:1,quantity:1.1,rate:100,labour_rate:20,material_cost:110,labour_cost:2000,total:2110}],material_cost:110,labour_cost:2000,additional:0,subtotal:2110,tax_rate:0,tax_included:false,tax:0,total:2110}
  const p={id:'p',regions:[{id:'wall',label:'Wall',confirmed:true,assignment:{material_id:'m'},measurement:{}}],estimate:{settings:{},result}} as unknown as Project
  vi.spyOn(api,'post').mockResolvedValue({data:{id:'e',settings:{},result}})
  const q=new QueryClient()
  render(<QueryClientProvider client={q}><Estimation p={p} next={()=>{}}/></QueryClientProvider>)
  expect(screen.getByText('Cost estimation')).toBeInTheDocument()
  expect(screen.getByText('Grand total')).toBeInTheDocument()
  await waitFor(()=>expect(api.post).toHaveBeenCalled())
 })
})
