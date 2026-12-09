"""Visible resume path, backup consent and loss prevention."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nIs the fictional cabinet open?,Yes. Email records@example.invalid.\nWhere is the red jar?,\n'
guard="() => !window.dispatchEvent(new Event('beforeunload',{cancelable:true}))"
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  opts=dict(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  p=br.new_page(**opts);p.set_default_timeout(5000);p.goto(BASE+'/tools/prepare/#app')
  net=[];errors=[];p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:errors.append(str(e)))
  p.context.set_offline(True)
  expect(p.get_by_role('button',name='Open project',exact=True)).to_be_visible()
  assert not p.evaluate(guard)
  p.locator('#rl-files').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':CSV})
  expect(p.locator('#rl-panel')).to_contain_text('2 records found')
  assert p.evaluate(guard)
  p.locator('[data-step="2"]').click();p.locator('[data-action="exclude"]').click()
  capture=[]
  p.once('dialog',lambda d:(capture.append(d.message),d.dismiss()))
  p.locator('#rl-save').click()
  assert 'plain text' in capture[0] and 'original records' in capture[0] and p.evaluate(guard)
  p.once('dialog',lambda d:d.accept())
  with p.expect_download() as e:p.locator('#rl-save').click()
  saved=Path(e.value.path()).read_bytes();doc=json.loads(saved)
  assert len(doc['files'][0]['records'])==2 and doc['decisions'][0]['decision']=='exclude'
  assert b'records@example.invalid' in saved and not p.evaluate(guard)
  p.locator('[data-step="1"]').click()
  p.locator('[data-action="record-category"]').click()
  p.locator('#rl-category-name').fill('Access')
  p.locator('#rl-category-set').click()
  assert p.evaluate(guard)
  p.once('dialog',lambda d:d.accept())
  p.locator('#rl-reset').click()
  assert not p.evaluate(guard)
  with p.expect_file_chooser() as picker:p.get_by_role('button',name='Open project',exact=True).click()
  picker.value.set_files({'name':'recordline-project.json','mimeType':'application/json','buffer':saved})
  expect(p.locator('#rl-announce')).to_contain_text('Project restored')
  assert not p.evaluate(guard)
  p.locator('[data-step="3"]').click()
  with p.expect_download() as e:p.locator('[data-action="train"]').click()
  lines=Path(e.value.path()).read_text().splitlines()
  assert len(lines)==1 and '[EMAIL_1]' in lines[0] and 'records@example.invalid' not in lines[0]
  assert not net and not errors and p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(net,errors)
  p.close()
  print(width,'visible file chooser; cancel and plain-text warning; dirty state; restore and masked export; no network')
 # Real browser beforeunload on reload, not only synthetic guards.
 p=br.new_page();p.goto(BASE+'/tools/prepare/#app')
 p.get_by_role('button',name='Try an example',exact=True).click()
 seen=[]
 p.once('dialog',lambda d:(seen.append(d.type),d.accept()))
 p.reload()
 assert seen==['beforeunload'],seen
 expect(p.get_by_role('button',name='Open project',exact=True)).to_be_visible()
 print('Chromium reload prompted after unsaved import')
