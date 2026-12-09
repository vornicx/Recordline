"""One guided route for sample and custom fictional training; no network during preparation."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nIs the fictional gallery open?,\nWhere can I see the blue vase?,In the front hall.\nWhere is the map?,At the visitor desk.\n'
def make_eval(*pairs):
 return ('\n'.join(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}) for q,a in pairs)+'\n').encode()
BAD=make_eval(('WHERE is the map?', 'At the visitor desk.'),('Where is the clay jar?','In the yellow room.'))
GOOD=make_eval(('Where is the clay jar?','In the yellow room.'),('What color is the bird model?','Green.'))
def download(p,loc):
 with p.expect_download() as e:loc.click()
 return e.value.suggested_filename,Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width,height in ((320,700),(412,780),(1440,900)):
  p=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  p.set_default_timeout(5000);p.goto(BASE+'/')
  p.get_by_role('link',name='Prepare a dataset',exact=False).first.click()
  expect(p.get_by_role('heading',name='Start with examples.')).to_be_visible()
  expect(p.get_by_role('heading',name='I have data')).to_be_visible()
  expect(p.get_by_role('heading',name='I need data')).to_be_visible()
  expect(p.get_by_role('link',name='Find datasets')).to_have_attribute('href','/tools/find-data/')
  p.get_by_role('button',name='Write examples',exact=True).click()
  expect(p.get_by_role('dialog',name='Build your dataset')).to_be_visible()
  p.get_by_role('dialog',name='Build your dataset').get_by_role('button',name='Close',exact=True).click()
  nav=p.get_by_role('navigation',name='Guided project steps');expect(nav).to_be_visible()
  net=[];err=[];p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:err.append(str(e)))
  p.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  p.get_by_role('button',name='Review flagged',exact=True).click()
  expect(p.get_by_role('heading',name='Answer missing')).to_be_visible()
  p.locator('[data-action="exclude"]').click()
  p.get_by_role('button',name='Prepare files',exact=False).last.click()
  expect(p.get_by_role('heading',name='Get your files ready.')).to_be_visible()
  cont=p.get_by_role('button',name='Continue with these files');expect(cont).to_be_disabled()
  expect(p.get_by_text('Download the training file first.',exact=True)).to_be_visible()
  assert p.locator('#rl-panel .primary').all_text_contents()==['Download train.jsonl']
  def load_eval(blob):
   with p.expect_file_chooser() as picker:p.get_by_role('button',name='Choose evaluation file',exact=True).click()
   picker.value.set_files({'name':'evaluation.jsonl','mimeType':'application/x-ndjson','buffer':blob})
  load_eval(BAD)
  expect(p.get_by_role('alert')).to_contain_text('A question appears in both sets')
  expect(cont).to_be_disabled()
  load_eval(GOOD)
  expect(p.get_by_text('evaluation.jsonl · 2 examples',exact=True)).to_be_visible()
  expect(cont).to_be_disabled()
  name,blob=download(p,p.get_by_role('button',name='Download train.jsonl',exact=True))
  assert name=='train.jsonl' and [json.loads(line)['messages'][0]['content'] for line in blob.splitlines()]==['Where can I see the blue vase?','Where is the map?']
  expect(cont).to_be_enabled()
  expect(cont).to_be_focused()
  cont.click()
  expect(p.get_by_role('heading',name='Train and try your model.')).to_be_visible()
  expect(p.locator('#rl-panel')).to_contain_text('In step 2, select your two files')
  expect(nav.locator('[aria-current="step"]')).to_contain_text('Train & test')
  assert not net and not err
  name,notebook=download(p,p.get_by_role('link',name='Download notebook',exact=True))
  assert name=='Recordline-Train-Your-Files.ipynb' and 'USE_SAMPLE = False' in notebook.decode() and json.loads(notebook)['nbformat']==4
  p.get_by_role('button',name='Back to files',exact=True).click()
  p.get_by_role('button',name='Start training practice',exact=True).click()
  expect(p.locator('#rl-panel')).to_contain_text('There is nothing to upload')
  name,sample=download(p,p.get_by_role('link',name='Download notebook',exact=True))
  assert name=='Recordline-First-Training.ipynb' and 'USE_SAMPLE = True' in sample.decode()
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not err
  p.close()
  print(width,'home to guided journey, real review, separate eval gate, exact export and reusable notebook')
