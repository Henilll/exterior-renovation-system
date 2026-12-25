import {Component,type ReactNode} from 'react'

export class RenderBoundary extends Component<{children:ReactNode;resetKey?:string},{failed:boolean}> {
 state={failed:false}
 static getDerivedStateFromError(){return {failed:true}}
 componentDidUpdate(previous:Readonly<{children:ReactNode;resetKey?:string}>){
  if(this.state.failed&&previous.resetKey!==this.props.resetKey)this.setState({failed:false})
 }
 render(){
  if(this.state.failed)return <div className="panel form-stack" role="alert">
   <h2>This view could not be displayed</h2>
   <p>Your saved project data is still available.</p>
   <button className="primary" onClick={()=>this.setState({failed:false})}>Try again</button>
  </div>
  return this.props.children
 }
}
