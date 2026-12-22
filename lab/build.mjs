import {build} from 'esbuild'
import fs from 'node:fs'
const pages=process.argv[2]==='--pages'
const dest=pages?'tmp/pages/index.html':(process.argv[2]||'output/Elevator.html')
const bundle=JSON.parse(fs.readFileSync('tmp/bundle.json','utf8'))
if (pages) {
  if(!bundle.foam)throw Error('Build the full OpenFOAM bundle before publishing')
  fs.mkdirSync('tmp/pages',{recursive:true})
  fs.writeFileSync('tmp/pages/.nojekyll','')
  fs.copyFileSync('media/cover.jpg','tmp/pages/cover.jpg')
  for(const [key,set] of Object.entries(bundle)){
    if(key==='foam')continue
    set.url=key+'.json'
    fs.writeFileSync('tmp/pages/'+set.url,JSON.stringify(set.runs))
    delete set.runs
  }
}
const out=await build({entryPoints:['lab/app.js'],write:false,bundle:true,minify:true,legalComments:'inline'})
const notices=['three','fflate'].map(lib=>fs.readFileSync('node_modules/'+lib+'/LICENSE','utf8')).join('\n')
const html=fs.readFileSync('lab/view.html','utf8')
  .replace('__LIB__',()=>fs.existsSync('output/library.json')?fs.readFileSync('output/library.json','utf8'):'[]')
  .replace('__APP__',()=>out.outputFiles[0].text.replaceAll('</script','<\\/script'))
  .replace('__DATA__',()=>JSON.stringify(bundle).replaceAll('<','\\u003c'))
fs.writeFileSync(dest,html+'\n<!--\n'+notices+'\n-->')
