"""Public fictional sample: real download → local import → map → review → export."""
import csv, io, json, os
from urllib.parse import parse_qs, urlparse
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
ADDR='help@fictional-library.example'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/pilot/')
  address=urlparse(page.get_by_role('link',name='Request a pilot').get_attribute('href'))
  fields=parse_qs(address.query,strict_parsing=True)
  assert address.scheme=='mailto' and address.path=='vornicx@gmail.com'
  assert fields=={'subject':['Recordline pilot request'],'body':[
   'Hi Recordline team,\r\n\r\nI’d like to try the free team pilot.\r\n\r\nTeam and role: \r\nWhat we’re preparing: \r\nTimes that work for me (with time zone): \r\n\r\nThanks!'
  ]}
  page.screenshot(path='/tmp/recordline-pilot-v88-'+str(width)+'.png')
  expect(page.get_by_text('please don’t attach files',exact=False)).to_be_visible()
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  with page.expect_download() as e:page.get_by_role('link',name='Download the fictional CSV').click()
  name=e.value.suggested_filename;data=Path(e.value.path()).read_bytes()
  assert name=='recordline-pilot-library.csv' and len(list(csv.DictReader(io.StringIO(data.decode()))))==6
  page.get_by_role('link',name='Open Dataset Prep',exact=True).click()
  assert page.url.endswith('#guided-files')
  expect(page.get_by_role('heading',name='Add your records.')).to_be_visible()
  expect(page.locator('#rl-panel')).to_contain_text('Your files stay on this device.')
  expect(page.locator('body > aside')).to_have_count(0)
  with page.expect_file_chooser() as picker:
   page.get_by_role('button',name='Choose files',exact=True).click()
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  picker.value.set_files({'name':name,'mimeType':'text/csv','buffer':data})
  panel=page.locator('#rl-panel')
  expected_next=page.get_by_role('region',name='Next step for imported files')
  expect(expected_next).to_contain_text('Match questions and answers')
  expected_next.get_by_role('button').click()
  page.locator('#rl-map-user').select_option('0')
  page.locator('#rl-map-assistant').select_option('1')
  page.locator('#rl-map-submit').click()
  expect(expected_next).to_contain_text('Review 2 flagged examples')
  expect(panel.locator('[data-action="train"]')).to_have_count(0)
  expected_next.get_by_role('button',name='Review flagged',exact=True).click()
  for _ in range(2):panel.get_by_role('button',name='Leave out',exact=True).click()
  expect(panel).to_contain_text('No decisions pending')
  page.get_by_role('button',name='Prepare files →',exact=True).click()
  expect(panel.get_by_role('button',name='Continue with these files')).to_be_disabled()
  expect(panel.locator('.primary')).to_have_text('Download train.jsonl')
  with page.expect_download() as e:panel.get_by_role('button',name='Download train.jsonl',exact=True).click()
  out=Path(e.value.path()).read_text()
  assert e.value.suggested_filename=='train.jsonl'
  assert ADDR not in out and '[EMAIL_1]' in out
  pairs=[json.loads(line)['messages'] for line in out.splitlines()]
  assert [p[0]['content'] for p in pairs]==['How do I return a library book?','Can I renew a book?','Where is the reading room?','How do I reset my PIN?']
  panel.get_by_text('Other downloads and decision log',exact=True).click()
  with page.expect_download() as e:panel.locator('[data-action="audit-csv"]').click()
  audit=list(csv.DictReader(io.StringIO(Path(e.value.path()).read_text(encoding='utf-8-sig'))))
  assert len([r for r in audit if r['decision']=='exclude'])==2
  assert not net and not errors,(net,errors)
  page.close()
  print(width,'pilot link, six synthetic source rows, two blocked until resolved, four exact retained, email masked, two logged exclusions')
