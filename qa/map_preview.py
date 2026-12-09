"""First-time operator sees a misleading initial mapping before applying."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
NAME='museum-catalog.csv'
DATA=('field_a,field_b,field_c\n'
 'Where are the lockers?,Beyond the blue door.,Locker guidance\n'
 'When does the exhibit open?,,Opening hours\n'
 'What is the price?,an unexpected field,fictional extra,Cost\n'
 'Is the gallery open today?,The bronze gallery is open.,Gallery hours\n').encode()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(os.environ['RECORDLINE_QA_URL']+'/tools/prepare/#app')
  network=[];errors=[];page.on('request',lambda r:network.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':NAME,'mimeType':'text/csv','buffer':DATA})
  page.get_by_role('button',name='Map columns for '+NAME).click()
  d=page.get_by_role('dialog',name='Map columns')
  apply=d.get_by_role('button',name='Apply mapping')
  expect(apply).to_be_disabled()
  d.locator('#rl-map-user').select_option('0');d.locator('#rl-map-assistant').select_option('0');expect(apply).to_be_disabled()
  d.locator('#rl-map-assistant').select_option('2')
  expect(d.locator('#rl-map-samples li').first).to_contain_text('Locker guidance')
  d.locator('#rl-map-assistant').select_option('1')
  expect(d.locator('#rl-map-summary')).to_contain_text('First 3 of 4 records')
  rows=d.locator('#rl-map-samples li');expect(rows).to_have_count(3)
  expect(rows.nth(0)).to_contain_text('Beyond the blue door.')
  expect(rows.nth(1)).to_contain_text('Missing')
  expect(rows.nth(2)).to_have_text('Record 3 · Structure needs review')
  assert d.evaluate('e=>e.scrollWidth<=e.clientWidth')
  page.screenshot(path='/tmp/recordline-v84-'+str(width)+'.png')
  apply.click();expect(d).not_to_be_visible()
  panel=page.locator('#rl-panel');expect(panel).to_contain_text('4 records found')
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  page.locator('[data-step="2"]').click()
  for _ in range(2):
   expect(panel.locator('[data-action="keep"]')).to_be_disabled()
   panel.locator('[data-action="exclude"]').click()
  page.locator('[data-step="3"]').click()
  with page.expect_download() as e:panel.locator('[data-action="train"]').click()
  saved=[json.loads(line)['messages'] for line in Path(e.value.path()).read_bytes().splitlines()]
  assert [pair[1]['content'] for pair in saved]==['Beyond the blue door.','The bronze gallery is open.']
  assert not network and not errors,(network,errors)
  page.close()
  print(width,'mapping preview, structure warning, wrong mapping comparison, two blocked records, exact output; zero requests')
