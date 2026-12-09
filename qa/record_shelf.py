"""Classification totals cover the filtered dataset, not just the visible page."""
import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
data='question,answer\n'+''.join(f'Which fictional item is color {i:02d}?,The colored display.\n' for i in range(1,14))+'Is the fictional shop open?,\n'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500)
  page.goto(base+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda r:errors.append(str(r)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':'assorted.csv','mimeType':'text/csv','buffer':data.encode()})
  p=page.locator('#rl-panel');expect(p).to_contain_text('14 records found')
  page.locator('[data-step="1"]').click()
  p.locator('[data-action="record-category"]').click()
  page.locator('#rl-category-name').fill('Display items');page.locator('#rl-category-set').click()
  p.locator('[data-action="browse-records"]').click()
  d=page.get_by_role('dialog',name='Record library')
  rows=d.locator('#rl-index-list button')
  tile=lambda name:d.locator('[data-category-view="'+name+'"]')
  counts=lambda:[tile(k).locator('strong').inner_text() for k in ('all','untagged','grouped')]
  assert counts()==['14','13','1']
  page.keyboard.press('Tab');page.keyboard.press('Shift+Tab')
  tile('untagged').focus();page.keyboard.press('Enter')
  expect(tile('untagged')).to_have_attribute('aria-pressed','true')
  expect(d.locator('#rl-index-total')).to_have_text('1–12 of 13')
  d.locator('#rl-index-next').click();expect(rows).to_have_count(1)
  tile('grouped').click();expect(rows).to_have_count(1);expect(rows.first).to_contain_text('color 01')
  d.locator('#rl-index-filter').select_option('pending')
  assert counts()==['1','1','0'];expect(rows).to_have_count(0)
  tile('untagged').click();expect(rows.first).to_contain_text('fictional shop')
  d.locator('#rl-index-query').fill('not found');assert counts()==['0','0','0'];expect(rows).to_have_count(0)
  d.locator('#rl-index-query').fill('');d.locator('#rl-index-filter').select_option('all')
  d.locator('#rl-index-category').select_option('c:Display items');expect(rows).to_have_count(1)
  expect(tile('grouped')).to_have_attribute('aria-pressed','true')
  assert d.evaluate('e=>e.scrollWidth<=e.clientWidth') and not net and not errors
  page.screenshot(path='/tmp/recordline-v83-'+str(width)+'.png')
  page.close()
  print(width,'classification counts, pagination, keyboard, filters, CSS and zero requests verified')
