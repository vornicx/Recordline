async () => {
  const packed = __PACKED_PAYLOAD__;
  const release = __RELEASE_NUMBER__;
  const worker = '/accounts/' + accountId + '/workers/scripts/recordline-preview';
  const origin = 'https://api.cloudflare.com/client/v4';
  const site = JSON.parse(await new Response(new Blob([
    Uint8Array.from(atob(packed), c => c.charCodeAt(0))
  ]).stream().pipeThrough(new DecompressionStream('deflate'))).text());
  const manifest = {}, content = {};
  const types = {html:'text/html; charset=utf-8', css:'text/css; charset=utf-8', svg:'image/svg+xml'};
  const enc = new TextEncoder();
  for (const [name, body] of Object.entries(site)) {
    if (!name.startsWith('/')) continue;
    const ext = name.split('.').pop();
    if (!types[ext]) throw Error('Unexpected public asset type');
    const bytes=enc.encode(body); let binary='';
    for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    const b64=btoa(binary);
    const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(b64 + ext))),
      n => n.toString(16).padStart(2, '0')).join('').slice(0, 32);
    manifest[name] = {hash, size:bytes.length};
    content[hash] = [b64, types[ext]];
  }
  if (!site['worker.mjs']?.includes('Preview v' + release) || !manifest['/tools/prepare/index.html'])
    throw Error('Incorrect release candidate');
  const sub = await cloudflare.request({method:'GET',path:'/accounts/'+accountId+'/workers/subdomain'});
  if (sub.result.subdomain !== 'enthusiastic-mass') throw Error('Wrong target account');
  await cloudflare.request({method:'GET',path:worker+'/settings'});
  const session = await cloudflare.request({method:'POST',path:worker+'/assets-upload-session',body:{manifest}});
  let jwt = session.result.jwt;
  for (const bucket of session.result.buckets ?? []) {
    const form = new FormData();
    for (const hash of bucket) {
      const file = content[hash];
      if (!file) throw Error('Unknown asset hash');
      form.append(hash,new Blob([file[0]],{type:file[1]}),hash);
    }
    const response = await fetch(origin+'/accounts/'+accountId+'/workers/assets/upload?base64=true',{
      method:'POST',headers:{Authorization:'Bearer '+session.result.jwt},body:form
    });
    const data = await response.json();
    if (!response.ok || !data.success) throw Error('Asset upload failed: '+response.status);
    if (data.result?.jwt) jwt = data.result.jwt;
  }
  const metadata = {main_module:'worker.mjs',compatibility_date:'2026-12-01',
    bindings:[{name:'ASSETS',type:'assets'}],
    assets:{jwt,config:{html_handling:'none',run_worker_first:true}},
    annotations:{'workers/message':'Recordline v'+release+' preview','workers/tag':'recordline-v'+release}};
  const form = new FormData();
  form.append('metadata',new Blob([JSON.stringify(metadata)],{type:'application/json'}));
  for (const [name, body] of Object.entries(site)) {
    if (!name.startsWith('/')) form.append(name,new Blob([body],{type:'application/javascript+module'}),name);
  }
  const result = await cloudflare.request({method:'POST',path:worker+'/versions',body:form});
  return {id:result.result.id,number:result.result.number,assetFiles:Object.keys(manifest).length};
}
