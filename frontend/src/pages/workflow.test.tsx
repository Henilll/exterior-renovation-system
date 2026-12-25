import {afterEach,describe,expect,it,vi} from 'vitest'
import {render,screen,fireEvent,waitFor,cleanup} from '@testing-library/react'
import {QueryClient,QueryClientProvider} from '@tanstack/react-query'
import {MemoryRouter} from 'react-router-dom'
import {NewProjectModal} from './Overview'
import {Upload} from './Workspace'
import {api} from '../services/api'
import {useUI} from '../stores/ui'
import type {Project} from '../types'
vi.mock('../components/RegionEditor',()=>({RegionEditor:()=>null,waitJob:vi.fn()}))
afterEach(()=>{cleanup();vi.restoreAllMocks();useUI.getState().setNewProject(false)})
function wrapper(children:React.ReactNode){
 const q=new QueryClient({defaultOptions:{queries:{retry:false}}})
 return <QueryClientProvider client={q}><MemoryRouter>{children}</MemoryRouter></QueryClientProvider>
}
describe('project workflow controls',()=>{
 it('validates the project name before sending a request',async()=>{
  const post=vi.spyOn(api,'post')
  useUI.getState().setNewProject(true)
  render(wrapper(<NewProjectModal/>))
  fireEvent.click(screen.getByRole('button',{name:'Create project'}))
  expect(await screen.findByText('Project name is required')).toBeInTheDocument()
  expect(post).not.toHaveBeenCalled()
 })
 it('rejects unsupported files before uploading',async()=>{
  vi.spyOn(api,'get').mockResolvedValue({data:{max_upload_bytes:1024}} as never)
  const post=vi.spyOn(api,'post')
  const p={id:'project',images:[],image_count:0} as unknown as Project
  const {container}=render(wrapper(<Upload p={p} update={()=>{}} next={()=>{}}/>))
  await waitFor(()=>expect(api.get).toHaveBeenCalled())
  fireEvent.change(container.querySelector('input[type=file]')!,{target:{files:[new File(['bad'],'notes.txt',{type:'text/plain'})]}})
  expect(screen.getByText('Choose a JPG, PNG or WebP image.')).toBeInTheDocument()
  expect(post).not.toHaveBeenCalled()
 })
})
