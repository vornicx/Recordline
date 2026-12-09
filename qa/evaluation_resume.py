"""One guided route for sample and custom fictional training; no network during preparation."""
import base64, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nIs the fictional gallery open?,\nWhere can I see the blue vase?,In the front hall.\nWhere is the map?,At the visitor desk.\n'
def make_eval(*pairs):
 return ('\n'.join(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}) for q,a in pairs)+'\n').encode()
BAD=make_eval(('WHERE is the map?', 'At the visitor desk.'),('Where is the clay jar?','In the yellow room.'))
GOOD=make_eval(('Where is the clay jar?','In the yellow room.'),('Quel est le nom du musée ?','Musée « L’Étoile ».'))
GOOD_WITH_META=('\n'.join(json.dumps({**json.loads(line),'annotation':'This metadata must not be packed.'}) for line in GOOD.splitlines())+'\n').encode()
BAD_CONTACT=make_eval(('Where is the clay jar?','Email visitor@example.test.'),('Quel est le nom du musée ?','Musée « L’Étoile ».'))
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
  expect(p.get_by_text('Add a separate test set to unlock this step.',exact=True)).to_be_visible()
  assert p.locator('#rl-panel .primary').all_text_contents()==['Write test examples']
  def load_eval(blob):
   with p.expect_file_chooser() as picker:p.get_by_role('button',name='Choose evaluation file',exact=True).click()
   picker.value.set_files({'name':'evaluation.jsonl','mimeType':'application/x-ndjson','buffer':blob})
  load_eval(BAD)
  expect(p.get_by_role('alert')).to_contain_text('A question appears in both sets')
  expect(cont).to_be_disabled()
  load_eval(BAD_CONTACT)
  expect(p.get_by_role('alert')).to_contain_text('Remove possible contact information')
  expect(cont).to_be_disabled()
  load_eval(GOOD_WITH_META)
  expect(p.get_by_text('evaluation.jsonl · 2 examples',exact=True)).to_be_visible()
  expect(cont).to_be_enabled()
  expect(cont).to_be_focused()
  cont.click()
  expect(p.get_by_role('heading',name='Train and try your model.')).to_be_visible()
  expect(p.locator('#rl-panel')).to_contain_text('Uploading the notebook sends those examples to Google.')
  expect(nav.locator('[aria-current="step"]')).to_contain_text('Train & test')
  name,notebook=download(p,p.get_by_role('button',name='Download notebook',exact=True))
  assert name=='Recordline-Train-Your-Examples.ipynb' and b'USE_SAMPLE = False' in notebook
  nb=json.loads(notebook)
  packed=next(l for c in nb['cells'] if c['cell_type']=='code' for l in c['source'] if l.startswith('EMBEDDED_JSONL = '))
  sets={k:list(map(json.loads,base64.b64decode(v,validate=True).splitlines())) for k,v in json.loads(packed.split('=',1)[1]).items()}
  assert [r['messages'][0]['content'] for r in sets['train']]==['Where can I see the blue vase?','Where is the map?']
  assert sets['evaluation']==list(map(json.loads,GOOD.splitlines()))
  assert not net and not err
  if width==412 and os.environ.get('RECORDLINE_QA_NOTEBOOK'):Path(os.environ['RECORDLINE_QA_NOTEBOOK']).write_bytes(notebook)
  p.get_by_role('button',name='Back to files',exact=True).click()
  p.get_by_text('Download data files and decision log',exact=True).click()
  name,blob=download(p,p.get_by_role('button',name='Download train.jsonl',exact=True))
  assert name=='train.jsonl' and list(map(json.loads,blob.splitlines()))==sets['train']
  seen=[]
  p.once('dialog',lambda d:(seen.append(d.message),d.accept()))
  project=json.loads(download(p,p.locator('#rl-save'))[1])
  assert 'evaluation' in project, 'Saved project silently omitted both test examples'
  assert 'test examples' in seen[0]
  assert not p.evaluate("() => !window.dispatchEvent(new Event('beforeunload',{cancelable:true}))")
  other=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  other.goto(BASE+'/tools/prepare/#guided-files')
  outreq=[];other.on('request',lambda r:outreq.append(r.url));other.context.set_offline(True)
  other.on('dialog',lambda d:d.accept())
  def restore(value):
   other.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
   expect(other.locator('#rl-announce')).to_contain_text('Project restored')
   other.get_by_role('button',name='Prepare files',exact=False).first.click()
  restore(project)
  expect(other.get_by_text('evaluation.jsonl · 2 examples',exact=True)).to_be_visible()
  other.get_by_role('button',name='Continue with these files').click()
  _,again=download(other,other.get_by_role('button',name='Download notebook',exact=True))
  assert again==notebook
  other.get_by_role('button',name='Back to files').click()
  old={k:v for k,v in project.items() if k!='evaluation'}
  restore(old)
  expect(other.get_by_role('button',name='Continue with these files')).to_be_disabled()
  project['evaluation']['rows']=list(map(json.loads,BAD.splitlines()))
  restore(project)
  expect(other.get_by_role('button',name='Continue with these files')).to_be_disabled()
  expect(other.get_by_role('alert')).to_contain_text('A question appears in both sets')
  project['evaluation']['rows']=list(map(json.loads,BAD_CONTACT.splitlines()))
  restore(project)
  expect(other.get_by_role('button',name='Continue with these files')).to_be_disabled()
  expect(other.get_by_role('alert')).to_contain_text('Remove possible contact information')
  assert not outreq and not net and not err
  other.close();p.close()
  print(width,'reopened private project with exact same notebook; legacy opens; overlap rejected; no network',flush=True)
