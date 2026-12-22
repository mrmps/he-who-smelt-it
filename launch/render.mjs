import fs from 'node:fs'
import {build} from 'esbuild'
import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import assert from 'node:assert/strict'

const dir='tmp/film'
fs.mkdirSync(dir,{recursive:true})
const raw=fs.readFileSync('output/Elevator.html','utf8')
const bank=JSON.parse(raw.split('id="data" type="application/json">')[1].split('</script>')[0])
const rides=fs.readFileSync('output/rides.csv','utf8').trim().split('\n').slice(1).map(z=>{
 const vals=z.split(','),a=vals.slice(2,8).map(x=>x===''?Infinity:+x)
 const first=Math.min(...a)
 return a[vals[1].charCodeAt(0)-65]>first?1:a.filter(v=>v===first).length>1?2:0
})
assert.equal(rides.length,192)
assert.equal(rides.filter(x=>x===1).length,79)
for(const s of 'AB'){
 const a=bank.foam.runs[s].csv.trim().split('\n').slice(1).map(r=>r.split(',').map(Number))
 const order=[...'ABCDEF'].map((c,i)=>[c,a.find(r=>r[i+1]>=1)?.[0]]).filter(p=>p[1]!=null).sort((a,b)=>a[1]-b[1])
 assert.equal(order.map(p=>p[0]).join(''),'BAC')
 console.log(s,order)
}
const model=fs.readFileSync('lab/app.js','utf8')
const program=model.slice(0,model.indexOf('function ctx(el)'))
 .replace('active=nn(s)===i','active=showSource&&nn(s)===i')
 .replace('const target=new T.Vector3(0,1.24','const target=new T.Vector3(0,targetY')
 .replace('const W=rect.width,H=rect.height,base=stage.getBoundingClientRect()','const W=rect.width,H=rect.height,base=rect')
 .replace('material.color.set(arrival[i]<=time?0x66ffe3:0xc0daf1)','material.color.set(arrival[i]<=time?0x63ffee:0xffffff)')
 .replace('(.55*v+5.8*v*v)','(.4*v+4.35*v*v)')
 .replace('const pos=new T.Vector3(x-1,h+.15,.825-y).project(camera),label=', 'const pos=new T.Vector3(x-1,h+.15,.825-y).project(camera); coords[i]=[(pos.x+1)/2,(1-pos.y)/2];const label=')
 +'\n'+fs.readFileSync('launch/film.js','utf8')
const out=await build({stdin:{contents:program,resolveDir:process.cwd()},bundle:true,write:false})
const html='<body style="margin:0;background:black"><div hidden><div id="stage"><canvas id="scene"></canvas></div><div id="labels">'+('<b></b>'.repeat(6))+'</div><input id="limit" value="1"></div><canvas id="film"></canvas><script id="data" type="application/json">'+JSON.stringify({foam:bank.foam,normal:bank.normal})+'</script><script>const rides='+JSON.stringify(rides)+';</script><script>'+out.outputFiles[0].text.replaceAll('</script','<\\/script')+'</script>'
const [format='portrait',action='preview']=process.argv.slice(2)
const port=format==='portrait',w=port?1080:1920,h=port?1920:1080
const name=dir+'/'+format
fs.writeFileSync(name+'.html',html)
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--allow-file-access-from-files','--disable-background-timer-throttling']})
try{
 const page=await browser.newPage({viewport:{width:w,height:h}})
 page.on('pageerror',e=>{console.error(e);process.exitCode=1})
 page.on('console',m=>{if(m.type()==='error')console.error(m.text())})
 await page.goto(pathToFileURL(process.cwd()+'/'+name+'.html').href)
 const snap=async t=>{
   const s=await page.evaluate(t=>window.shot(t),t)
   return Buffer.from(s.split(',')[1],'base64')
 }
 if(action==='preview'){
   for(const t of [0,.54,1.6,3.4,4.7,7.3,9.9,14.5,17.4,20.7,22.7,24.7,27.8,30.7,31.97])fs.writeFileSync(name+'-'+t+'.jpg',await snap(t))
 }else{
   const ff=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-framerate','30','-i','pipe:0','-c:v','libx264','-preset','fast','-crf','15','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-threads','5',name+'.mp4'],{stdio:['pipe','inherit','inherit']})
   const done=once(ff,'exit')
   for(let i=0;i<960;i++){
     const b=await snap(i/30)
     if(!ff.stdin.write(b))await once(ff.stdin,'drain')
     if(i%120===0)console.log(i,Date.now())
   }
   ff.stdin.end()
   assert.equal((await done)[0],0)
 }
}finally{await browser.close()}
process.exit(process.exitCode||0)
