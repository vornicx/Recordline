import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import worker from '../src/worker.mjs';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
fs.mkdirSync("dist",{recursive:true});
const read=path=>fs.readFileSync('public/'+path,'utf8');
const env={ASSETS:{fetch(req){
 const path='public'+new URL(req.url).pathname;
 return fs.existsSync(path)?new Response(fs.readFileSync(path)):new Response(null,{status:404});
}}};
const routes=['/','/tools/','/guides/','/training/','/pilot/','/about/','/privacy/','/legal/','/releases/','/example/','/training/resume/','/crear/',...fs.readdirSync('public/tools').map(t=>'/tools/'+t+'/'),...['plan','prepare','test'].map(t=>'/tools/?task='+t),...['source','review','output'].map(t=>'/example/?view='+t),'/recordline-offline.html','/training/recordline-first-training.ipynb','/training/recordline-first-training.ipynb?input=files','/pilot/sample.csv'];
const pages={};
const uri=(name,type)=>'data:'+type+';base64,'+fs.readFileSync('public/'+name).toString('base64');
const mark=uri('mark.svg','image/svg+xml');
const styles=read('studio.css').replace(/url\('\/art\/([^']+)'\)/g,(_,name)=>'url('+uri('art/'+name,name.endsWith('woff')?'font/woff':'image/webp')+')');
for(const route of routes){
 const response=await worker.fetch(new Request('https://recordline.test'+route),env);
 if(!response.ok)throw Error(route+' '+response.status);
 let out=await response.text();
 if(route.endsWith('/')){fs.mkdirSync('dist'+route,{recursive:true});fs.writeFileSync('dist'+route+'index.html',out)}
 if(route.includes('.ipynb')||route.endsWith('.csv')){
  if(!route.includes('?'))fs.writeFileSync('dist'+route,out);
 }
 out=out.replace('<link rel="stylesheet" href="/studio.css">','<style>/* LIB_STYLES */</style>').replace('/mark.svg',mark);
 pages[route]=out;
}
let home=pages['/'];delete pages['/'];
const css=read('home.css').replace(/url\('\/art\/([^']+)'\)/g,(_,name)=>'url('+uri('art/'+name,name.endsWith('woff')?'font/woff':'image/webp')+')');
const inline=read('home.js');
home=home.replace('/mark.svg',mark).replace('<link rel="stylesheet" href="/home.css">',()=>'<style>'+css+'</style>').replace('<script src="/home.js" defer></script>','');
const data=JSON.stringify({pages,styles}).replaceAll('<','\\u003c');
const fonts=['inter','bodoni-moda'].map(name=>read('art/'+name+'.txt')).join('\n');
home=home.replace('</body>',()=>'<script>'+inline+'</script>\n<!--\n'+fonts+'\n-->\n<dialog id="workspace" aria-label="Recordline workspace"><button id="leave" aria-label="Close workspace">Close</button><iframe title="Recordline tool"></iframe></dialog>\n<style>#workspace{position:fixed;inset:0;border:0;background:#f9fafb;width:100%;height:100%;max-height:none;max-width:none;padding:0;margin:0}#leave{height:36px;width:100%;background:#151b29;color:white;font-size:14px}#workspace iframe{width:100%;height:calc(100% - 36px);border:0;display:block}body:has(dialog[open]){overflow:hidden}</style>\n<script>const bundle='+data+';\n'+fs.readFileSync('scripts/portable-nav.js','utf8')+'</script></body>');
fs.writeFileSync('dist/Recordline.html',home);
console.log('Bundled',routes.length,'routes,',Buffer.byteLength(home),'bytes');
