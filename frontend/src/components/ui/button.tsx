import * as React from 'react'
import {cva,type VariantProps} from 'class-variance-authority'
import {clsx,type ClassValue} from 'clsx'
import {twMerge} from 'tailwind-merge'
export const cn=(...inputs:ClassValue[])=>twMerge(clsx(inputs))
const buttonVariants=cva('',{variants:{variant:{default:'primary',secondary:'secondary',ghost:'text-btn'},size:{default:'',full:'full'}},defaultVariants:{variant:'default',size:'default'}})
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>,VariantProps<typeof buttonVariants>{}
export const Button=React.forwardRef<HTMLButtonElement,ButtonProps>(({className,variant,size,...props},ref)=>
 <button ref={ref} className={cn(buttonVariants({variant,size}),className)} {...props}/>)
Button.displayName='Button'
