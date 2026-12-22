import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']})
const p=await browser.newPage({viewport:{width:1600,height:1000}})
await p.goto(pathToFileURL(process.cwd()+'/output/Elevator.html').href)
await p.locator('#env').selectOption('foam')
await p.locator('#six').click()
await p.addStyleTag({content:`
main{max-width:none;padding:0 27px}
aside,header .opts,footer,.controls{display:none}
header{padding:0;height:79px}h1{font-size:35px}h1 span{font-size:21px;margin-left:28px;color:#b4cadb}
#layout{display:block}.panel{border:0}#stage{height:825px}
#tiles{gap:10px}.title{font-size:20px;top:16px;left:20px}.title b{margin-right:10px}.tile small{right:20px;top:16px;font-size:17px}
.stat{font-size:18px;left:20px;bottom:16px}
#stamp{font-size:20px;font-variant-numeric:tabular-nums;color:#9bbacc}#stamp b{color:#82f7df;margin-left:28px;font-size:23px}
#caption{display:flex;justify-content:space-between;align-items:center;height:82px;color:#a9c2d6;font-size:18px}
#caption strong{font-weight:550;color:#ecf5fe}
#progress{height:4px;background:#112a42;margin-top:10px}#progress div{height:100%;background:#75e9de}
#scale{background:linear-gradient(90deg,#16549c,#13cef6,#8afbef,#ffb63e,#ff5126);height:7px;border-radius:8px;width:175px;display:inline-block;vertical-align:middle;margin:0 12px}
`})
await p.evaluate(()=>{
 document.querySelector('h1 span').innerText='Who detects it first?'
 document.querySelector('header').insertAdjacentHTML('beforeend','<div id="stamp">OpenFOAM  ·  24 ACH  <b id="clock"></b></div>')
 document.querySelector('main').insertAdjacentHTML('beforeend','<div id="progress"><div></div></div><div id="caption"><span><strong>Six separate releases</strong> &nbsp; · &nbsp; 100 mL each &nbsp; · &nbsp; First nose probe to reach 1 ppm</span><span>Tracer &nbsp; 0.1<i id="scale"></i>1,000 ppm &nbsp; · &nbsp; log scale</span></div>')
})
async function frame(t,png=false){
 await p.evaluate(t=>{
   const e=document.querySelector('#seek');e.value=t;e.dispatchEvent(new Event('input'))
   document.querySelector('#clock').textContent=t.toFixed(1).padStart(4,'0')+' s'
   document.querySelector('#progress div').style.width=t/30*100+'%'
 },t)
 return p.screenshot(png?{type:'png'}:{type:'jpeg',quality:94})
}
await p.waitForTimeout(300)
fs.writeFileSync('output/Six-sources.png',await frame(14.4,true))
const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate','15','-i','pipe:0','-vf','tpad=stop_mode=clone:stop_duration=2','-vcodec','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart','output/Elevator.mp4'],{stdio:['pipe','inherit','inherit']})
for(let i=0;i<=225;i++){
 if(!ff.stdin.write(await frame(i*30/225))) await once(ff.stdin,'drain')
 if(i%25===0)console.log(i)
}
ff.stdin.end()
const [code]=await once(ff,'close')
await browser.close()
if(code)throw Error('encoding failed')
process.exit(0)
