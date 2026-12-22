import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs'
fs.mkdirSync("tmp/film",{recursive:true})
const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']})
try{
 const p=await b.newPage({viewport:{width:1340,height:860},deviceScaleFactor:1.2})
 await p.goto(pathToFileURL(process.cwd()+'/output/Elevator.html').href)
 await p.locator('#env').selectOption('foam')
 for(const [mode,t] of [['one',8.9],['section',12.4],['six',19.8]]){
   await p.locator('#'+mode).click()
   await p.locator('#seek').evaluate((el,t)=>{el.value=t;el.dispatchEvent(new Event('input'))},t)
   await p.waitForTimeout(180)
   await p.screenshot({path:'tmp/film/'+mode+'.png'})
 }
}finally{await b.close()}
process.exit(0)
