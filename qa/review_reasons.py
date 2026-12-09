"""Guided review explains what to do without forcing optional technical forms."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
CSV=b'question,answer\nIs the fictional gallery open?,\nCan I see the bronze map?,Yes. Visit the blue gallery.\nCan I see the bronze map?,Yes. Visit the blue gallery.\nIs customer number 612345678 available?,Ask the sample desk.\n'
BASE=os.environ['RECORDLINE_QA_URL']
def take(page,action):
 with page.expect_download() as e:page.locator(f'[data-action="{action}"]').click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  network=[];errors=[];page.on('request',lambda r:network.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  page.locator('[data-step="2"]').click()
  panel=page.locator('#rl-panel');reason=panel.get_by_role('region',name='Why this needs a decision')
  expect(reason.get_by_role('heading',name='Answer missing')).to_be_visible()
  expect(panel.get_by_text('3 decisions remaining',exact=True)).to_be_visible()
  note=page.locator('#rl-note');expect(note).to_be_hidden()
  assert panel.locator('[data-action="edit"]').bounding_box()['y'] < panel.get_by_text('Add a note (optional)',exact=True).bounding_box()['y']
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.get_by_text('Add a note (optional)',exact=True).click()
  note.fill('Confirmed the fictional opening policy.')
  page.get_by_role('button',name='Technical view').click();expect(note).to_have_value('Confirmed the fictional opening policy.')
  page.get_by_role('button',name='Guided view').click();expect(note).to_be_visible()
  panel.locator('[data-action="edit"]').click()
  page.locator('#rl-edit-assistant').fill('It opens at ten.')
  panel.locator('[data-action="save"]').click()
  expect(reason.get_by_role('heading',name='Possible duplicate')).to_be_visible()
  expect(note).to_be_hidden()
  panel.get_by_text('Compare with earlier example #2',exact=True).click()
  expect(panel.get_by_text('Yes. Visit the blue gallery.',exact=True).last).to_be_visible()
  panel.locator('[data-action="exclude"]').click()
  expect(reason.get_by_role('heading',name='Possible personal information')).to_be_visible()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  expect(panel.get_by_text('1 decision remaining',exact=True)).to_be_visible()
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  panel.get_by_role('button',name='Return to review').click()
  panel.locator('[data-action="exclude"]').click()
  expect(panel.get_by_role('heading',name='Review complete')).to_be_visible()
  panel.locator('[data-action="to-3"]').click()
  rows=[json.loads(line)['messages'] for line in take(page,'train').splitlines()]
  assert [r[1]['content'] for r in rows]==['It opens at ten.','Yes. Visit the blue gallery.']
  panel.get_by_text('More formats and technical options',exact=True).click()
  audit=json.loads(take(page,'audit-json'))
  assert audit[0]['note']=='Confirmed the fictional opening policy.'
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not network and not errors,(network,errors)
  page.close()
  print(width,'clear missing/duplicate/privacy reasons; optional notes; preserved export guard and audit; zero requests')
