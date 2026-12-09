"""Recipient checks a valid or altered dataset bundle without the source project."""
import os,io,zipfile,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
def pick(p,archive,expected=''):
 p.locator('#verify-archive').set_input_files({'name':'test.zip','mimeType':'application/zip','buffer':archive})
 p.locator('#expected-snapshot').fill(expected);p.locator('#check-archive').click()
def rewrite(entries,mode=zipfile.ZIP_STORED):
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=mode) as z:
  for name,body in entries.items():z.writestr(name,body)
 return out.getvalue()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    seen=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
    ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=seen,content_type='text/html'))
   p,recipient=ctx.new_page(),ctx.new_page()
   p.goto(BASE+'/tools/sources/');recipient.goto(BASE+'/tools/sources/#verify-zip')
   req=[];ctx.on('request',lambda r:req.append(r.url) if r.url.startswith(('http://','https://')) else None)
   ctx.set_offline(True)
   p.locator('#examples').click()
   data=take(p,'#snapshot');assert data==take(p,'#snapshot')
   with zipfile.ZipFile(io.BytesIO(data)) as z:blob={x:z.read(x) for x in z.namelist()}
   id=json.loads(blob['manifest.json'])['snapshot_id']
   expect(p.locator('#snapshot-full-id')).to_have_text(id)
   expect(recipient.locator('#counts')).to_have_text('0 training · 0 evaluation')
   pick(recipient,data);expect(recipient.locator('#zip-status')).to_have_text('ZIP matches its manifest. 2 training · 2 evaluation.')
   expect(recipient.locator('#zip-id')).to_have_text(id)
   pick(recipient,data,id.upper());expect(recipient.locator('#zip-status')).to_have_text('ZIP matches the expected snapshot. 2 training · 2 evaluation.')
   pick(recipient,data,'0'*64);expect(recipient.locator('#zip-status')).to_contain_text('not the expected snapshot ID')
   pick(recipient,data[:-1]);expect(recipient.locator('#zip-status')).to_contain_text('Choose an intact ZIP')
   expect(recipient.locator('#zip-id')).to_be_hidden()
   pick(recipient,rewrite(blob,zipfile.ZIP_DEFLATED));expect(recipient.locator('#zip-status')).to_contain_text('Choose an intact ZIP')
   altered={**blob,'train.jsonl':blob['train.jsonl'].replace(b'"user"',b'"USER"',1)}
   assert altered['train.jsonl']!=blob['train.jsonl'] and len(altered['train.jsonl'])==len(blob['train.jsonl'])
   pick(recipient,rewrite(altered));expect(recipient.locator('#zip-status')).to_have_text('Checksum does not match: train.jsonl.')
   manifest=json.loads(blob['manifest.json']);manifest['snapshot_id']='0'*64
   pick(recipient,rewrite({**blob,'manifest.json':json.dumps(manifest).encode()}))
   expect(recipient.locator('#zip-status')).to_have_text('The snapshot ID does not match these files.')
   expect(recipient.locator('#counts')).to_have_text('0 training · 0 evaluation')
   assert not req and recipient.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Offline recipient matched original; wrong ID, truncation, changed rows and manifest rejected:',width,flush=True)
