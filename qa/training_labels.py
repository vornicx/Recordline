"""Non-destructive training category filters and access to unfinished labels."""
import json, os
from playwright.sync_api import sync_playwright,expect
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500)
  page.set_default_timeout(5000)
  page.goto(os.environ['RECORDLINE_QA_URL']+'/crear/')
  req=[];errors=[];page.on('request',lambda r:req.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  records=[{'q':q,'l':'','origin':'Fictional practice','suggestion':''} for q in ['Is this fictional refund available?', 'Did the imaginary parcel arrive?', 'How do I access the demo?']]
  draft={'schema':'recordline.draft.v1','task':'support-routing-es','records':records}
  page.locator('#backup-file').set_input_files({'name':'fictional.json','mimeType':'application/json','buffer':json.dumps(draft).encode()})
  page.locator('#backup-open').locator('..').locator('..').locator('summary').click()
  page.locator('#backup-open').click()
  n=page.locator('#examples > li').count()
  assert n>=2
  f=page.locator('#label-filter');summary=page.locator('#label-complete')
  expect(summary).to_have_text(f'0 of {n} labeled')
  expect(page.locator('#to-three')).to_be_disabled()
  f.select_option('billing');expect(page.locator('#label-empty')).to_be_visible()
  page.locator('#label-next').click();expect(f).to_have_value('pending')
  expect(page.locator('#category-0')).to_be_focused()
  page.locator('#category-0').select_option('billing')
  expect(page.locator('#category-0')).not_to_be_visible()
  expect(page.locator('#category-1')).to_be_focused()
  expect(summary).to_have_text(f'1 of {n} labeled')
  f.select_option('billing');expect(page.locator('#category-0')).to_have_value('billing')
  expect(page.locator('#examples li:visible')).to_have_count(1)
  expect(page.locator('#to-three')).to_be_disabled()
  f.select_option('all')
  for i in range(1,n):page.locator(f'#category-{i}').select_option('technical')
  expect(summary).to_have_text(f'{n} of {n} labeled')
  expect(page.locator('#label-next')).to_be_disabled();expect(page.locator('#to-three')).to_be_enabled()
  f.select_option('pending');expect(page.locator('#label-empty')).to_be_visible()
  expect(page.locator('#label-progress')).to_have_attribute('value',str(n))
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not req and not errors,(req,errors)
  page.close()
  print(width,'filter, exact counts, focus on next pending item, complete-label gate pass')
