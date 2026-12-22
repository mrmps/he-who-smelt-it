const film=$('film'),g=film.getContext('2d',{alpha:false}),W=film.width=innerWidth,H=film.height=innerHeight,V=H>W
const cx=W/2,cy=H/2,ink='#061321',white='#f3f7fa',mint='#67f2dc',amber='#ffac60',dim='#a5bbcb',blue='#395368'
let showSource=true,targetY=1.24,coords=[],fsize=0
const demo=Object.fromEntries(['one','section','six'].map(s=>{const img=new Image();img.src=s+'.png';return [s,img]}))
const loaded=Promise.all(Object.values(demo).map(v=>v.decode()))
const clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>1-(1-clamp(x))**4,smooth=x=>clamp(x)**2*(3-2*clamp(x)),lerp=(a,b,p)=>a+(b-a)*p
const sans='"Helvetica Neue",Arial,sans-serif',serif='Georgia,serif',mono='Menlo,monospace'
const headline=(s,x,y,sz,c=white,style='bold',align='center',track=null)=>{
 g.save();g.fillStyle=c;g.textBaseline='middle';g.textAlign=align
 g.font=(style==='italic'?'italic 400 ':style==='bold'?'700 ':style==='medium'?'500 ':'400 ')+sz+'px '+(style==='italic'?serif:style==='mono'?mono:sans)
 g.letterSpacing=(track??(style==='mono'?0:style==='italic'?-.048:style==='bold'?-.056:-.018))*sz+'px'
 g.fillText(s,x,y);g.restore()
}
function rect(x,y,w,h,c,r=0){g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()}
function ring(x,y,r,c,w=2){g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.stroke()}
function line(x,y,a,b,c,l=2){g.lineWidth=l;g.strokeStyle=c;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke()}
function gradient(x,y,dx,dy,stops){const v=g.createLinearGradient(x,y,x+dx,y+dy);stops.forEach((c,i)=>v.addColorStop(i/(stops.length-1),c));return v}
function glow(x,y,r,color){let u=g.createRadialGradient(x,y,0,x,y,r);u.addColorStop(0,color);u.addColorStop(1,'#0b223400');rect(0,0,W,H,u)}
function inBeat(t,delay,draw,dur=.5){
 let z=ease((t-delay)/dur)
 if(z<=0)return
 g.save();g.globalAlpha*=z;g.translate(0,50*(1-z));draw();g.restore()
}
function scene3d(source,sec,x,y,size,a,el=.48,m=1,labels=false,highlight=true,engine='foam'){
 if(env!==engine){for(const v of Object.values(cache))v.textures.forEach(t=>t.dispose());cache={};env=engine}
 src=source;time=sec;yaw=a;pitch=el;zoom=m;showSource=highlight
 let n=Math.min(Math.round(size*1.02),1344)
 if(n!==fsize){renderer.setSize(n,n,false);fsize=n}
 renderer.clear()
 show3d(source,{width:n,height:n,left:0,bottom:0},false)
 g.drawImage(canvas,x-size/2,y-size/2,size,size)
 if(labels){
   const list=hits(current())
   coords.forEach(([u,v],i)=>{
     const b=x+size*(u-.5),d=y+size*(v-.5),r=labels
     const hit=list[i]<=time
     if(hit)ring(b,d,r+5+15*(time-list[i])%17,'#69fadd77',2.5)
     rect(b-r,d-r,r*2,r*2,hit?mint:ink,r)
     ring(b,d,r,hit?mint:'#bdd6e9',1.8)
     headline(letters[i],b,d,r*1.17,hit?ink:white)
   })
 }
}
const metal=document.createElement('canvas');metal.width=W;metal.height=H
const mg=metal.getContext('2d'),noise=mg.createImageData(W,H)
let seed=7831
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
for(let j=0;j<H;j++){
 let n=rand()*8
 for(let i=0;i<W;i++){
   if(rand()<.023)n=rand()*9
   let v=54+n+rand()*3+23*Math.cos(i/240)+19*Math.cos(i/76+j/1390)+28*Math.sin(i/640)-20*j/H
   let k=(j*W+i)*4
   noise.data[k]=v*.8;noise.data[k+1]=v*.96;noise.data[k+2]=v*1.1;noise.data[k+3]=255
 }
}
mg.putImageData(noise,0,0)
function slide(open){
 if(open>=1)return
 for(let k of [-1,1]){
  g.save();g.translate(k*cx*open,0)
  let l=k===-1?0:cx
  g.drawImage(metal,l,0,cx,H,l,0,cx,H)
  rect(cx+(k<0?-16:0),0,16,H,gradient(cx+(k<0?-16:0),0,16,0,k===-1?['#455564','#a5bbc2','#041323']:['#041323','#a5bbc2','#455564']))
  line(cx+k*30,0,cx+k*30,H,'#e2f5fe77',2)
  g.restore()
 }
}
function title(t){
 const a=smooth((t-.1)/1.05)
 glow(cx,cy,920,'#1b4761')
 scene3d('E',Math.max(0,(t-2.25)*3.8),cx,V?1000:571,V?1120:799,.38-.75*smooth(t/4),.19+.30*smooth(t/4),1.025,0,false)
 slide(a)
 g.fillStyle=gradient(0,0,0,V?680:345,['#04111bee','#05131ea2','#06132100']);g.fillRect(0,0,W,H)
 const y=V?272:125
 headline('Who',cx-(V?242:251),y,V?132:139,white)
 headline('farted?',cx+(V?121:128),y-4,V?144:150,amber,'italic')
 inBeat(t,.95,()=>headline('Six passengers. One elevator.',cx,V?1640:1005,V?51:46,white,'medium'))
}
function probes(t){
 const x=V?cx:1392,y=V?930:536,z=V?1160:1070,tx=V?cx:112,align=V?'center':'left'
 const sec=t*4
 glow(x,y,z*.83,'#19465d')
 scene3d('E',sec,x,y,z,-.32+t*.19,.51+.12*Math.sin(t*.95),1,25,true)
 inBeat(t,0,()=>headline('A virtual sensor',tx,V?227:278,V?100:88,white,'bold',align))
 inBeat(t,.24,()=>headline('at every nose.',tx,V?345:387,V?109:102,mint,'italic',align))
 const pl=V?119:115,py=V?1490:664,pw=V?842:625,ph=V?140:150
 const r=current(),row=r.frames[Math.floor(sec*5)]
 inBeat(t,.55,()=>{
  const val=row[5]
  headline('Probe E',pl,py-50,38,amber,'bold','left')
  headline(val.toFixed(2)+' ppm',pl+pw,py-50,36,white,'mono','right')
  line(pl,py+ph,pl+pw,py+ph,blue,2)
  const ay=v=>py+ph-Math.log10(v+1)/Math.log10(31)*ph
  g.setLineDash([6,7]);line(pl,ay(1),pl+pw,ay(1),'#8ab7cb',2);g.setLineDash([])
  g.beginPath()
  for(let a of r.frames){if(a[0]>sec)break;g.lineTo(pl+pw*a[0]/16,ay(a[5]))}
  g.strokeStyle=amber;g.lineWidth=5;g.stroke()
  rect(pl+pw*row[0]/16-7,ay(val)-7,14,14,amber,7)
  headline('OpenFOAM  /  1 ppm tracer threshold',pl,py+ph+46,V?32:28,dim,'medium','left')
 })
}
function suite(t){
 const a=V?cx:92,align=V?'center':'left'
 const cols=V?2:3,d=V?427:398,s=V?442:440
 const left=V?cx-d/2:1292-d,top=V?645:304
 glow(V?cx:1330,cy,1020,'#153652')
 for(let i=0;i<6;i++){
   let x=left+(i%cols)*d,y=top+Math.floor(i/cols)*(V?404:466)
   inBeat(t,i*.055,()=>{
      scene3d(letters[i],Math.max(0,t*5.3),x,y,s,.56-.34*t/4,.39,1.0,0,true,'normal')
      headline(letters[i],x-d*.415,y-s*.30,34,amber,'mono')
   })
 }
 inBeat(t,.03,()=>headline('We simulated',a,V?184:367,V?85:78,white,'bold',align))
 if(V)inBeat(t,.26,()=>headline('192 farts.',a,315,150,amber,'italic'))
 else{
   inBeat(t,.27,()=>headline('192 farts.',a,505,136,amber,'italic','left'))
 }
 inBeat(t,.85,()=>headline('32 cabin setups × 6 sources',a,V?1714:666,V?45:40,dim,'medium',align))
}
function tally(t){
 const x=V?cx:97,y=V?265:254,align=V?'center':'left'
 const n=rides.filter(z=>z===1).length,progress=ease((t-.05)/1.55)
 const count=Math.round(n*progress)
 glow(V?cx:1340,V?1170:550,900,'#173b54')
 const dx=V?53:56,dy=V?47:60,firstx=(V?cx:1365)-7.5*dx,firsty=V?930:206
 let j=0
 for(let i=0;i<192;i++){
   const a=firstx+(i%16)*dx,b=firsty+Math.floor(i/16)*dy
   const marked=rides[i]===1&&j++<count
   let r=(V?14.2:16)*ease((t-.0022*i)/.34)
   if(marked){rect(a-r,b-r,r*2,r*2,amber,r)}
   else ring(a,b,r*.79,'#56738a',2.7)
 }
 inBeat(t,0,()=>headline('In',x,y,V?78:77,white,'bold',align))
 inBeat(t,.03,()=>headline(count+' runs,',x,y+(V?147:138),V?157:145,amber,'bold',align))
 inBeat(t,.43,()=>headline('an innocent passenger',x,y+(V?310:298),V?79:70,white,'bold',align))
 inBeat(t,.7,()=>headline('detected it first.',x,y+(V?408:394),V?93:88,mint,'italic',align))
 inBeat(t,1.4,()=>headline('192 simulations  /  1 ppm tracer threshold',x,V?1630:849,V?34:30,dim,'medium',align))
}
function seq(s,sec,x,y,wide,final){
 const r=load(s),a=hits(r),idx=[1,0,2],sc=wide/480
 for(let i=0;i<3;i++){
  let k=idx[i],hit=sec>=a[k],b=x+(i-1)*154*sc
  if(i>0){
   const mx=b-77*sc;line(mx-15*sc,y,mx+14*sc,y,dim,3)
   line(mx+4*sc,y-9*sc,mx+14*sc,y,dim,3);line(mx+4*sc,y+9*sc,mx+14*sc,y,dim,3)
  }
  let rad=(39+10*Math.exp(-Math.abs(sec-a[k])*3))*sc
  rect(b-rad,y-rad,2*rad,2*rad,hit?mint:'#233b51',rad)
  headline(hit?letters[k]:'?',b,y,47*sc,hit?ink:dim)
  if(!final)headline(hit?a[k].toFixed(1)+'s':'–',b,y+79*sc,29*sc,dim,'mono')
 }
}
function twins(t){
 let final=t>=7,sec=Math.min(30,t*30/6.65)
 glow(cx,cy,1180,'#18394f')
 const x1=V?cx-234:cx-429,x2=V?cx+234:cx+429,y=V?873:534
 if(!final){
   inBeat(t,0,()=>headline('Can the order prove it?',cx,V?243:110,V?83:89,white))
   inBeat(t,.3,()=>headline('OpenFOAM   /   '+sec.toFixed(1).padStart(4,'0')+' s',cx,V?362:200,V?42:34,mint,'mono'))
 }else{
   inBeat(t,7,()=>headline('Different culprits.',cx,V?220:82,V?94:79,white))
   inBeat(t,7.25,()=>headline('Same order.',cx,V?338:168,V?105:87,amber,'italic'))
 }
 for(let i=0;i<2;i++){
   const s='AB'[i],x=i?x2:x1
   const q=V?620:540
   scene3d(s,sec,x,y,q,.21+.19*smooth(t/6),.52,.98,0,true)
   headline('Source '+s,x,V?531:246,V?50:40,amber)
   seq(s,sec,x,V?1290:859,V?432:500,final)
 }
 const footer=final?'D, E and F never reached 1 ppm.':'First three probes to reach 1 ppm'
 inBeat(t,final?7.2:.4,()=>headline(footer,cx,V?1590:1022,V?43:34,dim,'medium'))
}
function outro(t){
 const a=V?cx:90,al=V?'center':'left',x=V?cx:1330
 glow(x,cy,960,'#1b3b55')
 let y=V?960:545
 const state=t<1.16?'one':t<2.27?'section':'six'
 const pic=demo[state]
 const w=(V?982:1050)*(1+.029*smooth(t/5)),h=w*pic.height/pic.width
 g.save()
 g.translate(x,y)
 g.shadowColor='#01050c';g.shadowBlur=65;g.shadowOffsetY=35
 rect(-w/2,-h/2,w,h,ink,26)
 g.shadowColor='transparent';g.clip()
 g.drawImage(pic,-w/2,-h/2,w,h)
 g.restore()
 inBeat(t,0,()=>headline('He Who',a,V?300:352,V?125:119,white,'bold',al))
 inBeat(t,.18,()=>headline('Smelt It',a,V?447:503,V?161:140,mint,'italic',al))
 inBeat(t,.52,()=>headline('Try the simulator.',a,V?1508:698,V?64:53,white,'bold',al))
 inBeat(t,.84,()=>headline('Change the source. Replay the ride.',a,V?1609:778,V?40:35,dim,'medium',al))
 if(t>5.34)slide(1-smooth((t-5.34)/.63))
}
window.shot=async t=>{
 await loaded
 rect(0,0,W,H,ink)
 if(t<4)title(t)
 else if(t<8)probes(t-4)
 else if(t<12)suite(t-8+.08)
 else if(t<16)tally(t-12+.09)
 else if(t<26)twins(t-16)
 else outro(t-26)
 return film.toDataURL('image/jpeg',.96)
}
