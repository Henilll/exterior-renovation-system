import {describe,it,expect,vi} from 'vitest'
import {render,screen,fireEvent} from '@testing-library/react'
import {Badge,ErrorBox,Field,Modal} from './ui'
describe('workspace controls',()=>{
 it('shows the actual project status',()=>{render(<Badge status="In progress"/>);expect(screen.getByText('In progress')).toHaveClass('progress')})
 it('labels inputs and exposes errors',()=>{render(<><Field label="Project name"><input/></Field><ErrorBox message="Invalid image"/></>);expect(screen.getByLabelText('Project name')).toBeInTheDocument();expect(screen.getByText('Invalid image')).toBeInTheDocument()})
 it('closes a dialog from its close control',()=>{const close=vi.fn();render(<Modal title="New project" onClose={close}><p>Details</p></Modal>);fireEvent.click(screen.getByLabelText('Close'));expect(close).toHaveBeenCalledOnce()})
})
