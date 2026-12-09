"""Both import and manual remapping must use the same encoding detection."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def upload(p,filename,data):
 p.locator('#rl-files').set_input_files({'name':filename,'mimeType':'text/plain','buffer':data})
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width,encoding,ext in [(320,'utf-16le','csv'),(412,'utf-16be','tsv'),(1440,'cp1252','csv')]:
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   ctx.set_default_timeout(3900);p=ctx.new_page()
   if os.getenv('RECORDLINE_PUBLIC_PREP_FILE'):
    asset=Path(os.environ['RECORDLINE_PUBLIC_PREP_FILE']).read_bytes()
    h=json.loads(Path(os.environ['RECORDLINE_PUBLIC_PREP_HEADERS']).read_text())
    p.route(BASE+'/tools/prepare/',lambda route:route.fulfill(body=asset,headers=h))
   p.goto(BASE+'/tools/prepare/#app')
   net=[];errs=[]
   p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:errs.append(str(e)))
   ctx.set_offline(True)
   delim='\t' if ext=='tsv' else ','
   values=[('¿Dónde está el catálogo?','En recepción, junto al café.'),('¿A qué hora abre la exposición?','Abre por la mañana.')]
   def field(x):return '"'+x.replace('"','""')+'"'
   csv='\r\n'.join(delim.join(map(field,row)) for row in [('customer_question','approved_reply'),*values])+'\r\n'
   upload(p,'legacy-fictional.'+ext,csv.encode(encoding))
   panel=p.locator('#rl-panel'); d=p.get_by_role('dialog',name='Map columns')
   expect(panel).to_contain_text({'utf-16le':'UTF-16LE','utf-16be':'UTF-16BE','cp1252':'Windows-1252'}[encoding])
   p.get_by_role('region',name='Next step for imported files').get_by_role('button',name='Choose columns').click()
   expect(d.get_by_label('Question column')).to_have_value('0')
   expect(d.get_by_label('Answer column')).to_have_value('1')
   expect(d.locator('#rl-map-samples')).to_contain_text('En recepción, junto al café.')
   d.get_by_role('button',name='Apply mapping').click()
   p.locator('[data-step="3"]').click()
   with p.expect_download() as e:panel.locator('[data-action="train"]').click()
   raw=Path(e.value.path()).read_bytes()
   assert not raw.startswith(b'\xef\xbb\xbf')
   assert values==[tuple(m['content'] for m in json.loads(line)['messages']) for line in raw.decode('utf-8').splitlines()]
   assert not net and not errs and p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(net,errs)
   print('Legacy encoding mapped to exact UTF-8 chat output:',width,encoding,ext,flush=True)
