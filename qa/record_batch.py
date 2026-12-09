"""Category batches span pages without changing already labeled or unselected rows."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
data='question,answer\n'+''.join(f'Which fictional item is color {i:02d}?,The colored display.\n' for i in range(1,14))+'Is the fictional shop open?,\n'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(6000);page.goto(base+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda r:errors.append(str(r)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':'assorted.csv','mimeType':'text/csv','buffer':data.encode()})
  panel=page.locator('#rl-panel');expect(panel).to_contain_text('14 records found')
  page.locator('[data-step="1"]').click()
  panel.locator('[data-action="record-category"]').click()
  page.locator('#rl-category-name').fill('Already labeled');page.locator('#rl-category-set').click()
  panel.get_by_role('button',name='Browse records').click()
  d=page.locator('#rl-index');toggle=d.locator('#rl-index-select');apply=d.locator('#rl-index-apply')
  rows=d.locator('#rl-index-list button');select_page=d.locator('#rl-index-select-page')
  toggle.click();expect(rows.nth(0)).to_be_disabled()
  select_page.click();expect(apply).to_have_text('Set category · 11')
  select_page.click();expect(apply).to_be_disabled()
  rows.nth(1).click();expect(apply).to_have_text('Set category · 1')
  d.locator('#rl-index-next').click();expect(apply).to_have_text('Set category · 1')
  select_page.click();expect(apply).to_have_text('Set category · 3')
  select_page.click();expect(apply).to_have_text('Set category · 1')
  rows.nth(0).click();expect(apply).to_have_text('Set category · 2')
  d.locator('#rl-index-prev').click();expect(rows.nth(1)).to_have_attribute('aria-pressed','true')
  d.locator('#rl-index-query').fill('color');expect(apply).to_be_disabled()
  rows.nth(1).click();d.locator('#rl-index-next').click();rows.nth(0).click()
  expect(apply).to_have_text('Set category · 2')
  apply.click();editor=page.get_by_role('dialog',name='Group 2 selected records');expect(editor).to_be_visible()
  editor.get_by_role('button',name='Cancel',exact=True).click();expect(apply).to_have_text('Set category · 2')
  apply.click();page.locator('#rl-category-name').fill('Display items');page.locator('#rl-category-set').click()
  expect(editor).not_to_be_visible();expect(toggle).to_have_text('Select records')
  d.locator('#rl-index-category').select_option('c:Display items');expect(rows).to_have_count(2)
  expect(rows.nth(0)).to_contain_text('color 02');expect(rows.nth(1)).to_contain_text('color 13')
  d.locator('#rl-index-category').select_option('c:Already labeled');expect(rows).to_have_count(1)
  d.locator('#rl-index-close').click()
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  page.once('dialog',lambda msg:msg.accept())
  with page.expect_download() as e:page.locator('#rl-save').click()
  file=json.loads(Path(e.value.path()).read_bytes())['files'][0]['records']
  assert [r.get('category') for r in file]==['Already labeled','Display items']+[None]*10+['Display items',None]
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors,(net,errors)
  page.close()
  print(width,'multipage category, per-page toggle, filter reset, cancellation, protected existing categories and export gate')
