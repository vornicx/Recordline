"""Reopen a report against exact browser-packed datasets; no network or new model run."""
import base64, hashlib, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nWhere is the map?,At the visitor desk.\nWhere is the blue vase?,In the front hall.\n'
def report(p,values):
 with p.expect_file_chooser() as picker:
  p.get_by_role('button',name='Open training report',exact=True).click()
 picker.value.set_files({'name':'report.json','mimeType':'application/json','buffer':json.dumps(values).encode()})
def fingerprint(v):return hashlib.sha256(base64.b64decode(v,validate=True)).hexdigest()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width,height in ((320,700),(412,780),(1440,900)):
  p=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  p.set_default_timeout(5000);p.goto(BASE+'/tools/prepare/#guided')
  sample=json.loads(p.request.get(BASE+'/training/recordline-first-training.ipynb').body())['metadata']['recordline_sample']
  errors=[];requests=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:requests.append(r.url))
  p.context.set_offline(True)
  p.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  p.get_by_role('region',name='Next step for imported files').get_by_role('button',name='Prepare files',exact=True).click()
  p.get_by_role('button',name='Write test examples',exact=True).click()
  for i,q,a in [(1,'Where is the tiny wooden boat?','Near the first window.'),(2,'What color is the bird?','Green.')]:
   p.get_by_label(f'Question {i}',exact=True).fill(q);p.get_by_label(f'Expected answer {i}',exact=True).fill(a)
  p.get_by_role('button',name='Save test examples',exact=True).click()
  p.get_by_role('button',name='Continue with these files').click()
  with p.expect_download() as e:p.get_by_role('button',name='Download notebook',exact=True).click()
  notebook=Path(e.value.path()).read_bytes()
  if width==412 and os.environ.get('RECORDLINE_QA_NOTEBOOK'):Path(os.environ['RECORDLINE_QA_NOTEBOOK']).write_bytes(notebook)
  raw=next(l for c in json.loads(notebook)['cells'] if c['cell_type']=='code' for l in c['source'] if l.startswith('EMBEDDED_JSONL = '))
  sets=json.loads(raw.split('=',1)[1])
  custom=dict(train_sha256=fingerprint(sets['train']),test_sha256=fingerprint(sets['evaluation']),train_examples=2,held_out_examples=2,base_exact=0,adapted_exact=0,export_safetensors_sha256='a'*64,reload_parity=True)
  report(p,{**custom,'test_sha256':'5'*64})
  expect(p.get_by_role('alert')).to_contain_text('different training or test set')
  report(p,{**custom,'adapted_exact':3});expect(p.get_by_role('alert')).to_contain_text('missing valid scores')
  real=os.environ.get('RECORDLINE_QA_REAL_REPORT')
  if real:
   report(p,json.loads(Path(real).read_bytes()))
   expect(p.get_by_text('REPORT MATCHES THIS DATASET',exact=True)).to_be_visible()
  report(p,custom);expect(p.get_by_text('Keep the base model for now.',exact=True)).to_be_visible()
  expect(p.locator('.rl-result-card')).to_be_focused()
  report(p,{**custom,'adapted_exact':1});expect(p.get_by_text('Test more examples before switching.',exact=True)).to_be_visible()
  p.get_by_role('button',name='Back to files').click()
  p.get_by_role('button',name='Start training practice').click()
  expect(p.locator('.rl-result-card')).to_have_count(0)
  report(p,custom);expect(p.get_by_role('alert')).to_contain_text('different training or test set')
  report(p,{**custom,**sample});expect(p.get_by_text('Keep the base model for now.',exact=True)).to_be_visible()
  assert not requests and not errors and p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(requests,errors)
  p.close()
  print(width,'hash-bound report; invalid counts, different data and mode switch; offline')
