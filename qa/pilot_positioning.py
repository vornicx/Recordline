"""Public pilot is usable and free; no buy or contact control without a route."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(base+'/')
  expect(page.locator('main')).not_to_contain_text('FICTIONAL DATA ONLY · EXPERIMENTAL TOOLS')
  page.get_by_role('link',name='Try the demo').click()
  demo=page.locator('#record')
  for action,value in [('Mask','[REF_1]'),('Keep','609.711.206'),('Remove','')]:
   demo.get_by_role('link',name=action,exact=True).click()
   with page.expect_download() as e:demo.get_by_role('link',name='Download JSONL').click()
   pair=json.loads(Path(e.value.path()).read_bytes())['messages']
   prompt='Can I change my shipping address? Contact: [EMAIL_1].'+(' Reference: '+value+'.' if value else '')
   assert pair==[{'role':'user','content':prompt},{'role':'assistant','content':'Contact us before the order ships.'}]
   expect(demo.locator('pre')).not_to_contain_text('Referencia:')
  page.get_by_role('link',name='Free pilot',exact=True).click()
  expect(page.locator('main')).to_contain_text('€0')
  expect(page.locator('main')).to_contain_text('research managers evaluating their team’s data workflow')
  expect(page.locator('main')).to_contain_text('Team pricing is not set.')
  expect(page.locator('main')).to_contain_text('Fictional data only.')
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.screenshot(path='/tmp/recordline-pilot-'+str(width)+'.png')
  page.get_by_role('link',name='Start the pilot exercise with a preloaded batch').click()
  page.get_by_role('link',name='Open the practice batch').click()
  expect(page.locator('#workbench')).to_contain_text('Make choices')
  page.locator('[data-step="0"]').click()
  expect(page.locator('#rl-import-privacy')).to_contain_text('For this pilot, use sample or other fictional records.')
  page.close()
  print(width,'English Mask/Keep/Remove and downloads, free pilot route through practice, fictional-use disclaimer and viewport verified')
