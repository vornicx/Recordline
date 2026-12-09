"""Case and composed accents reuse labels; legacy collisions remain explicit."""
import json,os,unicodedata
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=os.environ['RECORDLINE_QA_URL']
CSV=('question,answer\n'+''.join(f'Which fictional zone is {key}?,Ask at the desk.\n' for key in ['one','two','three','four'])).encode()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(ROOT+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('dialog',lambda msg:msg.accept());page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  page.locator('[data-step="1"]').click()
  edit=page.locator('[data-action="record-category"]')
  name=page.locator('#rl-category-name')
  helptext=page.locator('#rl-category-help')
  nxt=page.locator('[data-action="next-row"]')
  def set_label(value,expected=None):
   edit.click();name.fill(value)
   if expected:expect(helptext).to_contain_text(expected)
   page.locator('#rl-category-set').click()
  set_label('Recepción')
  nxt.click()
  set_label(unicodedata.normalize('NFD','  RECEPCIÓN  '),'Uses existing category: Recepción')
  expect(edit).to_have_text('Category: Recepción')
  nxt.click()
  set_label('Recepcion')
  expect(edit).to_have_text('Category: Recepcion') # distinct accent, do not guess
  with page.expect_download() as save:page.locator('#rl-save').click()
  draft=json.loads(Path(save.value.path()).read_bytes())
  assert [r.get('category') for r in draft['files'][0]['records']]==['Recepción','Recepción','Recepcion',None]
  draft['files'][0]['records'][1]['category']='RECEPCIÓN' # simulate a legacy case variant
  page.locator('#rl-restore').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':json.dumps(draft).encode()})
  expect(edit).to_have_text('Category: Recepción')
  for _ in range(3):nxt.click()
  edit.click();name.fill('recepción')
  expect(helptext).to_contain_text('Several existing names match')
  page.locator('#rl-category-set').click()
  expect(page.locator('#rl-category-alert')).to_contain_text('no records changed')
  name.fill('RECEPCIÓN');page.locator('#rl-category-set').click()
  expect(edit).to_have_text('Category: RECEPCIÓN')
  page.get_by_role('button',name='Browse records').click()
  page.locator('#rl-index-category').select_option('c:RECEPCIÓN')
  assert page.locator('#rl-index-list li').count()==2
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors
  page.close()
  print(width,'case and composed accent handled, real accent preserved, legacy collisions not auto-merged')
