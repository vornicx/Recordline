"""Find, filter and browse fictional records without changing the export."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
source='fictional-es.csv'
data='question,answer\n'+''.join(f'¿Dónde está la pieza azul {r:02d}?,En el expositor del fondo.\n' for r in range(1,14))+'¿Hay entradas gratis?,\n'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000)
  page.goto(os.environ['RECORDLINE_QA_URL']+'/tools/prepare/#app')
  requests=[];errors=[];page.on('request',lambda r:requests.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':source,'mimeType':'text/csv','buffer':data.encode()})
  panel=page.locator('#rl-panel'); expect(panel).to_contain_text('14 records found')
  panel.locator('[data-action="to-1"]').click()
  browse=panel.get_by_role('button',name='Browse records');browse.click()
  dialog=page.get_by_role('dialog',name='Record library')
  expect(dialog).to_be_visible();expect(dialog.locator('#rl-index-total')).to_have_text('1–12 of 14')
  if os.environ.get('RECORDLINE_QA_SCREENSHOTS'):page.screenshot(path=f'/tmp/recordline-index-{width}.png')
  dialog.get_by_role('button',name='Next',exact=True).click();expect(dialog.locator('#rl-index-total')).to_have_text('13–14 of 14')
  search=dialog.get_by_role('searchbox');search.fill('donde esta la pieza azul 13')
  expect(dialog.locator('#rl-index-total')).to_have_text('1–1 of 1')
  dialog.locator('ol button').click();expect(dialog).not_to_be_visible();expect(panel).to_contain_text('RECORD 13/14')
  browse.click();search.fill(source);dialog.get_by_label('Status').select_option('pending')
  expect(dialog.locator('ol button')).to_have_count(1)
  expect(dialog.locator('ol button')).to_contain_text('¿Hay entradas gratis?')
  dialog.get_by_label('Status').select_option('excluded')
  expect(dialog.locator('#rl-index-total')).to_have_text('No matching records')
  dialog.get_by_role('button',name='Close record list').focus();page.keyboard.press('Escape');expect(dialog).not_to_be_visible();expect(browse).to_be_focused()
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  page.locator('[data-step="2"]').click();panel.locator('[data-action="exclude"]').click();panel.locator('[data-action="to-3"]').click()
  with page.expect_download() as e:panel.locator('[data-action="train"]').click()
  rows=[json.loads(line) for line in Path(e.value.path()).read_bytes().splitlines()]
  assert len(rows)==13 and rows[0]['messages'][0]['content']=='¿Dónde está la pieza azul 01?'
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not requests and not errors,(requests,errors)
  page.close()
  print(width,'search, status filter, pagination, keyboard and export gate pass')
