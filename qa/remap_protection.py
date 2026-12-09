"""Protect explicit review work before changing a file's column pairing."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,selector):
 with p.expect_download() as e: p.locator(selector).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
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
   def add(name,data):
    p.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/csv','buffer':data})
   add('fictional-a.csv',b'question,answer,alternate\nWhere is the blue vase?,,In the lower gallery.\n')
   expect(p.locator('#rl-panel')).to_contain_text('1 record')
   add('fictional-b.csv',b'question,answer\nIs the book in the museum?,\n')
   expect(p.locator('#rl-panel')).to_contain_text('2 records found')
   p.locator('[data-step="1"]').click()
   p.locator('#rl-panel [data-action="record-category"]').click()
   p.locator('#rl-category-name').fill('Exhibits')
   p.locator('#rl-category-set').click()
   p.locator('[data-step="2"]').click()
   p.locator('#rl-panel [data-action="exclude"]').click()
   p.locator('#rl-panel [data-action="exclude"]').click()
   def project():
    p.once('dialog',lambda d:d.accept())
    return json.loads(take(p,'#rl-save'))
   before=project()
   assert len(before['decisions'])==2 and before['files'][0]['records'][0]['category']=='Exhibits'
   p.locator('[data-step="0"]').click()
   mapper=p.get_by_role('button',name='Map columns for fictional-a.csv')
   mapper.click()
   p.locator('#rl-map-user').select_option(label='question (column 1)')
   p.locator('#rl-map-assistant').select_option(label='alternate (column 3)')
   prompts=[]
   def cancel(dialog):prompts.append(dialog.message);dialog.dismiss()
   p.once('dialog',cancel)
   p.locator('#rl-map-submit').click()
   assert len(prompts)==1 and '1 review decision' in prompts[0] and '1 category assignment' in prompts[0],prompts
   expect(p.locator('#rl-mapper')).to_be_visible()
   p.locator('#rl-map-cancel').click()
   assert project()==before
   mapper.click()
   p.locator('#rl-map-user').select_option(label='question (column 1)')
   p.locator('#rl-map-assistant').select_option(label='alternate (column 3)')
   p.once('dialog',lambda d:d.accept())
   p.locator('#rl-map-submit').click()
   expect(p.locator('#rl-mapper')).to_be_hidden()
   after=project()
   assert after['decisions']==before['decisions'][1:]
   assert after['files'][1]==before['files'][1] and 'category' not in after['files'][0]['records'][0]
   p.locator('[data-step="3"]').click()
   rows=take(p,'#rl-panel [data-action="train"]').splitlines()
   assert len(rows)==1 and json.loads(rows[0])['messages'][1]['content']=='In the lower gallery.'
   assert not net and not errs and p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(net,errs)
   print('Remap cancellation preserves draft; confirmed remap protects other file and export.',width,flush=True)
