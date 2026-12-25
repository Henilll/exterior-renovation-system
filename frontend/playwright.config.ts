import {defineConfig} from '@playwright/test'
import {existsSync} from 'node:fs'
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
export default defineConfig({
 testDir:'./e2e',timeout:90000,workers:1,
 use:{actionTimeout:10000,baseURL:'http://127.0.0.1:5174',viewport:{width:1440,height:900},
   launchOptions:existsSync(chrome)?{executablePath:chrome}:{}},
 webServer:[
  {command:'python3 backend/tests/e2e_server.py',cwd:'..',url:'http://127.0.0.1:8001/api/health',reuseExistingServer:false,
   env:{}},
  {command:'npm run dev -- --host 127.0.0.1 --port 5174 --strictPort --bypass-lock',url:'http://127.0.0.1:5174',reuseExistingServer:false,env:{VITE_API_TARGET:'http://127.0.0.1:8001'}}
 ]
})
