"""Public sample stays separate and carries reviewed chats into the actual notebook."""
import base64, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
OWN=b'question,answer\nIs my own collection open?,Only on Fridays.\nWhat is my library code?,Use the entry card.\n'
def pack(page):
 with page.expect_download() as e:page.get_by_role('button',name='Download notebook',exact=True).click()
 output=Path(e.value.path()).read_bytes()
 nb=json.loads(output)
 raw=next(l for c in nb['cells'] if c['cell_type']=='code' for l in c['source'] if l.startswith('EMBEDDED_JSONL = '))
 return output,{k:list(map(json.loads,base64.b64decode(v,validate=True).splitlines())) for k,v in json.loads(raw.split('=',1)[1]).items()}
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width,height in ((320,700),(412,780),(1440,900)):
  p=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  p.set_default_timeout(5000);p.goto(BASE+'/')
  p.get_by_role('link',name='Mask',exact=True).click()
  p.get_by_role('link',name='Try the guided sample').click()
  expect(p.get_by_role('navigation',name='Guided project steps')).to_be_visible()
  expect(p.get_by_role('heading',name='Possible personal information')).to_be_visible()
  expect(p.get_by_role('button',name='Keep',exact=True)).to_be_disabled()
  net=[];err=[];p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:err.append(str(e)))
  p.context.set_offline(True)
  p.get_by_role('button',name='Leave out',exact=True).click()
  p.get_by_role('button',name='Prepare files →',exact=True).click()
  expect(p.get_by_text('Sample test set · 2 examples',exact=True)).to_be_visible()
  p.get_by_role('button',name='Continue with these files').click()
  nb,sets=pack(p)
  assert len(sets['train'])==3 and len(sets['evaluation'])==2
  combined=json.dumps(sets)
  assert '[EMAIL_1]' in combined and '609.711.206' not in combined and 'alex@example.test' not in combined and 'shipping address' in combined
  if width==412 and os.environ.get('RECORDLINE_QA_NOTEBOOK'):Path(os.environ['RECORDLINE_QA_NOTEBOOK']).write_bytes(nb)
  report=os.environ.get('RECORDLINE_QA_REAL_REPORT')
  if report:
   with p.expect_file_chooser() as picker:p.get_by_role('button',name='Open training report').click()
   picker.value.set_files(report)
   expect(p.get_by_text('REPORT MATCHES THIS DATASET',exact=True)).to_be_visible()
  p.get_by_role('button',name='01 Start').click()
  expect(p.get_by_role('heading',name='Fictional support tickets')).to_be_visible()
  p.locator('#rl-files').set_input_files({'name':'own.csv','mimeType':'text/csv','buffer':OWN})
  expect(p.locator('#rl-announce')).to_contain_text('practice batch stays separate')
  assert not net and not err
  p.close()
  q=br.new_page(viewport={'width':width,'height':height});q.goto(BASE+'/tools/prepare/#guided')
  q.locator('#rl-files').set_input_files({'name':'own.csv','mimeType':'text/csv','buffer':OWN})
  expect(q.get_by_text('own.csv',exact=True)).to_be_visible()
  q.evaluate("location.hash='#guided-example'")
  expect(q.locator('#rl-announce')).to_contain_text('current project is unchanged')
  expect(q.get_by_text('own.csv',exact=True)).to_be_visible()
  expect(q.get_by_text('practice-support.csv',exact=True)).to_have_count(0)
  assert q.evaluate('document.documentElement.scrollWidth <= innerWidth')
  q.close()
  print(width,'cover to fictional batch with independent held-out questions, packed and isolated')
