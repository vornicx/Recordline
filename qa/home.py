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
  assert page.locator('.hl-actions').bounding_box()['y'] < 680
  assert page.request.get(base+'/demo/train.jsonl').status==409
  page.get_by_role('link',name=re.compile('Try the demo')).click()
  assert page.url.endswith('#record')
  work=page.locator('#record')
  expect(work.get_by_text('alex@example.test',exact=True)).to_be_visible()
  expect(work.get_by_text('[EMAIL_1]',exact=True)).to_be_visible()
  expect(work.get_by_role('link',name=re.compile('Download JSONL'))).to_have_count(0)
  assert work.get_by_role('link',name='Mask',exact=True).bounding_box()['height'] >= 44
  work.get_by_role('link',name='Mask',exact=True).click()
  work.get_by_text('See the training example',exact=True).click()
  expect(work.locator('.rx-result pre')).to_contain_text('[REF_1]')
  with page.expect_download() as e:work.get_by_role('link',name=re.compile('Download JSONL')).click()
  pairs=[json.loads(line) for line in Path(e.value.path()).read_bytes().splitlines()]
  assert pairs and all([m['role'] for m in r['messages']]==['user','assistant'] for r in pairs)
  raw=json.dumps(pairs)
  assert '[EMAIL_1]' in raw and 'alex@example.test' not in raw and '609.711.206' not in raw
  work.get_by_role('link',name='Remove',exact=True).click()
  expect(work.get_by_text('Omit the reference from the example.')).to_be_visible()
  work.get_by_role('link',name=re.compile('Reset')).click()
  expect(work.get_by_text('Waiting for review',exact=True)).to_be_visible()
  for title,route in [('I have files','/tools/prepare/#guided-files'),('I need data','/tools/find-data/'),('I need examples','/tools/create-data/')]:
   page.goto(base+'/')
   page.get_by_role('link',name=re.compile(title)).click()
   assert page.url==base+route,(title,page.url)
  assert not errors,errors
  page.close()
  print(width,'home routes, demo decision and JSONL export pass')
