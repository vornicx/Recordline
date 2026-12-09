"""Research persona: a reformulated example can't cross splits within a known conversation."""
import json,os,zipfile,io
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
def fill(p,label,group,purpose,q,a):
 p.locator('#label').fill(label);p.locator('#group').fill(group);p.locator('#purpose').select_option(purpose)
 b=(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]},ensure_ascii=False)+'\n').encode()
 p.locator('#file').set_input_files({'name':'synthetic.jsonl','mimeType':'application/x-ndjson','buffer':b})
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   ctx.set_default_timeout(6200)
   if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    asset=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
    ctx.route(BASE+'/tools/sources/',lambda route:route.fulfill(body=asset,content_type='text/html'))
   p=ctx.new_page();p.goto(BASE+'/tools/sources/')
   network=[];ctx.on('request',lambda r:network.append(r.url) if r.url.startswith(('http://','https://')) else None)
   ctx.set_offline(True)
   fill(p,'Opening request','museo-08','train','¿Puedo recoger la caja de minerales en la estación vieja?','En el salón norte.')
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#status')).to_have_text('Source added.')
   fill(p,'Reworded follow-up','ＭＵＳＥＯ 08','eval','¿Es la antigua estación un punto de entrega para la colección de piedras?','En el salón norte.')
   expect(p.locator('#group-assignment-status')).to_contain_text('already assigned to training (1 source)')
   expect(p.locator('#group-assignment')).to_have_attribute('data-conflict','')
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#status')).to_contain_text('This group is already assigned to training.')
   expect(p.locator('#rows > li')).to_have_count(1)
   p.get_by_role('button',name='Use training for this file').click()
   expect(p.locator('#purpose')).to_have_value('train')
   expect(p.locator('#allow')).not_to_be_checked()
   assert p.locator('#file').evaluate('e=>e.files.length')==1
   expect(p.locator('#use-group-split')).to_be_hidden()
   p.locator('#add').click()
   expect(p.locator('#status')).to_contain_text('Nothing was added.')
   expect(p.locator('#rows > li')).to_have_count(1)
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#group-assignment-status')).to_contain_text('training (2 sources)')
   fill(p,'Independent evaluation','public-demo-17','eval','¿Qué días abre el laboratorio submarino de madera?','Los jueves de este ejemplo.')
   expect(p.locator('#group-assignment')).to_be_hidden()
   p.locator('#allow').check();p.locator('#add').click()
   with zipfile.ZipFile(io.BytesIO(take(p,'#snapshot'))) as z:
    t,e=z.read('train.jsonl'),z.read('eval.jsonl')
    assert len(t.splitlines())==2 and len(e.splitlines())==1
    assert b'museo-08' not in t and b'public-demo-17' not in e
    assert 'antigua estación'.encode() in t and 'antigua estación'.encode() not in e
   assert not network and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('group warning, split kept, permission renewed, file retained, ZIP and no network PASS',width)
