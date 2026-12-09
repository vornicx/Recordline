"""Loose material remains local, reviewable and provenance-linked."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
MIX='''## Where do I collect my library card?

At the front desk, beside the map stand.

Pregunta: ¿Puedo renovar un libro?
Respuesta: Sí, usa la opción Renovar en tu cuenta.

Unassigned note: the printed poster still contains last month's schedule.

When does the gallery close?'''
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  panel=page.locator('#rl-panel')
  def raw(text):
   panel.get_by_role('button',name='Paste raw text',exact=True).click()
   field=page.locator('#rl-collect-raw');expect(field).to_be_visible()
   if len(text)>10000:field.evaluate('(e,s)=>{e.value=s;}',text)
   else:field.fill(text)
   page.locator('#rl-source-kind').select_option('synthetic')
   page.locator('#rl-source-ref').fill('Invented library guide')
  raw(MIX);page.locator('#rl-collect-submit').click()
  expect(page.locator('#rl-collect-alert')).to_contain_text('Confirm that you can use')
  page.locator('#rl-source-rights').check();page.locator('#rl-collect-submit').click()
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  expect(panel).to_contain_text('4 decisions pending')
  page.locator('[data-step="2"]').click()
  expect(panel).to_contain_text('Check it against the original')
  expect(panel).to_contain_text('Where do I collect my library card?')
  panel.locator('[data-action="keep"]').click()
  expect(panel).to_contain_text('¿Puedo renovar un libro?')
  panel.locator('[data-action="keep"]').click()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.get_by_text('Show original record',exact=True).click()
  expect(panel.locator('pre').first).to_contain_text('Unassigned note')
  panel.locator('[data-action="exclude"]').click()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.locator('[data-action="edit"]').click()
  page.locator('#rl-edit-user').fill('When does the gallery close?')
  page.locator('#rl-edit-assistant').fill('Check the fictional gallery schedule.')
  panel.locator('[data-action="save"]').click()
  page.locator('[data-step="3"]').click()
  with page.expect_download() as e:panel.locator('[data-action="train"]').click()
  data=Path(e.value.path()).read_text()
  assert 'Unassigned note' not in data and 'Invented library guide' not in data
  out=[[m['content'] for m in r['messages']] for r in map(json.loads,data.splitlines())]
  assert out==[['Where do I collect my library card?','At the front desk, beside the map stand.'],['¿Puedo renovar un libro?','Sí, usa la opción Renovar en tu cuenta.'],['When does the gallery close?','Check the fictional gallery schedule.']],out
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors
  if width==1440:
   page.locator('[data-step="0"]').click()
   raw('\n\n'.join('Fictional fragment '+str(i) for i in range(1001)))
   page.locator('#rl-source-rights').check();page.locator('#rl-collect-submit').click()
   expect(page.locator('#rl-collect-alert')).to_contain_text('1,000 text blocks')
   page.locator('#rl-collect-raw').evaluate('(e,s)=>{e.value=s;}','\n\n'.join('Fictional fragment '+str(i) for i in range(1000)))
   page.locator('#rl-collect-submit').click()
   page.locator('[data-step="3"]').click()
   expect(panel).to_contain_text('1,000 decisions pending')
   expect(panel.locator('[data-action="train"]')).to_be_disabled()
  page.close()
  print(width,'validated pairs only, unknown text left out, exact review/export, source permission and no network')
