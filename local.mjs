import http from 'node:http';
import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import worker from './src/worker.mjs';
const types={'.js':'text/javascript; charset=utf-8','.webp':'image/webp','.woff':'font/woff','.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml'};
const folder=fileURLToPath(new URL('./public/',import.meta.url));
const port=Number(process.env.PORT||4371);
export const server=http.createServer(async(req,res)=>{
try{
 const original=new URL(req.url,'http://127.0.0.1:'+port);
 const request=new Request(original,{method:req.method,headers:req.headers});
 const response=await worker.fetch(request,{LOCAL_DEV:true,ASSETS:{async fetch(req){
 const name=path.resolve(folder,'.'+new URL(req.url).pathname);
 if(!name.startsWith(folder))return new Response(null,{status:404});
 try{const b=await fs.readFile(name);return new Response(req.method==='HEAD'?null:b,{headers:{'Content-Type':types[path.extname(name)]||'application/octet-stream'}});}
 catch{return new Response(null,{status:404});}
 }}});
 res.writeHead(response.status,Object.fromEntries(response.headers));
 res.end(Buffer.from(await response.arrayBuffer()));
}catch(e){console.error(e);res.writeHead(500).end('Error');}
}).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+port));
