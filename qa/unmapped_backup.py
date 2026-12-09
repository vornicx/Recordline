"""An incomplete checkpoint cannot silently lose unmapped rows."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nWhere are the lockers?,Beyond the blue door.\nIs the gallery open?,\n'
JSONL=b'{"text":"Can I see the blue vase?","category":"Access"}\n{"text":"Can I visit on a holiday?","category":"Hours"}\n'
NAME='museum.jsonl'
def upload(page,name,mime,data):
 page.locator('#rl-files').set_input_files({'name':name,'mimeType':mime,'buffer':data})
def save(page,button):
 with page.expect_download() as e:button.click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  net=[];errors=[]
  def open_page():
   p=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
   p.set_default_timeout(5000);p.goto(BASE+'/tools/prepare/#app')
   p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:errors.append(str(e)))
   p.context.set_offline(True)
   return p
  page=open_page();panel=page.locator('#rl-panel')
  upload(page,'existing.csv','text/csv',CSV)
  expect(panel).to_contain_text('2 records found')
  page.locator('[data-step="2"]').click();panel.locator('[data-action="exclude"]').click()
  page.locator('[data-step="3"]').click()
  reference=save(page,panel.locator('[data-action="train"]'))
  page.locator('[data-step="0"]').click()
  upload(page,NAME,'application/x-ndjson',JSONL)
  expect(page.get_by_role('button',name='Map columns for '+NAME)).to_be_visible()
  capture=[]
  def cancel(d):
   capture.append(d.message);d.dismiss()
  page.once('dialog',cancel);page.locator('#rl-save').click()
  assert len(capture)==1 and 'keep only the file names' in capture[0]
  assert 'import again' in capture[0]
  expect(page.get_by_role('button',name='Map columns for '+NAME)).to_be_visible()
  page.once('dialog',lambda d:d.accept())
  checkpoint=save(page,page.locator('#rl-save'))
  raw=json.loads(checkpoint)
  assert len(raw['decisions'])==1 and raw['decisions'][0]['decision']=='exclude'
  assert raw['files'][1]['records']==[] and b'blue vase' not in checkpoint
  page.close()
  p=open_page();pan=p.locator('#rl-panel')
  p.locator('#rl-restore').set_input_files({'name':'museum-project.json','mimeType':'application/json','buffer':checkpoint})
  expect(pan).to_contain_text('Original needed')
  expect(pan).to_contain_text('Remove this entry, then import the original file and map its columns.')
  expect(p.get_by_role('button',name='Map columns for '+NAME)).to_have_count(0)
  p.locator('[data-step="3"]').click();expect(pan.locator('[data-action="train"]')).to_be_disabled()
  p.locator('[data-step="0"]').click();p.get_by_role('button',name='Remove '+NAME).click()
  p.locator('[data-step="3"]').click()
  assert save(p,pan.locator('[data-action="train"]'))==reference
  p.locator('[data-step="0"]').click()
  upload(p,NAME,'application/x-ndjson',JSONL)
  p.get_by_role('button',name='Map columns for '+NAME).click()
  p.locator('#rl-map-user').select_option(label='text')
  p.locator('#rl-map-assistant').select_option(label='category')
  p.locator('#rl-map-submit').click()
  expect(pan).to_contain_text('4 records found')
  p.locator('[data-step="3"]').click()
  result=save(p,pan.locator('[data-action="train"]')).splitlines()
  assert result[0]==reference.splitlines()[0]
  assert [json.loads(row)['messages'][1]['content'] for row in result[1:]]==['Access','Hours']
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors,(net,errors)
  p.close()
  print(width,'warn/cancel, restore, export gate, exact original data and recovery verified; zero requests')
