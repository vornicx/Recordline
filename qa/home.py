"""Homepage: verify the editorial routes and one real review/export."""
import json, os, re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,360,412,768,1024,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/')
  expect(page.get_by_role('heading',level=1)).to_be_visible()
  expect(page.get_by_role('link',name='Prepare a dataset')).to_be_visible()
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.get_by_role('link',name=re.compile('Try the demo')).click()
  assert page.url.endswith('#record')
  work=page.locator('#record')
  work.get_by_role('link',name='Mask',exact=True).click()
  expect(work.locator('.rx-result pre')).to_contain_text('[REF_1]')
  with page.expect_download() as e:work.get_by_role('link',name=re.compile('Download JSONL')).click()
  pairs=[json.loads(line) for line in Path(e.value.path()).read_bytes().splitlines()]
  assert pairs and all([m['role'] for m in r['messages']]==['user','assistant'] for r in pairs)
  for title,route in [('I have files','/tools/prepare/#app'),('I need data','/tools/find-data/'),('I need examples','/tools/create-data/')]:
   page.goto(base+'/')
   page.get_by_role('link',name=re.compile(title)).click()
   assert page.url==base+route,(title,page.url)
  assert not errors,errors
  page.close()
  print(width,'home routes, demo decision and JSONL export pass')
