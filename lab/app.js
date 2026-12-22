import * as T from 'three'
import {unzlibSync} from 'fflate'
const $=id=>document.getElementById(id), bank=JSON.parse($('data').textContent)
$('data').remove()
const letters=[...'ABCDEF'],colors=['#78c8ff','#b298ff','#6de3ad','#ffcf76','#ff9485','#e793d8']
const options=Object.keys(bank),stage=$('stage'),canvas=$('scene'),compact=matchMedia('(max-width:690px)')
let env=options[0],src=bank[env].runs.E?'E':Object.keys(bank[env].runs)[0],mode='one',time=10.4,playing=false,cache={},drag,zoom=1,yaw=.445,pitch=.535
const current=()=>cache[src], params=()=>current().config
const nn=s=>letters.indexOf(s),unpack=s=>unzlibSync(Uint8Array.from(atob(s),v=>v.charCodeAt(0)))
const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true})
renderer.autoClear=false
const scene=new T.Scene(),camera=new T.OrthographicCamera(-2,2,2,-2,.01,25)
scene.add(new T.HemisphereLight(0xcbeaff,0x4d657e,1.55))
for(const [x,y,z,col,intensity] of [[-3,6,-3,0xe5f3ff,2.1],[4,3,4,0x70dcff,2.6],[-1,2,5,0xffffff,.6]]){
 const sun=new T.DirectionalLight(col,intensity);sun.position.set(x,y,z);scene.add(sun)
}
const cube=new T.BoxGeometry(),ball=new T.SphereGeometry(1,28,18)
function mesh(group,geo,mat,x,y,z,w,h,d){
 const m=new T.Mesh(geo,mat);m.scale.set(w,h,d);m.position.set(x,y,z);group.add(m);return m
}
const basic=(color,opacity=1)=>new T.MeshBasicMaterial({color,transparent:opacity<1,opacity,depthWrite:opacity===1})
const matte=color=>new T.MeshStandardMaterial({color,roughness:.61,metalness:.12})
const deck=matte(0x294059),rail=matte(0x6794b0),edge=basic(0x5b90aa,.52),lamp=basic(0xa2eeff),grid=basic(0x39546b),dark=matte(0x152537)
function box(mat,...v){return mesh(scene,cube,mat,...v)}
box(deck,0,-.045,0,2.04,.08,1.69)
for(let i=-4;i<=4;i++)box(grid,i*.25,.001,0,.003,.002,1.65)
for(let i=-3;i<=3;i++)box(grid,0,.001,i*.25,2,.002,.003)
for(const a of [-1,1]){
 for(const b of [-1,1])box(edge,a,1.25,.825*b,.012,2.5,.012)
 for(const y of [0,2.5]){
  box(rail,a,y,0,.016,.018,1.66)
  box(rail,0,y,.825*a,2,.018,.016)
 }
 for(let j=0;j<5;j++)box(rail,a*.999,.025+j*.04,0,.015,.013,1.62)
 box(lamp,a*.78,2.486,0,.026,.01,1.35)
}
box(rail,0,2.515,0,.744,.026,.58)
for(let i=-6;i<=6;i++)box(dark,i*.053,2.53,0,.03,.015,.54)
box(lamp,0,.007,.829,1,.01,.023)
const doors=[-1,1].map(a=>box(basic(0x749dc1,.085),a*.25,1.05,.825,.49,2.1,.006))
const bodyMat=matte(0x7594b0),skin=matte(0xb0c7d6),legs=matte(0x435f7c),orange=matte(0xf99044),red=matte(0x9e5132)
const models=letters.map((s,i)=>{
 const g=new T.Group();scene.add(g);const top=[],pants=[]
 for(let j=0;j<6;j++)mesh(g,ball,basic(0x030a14,.12),0,.004,0,.17+j*.022,.002,.10+j*.022)
 const sphere=(m,...a)=>mesh(g,ball,m,...a)
 function link(m,a,b,r1,r2,depth=1){
   const p=new T.Vector3(...a),q=new T.Vector3(...b),v=q.clone().sub(p)
   const t=mesh(g,new T.CylinderGeometry(r2,r1,v.length(),24),m,...p.add(q).multiplyScalar(.5).toArray(),1,1,depth)
   t.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize())
   return t
 }
 for(const sign of [-1,1]){
   let x=sign*.096
   sphere(dark,x,.055,.035,.076,.06,.144)
   pants.push(link(legs,[x,.09,0],[x,.45,-.01],.055,.074,1.16),link(legs,[x,.44,-.01],[x,.865,0],.077,.089,1.12),sphere(legs,x,.45,-.01,.075,.08,.086))
   let a=sign*.201
   top.push(sphere(bodyMat,a,1.358,0,.07,.082,.08),link(bodyMat,[a,1.38,0],[a*1.09,1.08,-.02],.069,.052,1.08),sphere(bodyMat,a*1.09,1.08,-.02,.052,.06,.059),link(bodyMat,[a*1.09,1.08,-.02],[a*1.1,.82,.018],.053,.038,1.13))
   sphere(skin,a*1.1,.768,.021,.04,.077,.051)
 }
 pants.push(sphere(legs,0,.838,0,.18,.135,.127))
 top.push(link(bodyMat,[0,.862,0],[0,1.1,0],.18,.162,.75),link(bodyMat,[0,1.1,0],[0,1.355,0],.162,.207,.668),sphere(bodyMat,0,1.36,0,.214,.104,.136))
 sphere(skin,0,1.482,0,.071,.12,.073)
 sphere(skin,0,1.618,.018,.103,.133,.114)
 sphere(skin,0,1.585,.075,.079,.087,.068)
 sphere(skin,0,1.619,.133,.019,.025,.023)
 const probe=sphere(basic(0x6cfff0),0,1.619,.16,.014,.014,.014)
 return {g,top,pants,probe}
})
const volume=new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{before:{value:null},after:{value:null},frac:{value:0},ray:{value:new T.Vector3()}},
vertexShader:`varying vec3 world;
void main(){world=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);}`,
fragmentShader:`precision highp sampler3D;
uniform sampler3D before,after;uniform float frac;uniform vec3 ray;varying vec3 world;
vec3 ramp(float v){
 vec3 a=mix(vec3(.045,.21,.73),vec3(.01,.78,1.),smoothstep(0.,.25,v));
 a=mix(a,vec3(.37,1.,.87),smoothstep(.25,.5,v));
 a=mix(a,vec3(1.,.7,.15),smoothstep(.5,.75,v));
 return mix(a,vec3(1.,.22,.05),smoothstep(.75,1.,v));
}
void main(){
 vec3 p=vec3(world.x+1.,.825-world.z,world.y)/vec3(2.,1.65,2.5);
 vec3 d=vec3(ray.x,-ray.z,ray.y)/vec3(2.,1.65,2.5);
 float ds=.026;
 vec4 acc=vec4(0.);
 p+=.5*ds*d;
 for(int i=0;i<144;i++){
  if(any(greaterThan(p,vec3(1.)))||any(lessThan(p,vec3(0.)))||acc.a>.985)break;
  float v=mix(texture(before,p).r,texture(after,p).r,frac)*255./168.;
  if(v>.001){
   float alpha=1.-exp(-ds*(.55*v+5.8*v*v));
   acc+=vec4(ramp(v),1.)*alpha*(1.-acc.a);
  }
  p+=ds*d;
 }
 gl_FragColor=vec4(acc.rgb/max(.001,acc.a),acc.a);
}`})
const cloud=box(volume,0,1.25,0,2,2.5,1.65);cloud.renderOrder=5
function load(s){
 if(cache[s])return cache[s]
 let rec=bank[env].runs[s],arr=unpack(rec.volume),n=rec.size.reduce((a,b)=>a*b)
 for(let i=n;i<arr.length;i++)arr[i]+=arr[i-n]
 let frames=rec.csv.trim().split('\n').slice(1).map(row=>row.split(',').map(Number))
 const textures=[0,1].map(()=>{
   const a=new T.Data3DTexture(null,...rec.size);a.format=T.RedFormat;a.type=T.UnsignedByteType;a.minFilter=a.magFilter=T.LinearFilter;a.unpackAlignment=1;return a
 })
 return cache[s]={...rec,n,arr,mask:unpack(rec.mask),frames,textures,side:unpack(rec.side),top:unpack(rec.top)}
}
function hits(r){return letters.map((s,i)=>r.frames.find(row=>row[i+1]>=+$('limit').value)?.[0]??Infinity)}
function show3d(s,rect,multi){
 const r=load(s),c=r.config
 const W=rect.width,H=rect.height,base=stage.getBoundingClientRect()
 renderer.setViewport(rect.left-base.left,base.bottom-rect.bottom,W,H)
 const phi=multi?.445:yaw,el=multi?.535:pitch
 const target=new T.Vector3(0,1.24,0),dir=new T.Vector3(Math.sin(phi)*Math.cos(el),Math.sin(el),Math.cos(phi)*Math.cos(el))
 const span=Math.max(2.5*Math.cos(el)+2.6*Math.sin(el)+.29,(compact.matches?3.4:2.98)*H/W)*(multi?1.15:1/zoom)
 camera.top=span/2;camera.bottom=-span/2;camera.right=span*W/H/2;camera.left=-camera.right
 camera.position.copy(target).addScaledVector(dir,6);camera.lookAt(target);camera.updateProjectionMatrix();camera.updateMatrixWorld()
 const dh=c.door<0?0:Math.max(0,Math.min(1,time-c.door,c.door+6-time))
 doors.forEach((m,i)=>m.position.x=(i?1:-1)*(.25+.5*dh))
 const arrival=hits(r)
 models.forEach(({g,top,pants,probe},i)=>{
   const [x,y,h,a]=c.people[i],active=nn(s)===i
   g.position.set(x-1,0,.825-y);g.rotation.y=a*Math.PI/180;g.scale.y=h/1.75
   top.forEach(m=>m.material=active?orange:bodyMat);pants.forEach(m=>m.material=active?red:legs)
   probe.material.color.set(arrival[i]<=time?0x66ffe3:0xc0daf1)
   if(!multi){
     const pos=new T.Vector3(x-1,h+.15,.825-y).project(camera),label=$('labels').children[i]
     label.style.left=(pos.x+1)*W/2+'px';label.style.top=(1-pos.y)*H/2+'px'
     label.className='id'+(active?' src':'')+(arrival[i]<=time?' hit':'')
   }
 })
 const u=volume.uniforms,f=r.engine==='MAC'?time*2.5:Math.min((r.arr.length/r.n)-1,time<.36?time/.36:(time+.04)*2.5)
 r.textures.forEach((a,i)=>{
    let k=Math.min(Math.floor(f)+i,r.arr.length/r.n-1)
    if(a.frame!==k){a.image.data=r.arr.subarray(k*r.n,(k+1)*r.n);a.frame=k;a.needsUpdate=true}
 })
 u.before.value=r.textures[0];u.after.value=r.textures[1];u.frac.value=f%1;u.ray.value.copy(dir).negate()
 renderer.render(scene,camera)
 if(multi){
   const tile=$('tile'+s),first=Math.min(...arrival)
   tile.querySelector('small').textContent=arrival.filter(t=>t<=time).length+' / 6 hit'
   tile.querySelector('.stat').textContent=first>time?'No crossing yet':'First · '+letters.filter((_,i)=>arrival[i]===first).join(' + ')+'   '+first.toFixed(1)+' s'
 }
}
function ctx(el){
 const d=Math.min(devicePixelRatio,2),w=el.clientWidth,h=el.clientHeight
 if(el.width!==Math.round(w*d)||el.height!==Math.round(h*d)){el.width=Math.round(w*d);el.height=Math.round(h*d)}
 const g=el.getContext('2d');g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h)
 return [g,w,h]
}
function section(){
 const [g,w,h]=ctx($('slice')),r=current(),[nx,ny,nz]=r.size,c=params(),p=c.people[nn(src)],d=c.h
 const side=$('plane').selectedIndex===0,field=$('quantity').selectedIndex
 const W=side?ny:nx,H=side?nz:ny,area=W*H,offset=r.engine!=='MAC'&&field===0?.04:0,i=Math.min(Math.floor((time+offset)*2.5+.5),r.arr.length/r.n-1)
 const u=side?r.side:r.top,px=Math.min((h-(compact.matches?200:152))/H,(w-80)/W),ox=(w-W*px)/2,oy=(h-H*px)/2
 const loc=side?Math.floor(p[0]/d):Math.floor(p[2]*.925/d)
 const stops=['#0c2237','#16549c','#13cef6','#8afbef','#ffb63e','#ff5126'].map(v=>[1,3,5].map(k=>parseInt(v.slice(k,k+2),16)))
 function scale(v){
   let t=Math.min(4.999,Math.max(0,v*4+1)),n=Math.floor(t)
   return 'rgb('+stops[n].map((x,k)=>x+(stops[n+1][k]-x)*(t-n)).join(',')+')'
 }
 g.save();g.translate(ox,oy);g.font='11px ui-monospace, monospace'
 const arrows=[]
 for(let x=0;x<W;x++)for(let y=0;y<H;y++){
   let j=(H-1-y)*W+x+i*4*area,k=side?((nz-1-y)*ny+x)*nx+loc:(loc*ny+ny-1-y)*nx+x
   let [vx,vy,vz]=[1,2,3].map(b=>(u[j+b*area]-128)/300),temp=u[j]/40,speed=Math.hypot(vx,vy,vz)
   let value=field===0?(r.arr[i*r.n+k]||-42)/168:field===1?temp/3:speed/.25
   g.fillStyle=r.mask&&r.mask[k]===0?'#526980':scale(value)
   g.fillRect(x*px,y*px,px+.5,px+.5)
   if(r.mask[k]&&x%3===1&&y%3===1)arrows.push([(x+.5)*px,(y+.5)*px,side?vy:vx,side?-vz:-vy])
 }
 g.lineWidth=1.1;g.strokeStyle='#e1f6ffcc'
 for(let [x,y,a,b] of arrows){
   let size=Math.min(2.5,Math.hypot(a,b)*15)*px
   if(size<2)continue
   g.save();g.translate(x,y);g.rotate(Math.atan2(b,a));g.beginPath();g.moveTo(-size*.5,0);g.lineTo(size*.5,0);g.lineTo(size*.5-3,2);g.moveTo(size*.5,0);g.lineTo(size*.5-3,-2);g.stroke();g.restore()
 }
 g.strokeStyle='#6d8fa7';g.strokeRect(0,0,W*px,H*px);g.fillStyle='#9bb3c4';g.textAlign='right'
 for(let j=0;j<=H*d;j+=.5)g.fillText(j.toFixed(1),-7,(H-j/d)*px+4)
 g.textAlign='center';g.fillText((side?'Depth':'Width')+' (m)',W*px/2,H*px+34)
 for(let j=0;j<=W*d;j+=.5)g.fillText(j.toFixed(1),j/d*px,H*px+15)
 g.translate(-34,H*px/2);g.rotate(-Math.PI/2);g.fillText((side?'Height':'Depth')+' (m)',0,0)
 g.restore()
 $('hint').textContent='Arrows · in-plane velocity'
 $('sub').textContent=(side?'x':'z')+' = '+((loc+.5)*d).toFixed(3)+' m  ·  '+Math.max(0,i*.4-offset).toFixed(2)+' s'
}
function graph(){
 const [g,w,h]=ctx($('plot')),r=current(),duration=params().seconds
 const X=t=>29+(w-38)*t/duration,Y=v=>h-20-(h-33)*Math.min(1,Math.max(0,(Math.log10(Math.max(v,.1))+1)/4))
 g.font='10px ui-monospace,monospace';g.fillStyle='#91a9bc';g.textAlign='right';g.lineWidth=1
 for(let v of [.1,1,10,100,1000]){
   g.fillText(v,25,Y(v)+3);g.strokeStyle=v===+$('limit').value?'#6d979a':'#203449'
   g.beginPath();g.moveTo(29,Y(v));g.lineTo(w-9,Y(v));g.stroke()
 }
 g.textAlign='center'
 for(let j=0;j<=3;j++)g.fillText(+(duration*j/3).toFixed(1)+'s',X(j*duration/3),h-3)
 letters.forEach((s,i)=>{
   g.strokeStyle=colors[i];g.lineWidth=1.8;g.beginPath()
   for(const row of r.frames){if(row[i+1]<.1)g.moveTo(X(row[0]),Y(.1));else g.lineTo(X(row[0]),Y(row[i+1]))}
   g.stroke()
 })
 g.fillStyle='#08172855';g.fillRect(X(time),0,w-X(time),h-17);g.fillStyle='white';g.fillRect(X(time),8,1.3,h-25)
}
function render(){
 const r=current(),c=params(),n=Math.min(r.frames.length-1,Math.floor(time*5+1e-6)),row=r.frames[n],hit=hits(r)
 $('time').textContent=time.toFixed(1)+' / '+c.seconds+' s';$('seek').value=time
 $('which').innerHTML='Source <b>'+src+'</b> · '+(nn(src)<3?'back':'front')+' '+['left','center','right'][nn(src)%3]
 $('sub').textContent=(r.engine||'MAC')+' · '+c.ach+' ACH · '+c.watts+' W/person'
 if(c.door>=0&&time>=c.door&&time<c.door+6)$('sub').textContent+=' · Door open'
 $('hint').textContent='Drag to orbit · Scroll to zoom'
 let q=mode==='section'?$('quantity').selectedIndex:0
 $('ticks').innerHTML=[['0.1','1','10','100','1k'],['0','.75','1.5','2.25','3'],['0','.06','.13','.19','.25']][q].map(x=>'<span>'+x+'</span>').join('')
 $('units').textContent=['Tracer dilution · ppm','Above supply · K','Air speed · m/s'][q]
 if(mode==='section')section()
 else{
   renderer.clear()
   if(mode==='six') letters.forEach(s=>show3d(s,$('tile'+s).getBoundingClientRect(),true))
   else show3d(src,stage.getBoundingClientRect(),false)
 }
 letters.forEach((s,i)=>{
   const a=$('row'+s),v=row[i+1],where=hit[i]
   a.querySelector('.val').textContent=v===0?'0':v<.01?'<0.01':v.toFixed(v<100?2:1)
   a.querySelector('.arrival').textContent=where<=time?where.toFixed(1)+' s':'—'
   a.querySelector('.bar div').style.width=Math.max(0,Math.min(100,(Math.log10(Math.max(.01,v))+2)*20))+'%'
   $('src'+s).classList.toggle('on',s===src)
 })
 let first=Math.min(...hit)
 $('summary').textContent=first>time?'No probe has crossed '+$('limit').value+' ppm.':letters.filter((s,i)=>hit[i]===first).join(' + ')+' crossed first at '+first.toFixed(1)+' s.'
 $('balance').textContent=row[8].toFixed(1)+' mL in cabin · '+Math.max(0,row[9]).toFixed(1)+' mL removed'
 $('dose').textContent=c.ml+' mL / '+c.duration+' s'
 $('description').textContent=r.engine==='MAC'?'The staggered-grid model solves incompressible Navier–Stokes with an effective viscosity and Boussinesq buoyancy. The probes average over a small volume around each nose.':'OpenFOAM v1912 solves buoyant flow with PIMPLE and transports a scalar. The probes sample the cells containing the six nose points. '+(r.engine==='WALE'?'This sensitivity run uses WALE for subgrid momentum mixing.':'This comparison uses a fixed effective viscosity.')
 $('parameters').textContent=(r.engine||'MAC')+' · '+r.size.join(' × ')+' cells · '+(c.h*100)+' cm grid · '+c.ach+' air changes per hour · '+c.watts+' W per person · '+c.spin+' s warm-up · tracer diffusivity '+c.diffusivity+' m²/s.'
 graph()
}
function size(){
 renderer.setPixelRatio(Math.min(1.6,devicePixelRatio))
 renderer.setSize(stage.clientWidth,stage.clientHeight,false);render()
}
function changeMode(m){
 mode=m;for(let key of ['one','six','section'])$(key).classList.toggle('on',key===mode)
 $('tiles').hidden=m!=='six';$('layout').classList.toggle('compare',m==='six');$('labels').hidden=m!=='one'
 $('reset').hidden=m!=='one';$('slice').hidden=m!=='section';canvas.hidden=m==='section'
 $('plane').hidden=$('quantity').hidden=m!=='section'
 $('note').textContent=m==='six'?'Matched releases · '+bank[env].label+' · '+$('limit').value+' ppm threshold · Select a cabin to inspect its probes.':'Simulated mixture. A threshold crossing is a sensor event, not a human smell report.'
 size()
}
function selectEnv(k){
 Object.values(cache).forEach(r=>r.textures.forEach(t=>t.dispose()))
 cache={};env=k;const runs=bank[k].runs
 if(!runs[src])src=Object.keys(runs)[0]
 for(let s of letters)$('src'+s).disabled=!runs[s]
 $('six').disabled=Object.keys(runs).length<6
 load(src);$('seek').max=params().seconds;time=Math.min(time,params().seconds)
 changeMode(mode==='six'&&$('six').disabled?'one':mode)
}
function play(value){
 playing=value
 $('play').innerHTML='<svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor"><path d="'+(playing?'M4 2h4v14H4zM11 2h4v14h-4z':'M4 2L16 9L4 16z')+'"/></svg>'
 $('play').setAttribute('aria-label',playing?'Pause':'Play')
 if(playing&&time>=params().seconds)time=0
}
for(const k of options)$('env').add(new Option(bank[k].label,k))
for(const [i,s] of letters.entries()){
 $('sources').insertAdjacentHTML('beforeend','<button id="src'+s+'">'+s+'</button>')
 $('src'+s).onclick=()=>{src=s;load(s);changeMode(mode==='six'?'one':mode)}
 $('readings').insertAdjacentHTML('beforeend','<div class="row" id="row'+s+'"><b style="color:'+colors[i]+'">'+s+'</b><div class="bar"><div style="background:'+colors[i]+'"></div></div><span class="val"></span><span class="arrival"></span></div>')
 $('tiles').insertAdjacentHTML('beforeend','<div class="tile" id="tile'+s+'"><div class="title"><b>'+s+'</b> '+(i<3?'Back':'Front')+' '+['left','center','right'][i%3]+'</div><small></small><div class="stat"></div></div>')
 $('labels').insertAdjacentHTML('beforeend','<div class="id">'+s+'</div>')
}
$('env').onchange=async()=>{
 const menu=$('env'), k=menu.value, preset=bank[k]
 if(!preset.runs){
   play(false)
   menu.disabled=true
   const status=$('status')
   status.textContent='Loading '+preset.label+'…'
   try{
     const reply=await fetch(preset.url)
     if(!reply.ok)throw Error('Data unavailable')
     preset.runs=await reply.json()
     status.textContent=''
   }catch{
     menu.value=env
     status.textContent='Could not load this preset. Select it again to retry.'
     return
   }finally{menu.disabled=false}
 }
 menu.value=k
 selectEnv(k)
}
$('limit').onchange=()=>changeMode(mode)
$('plane').onchange=$('quantity').onchange=()=>render()
$('seek').oninput=()=>{time=+$('seek').value;play(false);render()}
$('plot').onclick=e=>{time=Math.max(0,Math.min(1,(e.offsetX-29)/($('plot').clientWidth-38)))*params().seconds;play(false);render()}
$('reset').onclick=()=>{yaw=.445;pitch=.535;zoom=1;render()}
$('play').onclick=()=>play(!playing)
$('about').onclick=()=>{play(false);$('methods').showModal()}
$('close').onclick=()=>$('methods').close()
$('export').onclick=()=>{
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([current().csv],{type:'text/csv'}))
 a.download=env+'-'+src+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
for(let key of ['one','section','six'])$(key).onclick=()=>changeMode(key)
canvas.onpointerdown=e=>{
 if(mode==='six'){
   for(let s of letters){
     const r=$('tile'+s).getBoundingClientRect()
     if(e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom){$('src'+s).click();return}
   }
 }else{drag=[e.clientX,e.clientY,yaw,pitch];canvas.setPointerCapture(e.pointerId)}
}
canvas.onpointermove=e=>{if(drag){
 yaw=drag[2]-(e.clientX-drag[0])*.009;pitch=Math.max(.03,Math.min(1.55,drag[3]+(e.clientY-drag[1])*.008));render()
}}
canvas.onpointerup=canvas.onpointercancel=()=>drag=null
canvas.onwheel=e=>{if(mode==='one'){e.preventDefault();zoom=Math.min(2.6,Math.max(.75,zoom*Math.exp(-e.deltaY*.001)));render()}}
let then=0
function animate(now){
 if(playing){time=Math.min(params().seconds,time+Math.min(.15,(now-then)/1000)*+$('speed').value);if(time>=params().seconds)play(false);render()}
 then=now;requestAnimationFrame(animate)
}
selectEnv(env);play(false);new ResizeObserver(size).observe(stage);requestAnimationFrame(animate)
const library=JSON.parse($('lib').textContent)
let arrivals
function order(v){
 return [...new Set(v.filter(Number.isFinite))].sort((a,b)=>a-b).map(t=>letters.filter((_,i)=>v[i]===t).join(' + ')).join(' → ')||'No reports'
}
function code(v){
 const values=v.map(Number.isFinite).map(Number)
 for(let i=0;i<6;i++)for(let j=i+1;j<6;j++)values.push(Number(v[i]<v[j])-Number(v[i]>v[j]))
 return values
}
function infer(){
 const x=code(arrivals),scores=letters.map(()=>0)
 library.forEach((trial,k)=>{
   const z=code(trial[$('limit').selectedIndex].map(v=>v===31?Infinity:v))
   scores[k%6]+=Math.exp(-x.reduce((v,q,i)=>v+Math.abs(q-z[i]),0)/2)
 })
 const sum=scores.reduce((a,b)=>a+b,0),missing=letters.filter((s,i)=>!isFinite(arrivals[i]))
 $('rank').textContent=order(arrivals)
 $('silent').textContent=missing.length?'Unreported · '+missing.join(', '):'All six reported'
 $('estimate').textContent=missing.length===6?'No order evidence': 'Highest support · '+letters[scores.indexOf(Math.max(...scores))]
 $('weights').innerHTML=''
 for(let i=0;i<6;i++){
   $('pick'+letters[i]).classList.toggle('on',isFinite(arrivals[i]))
   const width=100*scores[i]/sum
   $('weights').insertAdjacentHTML('beforeend','<div class="row"><b>'+letters[i]+'</b><div class="bar"><div style="width:'+width+'%;background:'+colors[i]+'"></div></div><span class="val">'+width.toFixed(1)+'%</span></div>')
 }
}
$('infer').hidden=!library.length
$('infer').onclick=()=>{
 play(false);arrivals=hits(current());$('guess').showModal()
 $('trial').textContent='Full ride · '+$('limit').value+' ppm · '+bank[env].label
 infer()
}
$('dismiss').onclick=()=>$('guess').close()
$('clear').onclick=()=>{arrivals=letters.map(()=>Infinity);infer()}
letters.forEach((s,i)=>{
 $('edit').insertAdjacentHTML('beforeend','<button id="pick'+s+'">'+s+'</button>')
 $('pick'+s).onclick=()=>{
    arrivals[i]=Number.isFinite(arrivals[i])?Infinity:Math.max(0,...arrivals.filter(Number.isFinite))+1
    $('trial').textContent='Edited order · '+$('limit').value+' ppm'
    infer()
 }
})
$('example').hidden=!bank.foam
if(bank.foam)for(let s of ['A','B']){
 const rows=bank.foam.runs[s].csv.trim().split('\n').slice(1).map(v=>v.split(',').map(Number))
 const series=letters.map((_,j)=>rows.find(r=>r[j+1]>=1)?.[0]??Infinity)
 $('pair').insertAdjacentHTML('beforeend','<tr><td>'+s+'</td>'+series.slice(0,3).map(t=>'<td>'+t.toFixed(1)+'</td>').join('')+'<td>—</td><td>'+order(series)+'</td></tr>')
 $('look'+s).onclick=()=>{
   $('guess').close();$('limit').value='1';$('env').value='foam';src=s;time=12
   mode='one';selectEnv('foam');play(true)
 }
}

if (bank.foam && location.hash==='#compare') {
 src='A'
 time=30
 selectEnv('foam')
 $('infer').click()
}
if (bank.foam && location.hash==='#six') changeMode('six')
