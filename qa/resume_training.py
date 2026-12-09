"""Fresh-tab recovery using actual notebook bytes and an actual CPU run report."""
import base64,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=os.environ['RECORDLINE_QA_URL']
NB=Path(os.environ['RECORDLINE_QA_RESUME_NOTEBOOK']).read_bytes()
REAL=Path(os.environ['RECORDLINE_QA_RESUME_REPORT']).read_bytes()
wrong_doc=json.loads(NB); report=json.loads(REAL)
for cell in wrong_doc['cells']:
 for i,line in enumerate(cell.get('source',[])):
  if line.startswith('EMBEDDED_JSONL = '):
   data=json.loads(line.split('=',1)[1])
   b=base64.b64decode(data['train'],validate=True)
   rows=[json.loads(line) for line in b.splitlines()]
   rows[0]['messages'][1]['content']+=' Fictional variation.'
   data['train']=base64.b64encode(('\n'.join(map(json.dumps,rows))+'\n').encode()).decode()
   cell['source'][i]='EMBEDDED_JSONL = '+json.dumps(data)+'\n'
WRONG=json.dumps(wrong_doc).encode()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500)
  page.set_default_timeout(5000)
  page.goto(ROOT+'/tools/prepare/#guided-files')
  page.get_by_role('link',name='Resume a training run',exact=True).click()
  expect(page.get_by_role('heading',name='Resume a training run.')).to_be_visible()
  assert page.url==ROOT+'/training/resume/'
  requests=[];errors=[];page.on('request',lambda r:requests.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  button=page.get_by_role('button',name='Compare results')
  assert button.is_disabled()
  def choose(label, contents, name):
   page.get_by_label(label).set_input_files({'name':name,'mimeType':'application/json','buffer':contents})
  choose('Training report',REAL,'report.json')
  choose('Recordline notebook',WRONG,'wrong.ipynb')
  button.click();expect(page.get_by_role('status')).to_contain_text('different training or test data')
  expect(page.locator('#result')).to_be_hidden()
  choose('Recordline notebook',NB,'recordline.ipynb')
  button.click();expect(page.locator('#result')).to_be_visible()
  expect(page.locator('#result')).to_be_focused()
  expect(page.locator('#base')).to_have_text(f"{report['base_exact']} / {report['held_out_examples']}")
  expect(page.locator('#adapted')).to_have_text(f"{report['adapted_exact']} / {report['held_out_examples']}")
  page.get_by_text('Try the downloaded model on this computer').click()
  expect(page.get_by_text('python run_local.py',exact=False)).to_be_visible()
  choose('Training report',b'{"reload_parity":true}','invalid.json')
  expect(page.locator('#result')).to_be_hidden()
  button.click();expect(page.get_by_role('status')).to_contain_text('missing valid scores')
  choose('Training report',REAL,'report.json')
  choose('Recordline notebook',b'{"cells":[]}','unpacked.ipynb')
  button.click();expect(page.get_by_role('status')).to_contain_text('both datasets inside')
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not requests and not errors
  page.close()
  print(width,'real v107 sample report matched fresh tab; same count different train rejected; offline, no script execution')
