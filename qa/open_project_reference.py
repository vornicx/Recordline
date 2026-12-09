"""Research persona: adopt public provenance without navigating or replacing a project."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def pick(p,q):
 row={'messages':[{'role':'user','content':q},{'role':'assistant','content':'A fictional response.'}]}
 p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':json.dumps(row).encode()+b'\n'})
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
   p=ctx.new_page()
   if os.getenv('RECORDLINE_PUBLIC_PROJECT_FILE'):
    asset=Path(os.environ['RECORDLINE_PUBLIC_PROJECT_FILE']).read_bytes()
    h=json.loads(Path(os.environ['RECORDLINE_PUBLIC_PROJECT_HEADERS']).read_text())
    p.route(BASE+'/tools/sources/',lambda route:route.fulfill(body=asset,headers=h))
   p.goto(BASE+'/tools/sources/')
   errors=[];requests=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   ctx.on('request',lambda r:requests.append(r.url))
   ctx.set_offline(True)
   pick(p,'Current file?');p.locator('#group').fill('Current training')
   p.locator('#allow').check()
   panel=p.locator('#public-source-picker summary')
   panel.click()
   inp=p.get_by_label('Hugging Face or Zenodo link')
   candidate='https://huggingface.co/datasets/fictional-lab/fake/tree/'+'A'*40 if width!=1440 else 'https://zenodo.org/records/123456/'
   for invalid in [candidate+'?token=fictional','https://huggingface.co.bad.example/datasets/no','https://huggingface.co/datasets/no/resolve/main/example.jsonl']:
    inp.fill(invalid);inp.press('Enter')
    expect(inp).to_have_attribute('aria-invalid','true')
    expect(p.locator('#counts')).to_have_text('0 training · 0 evaluation')
   inp.fill(candidate);inp.press('Enter')
   expect(p.locator('#public-source-status')).to_contain_text('existing selections were kept')
   expect(p.locator('#group')).to_have_value('Current training')
   expect(p.locator('#allow')).to_be_checked()
   assert p.locator('#file').evaluate('el=>el.files.length')==1
   p.locator('#add').click()
   expect(p.locator('#counts')).to_have_text('1 training · 0 evaluation')
   p.get_by_role('button',name='Start another source').click()
   inp.press('Enter')
   expect(inp).to_be_hidden()
   expect(p.locator('#file')).to_be_focused()
   expect(p.locator('#kind')).to_have_value('public')
   expect(p.locator('#reference')).to_have_value(candidate.rstrip('/').replace('A'*40,'a'*40))
   expect(p.locator('#license')).to_have_value('')
   expect(p.locator('#allow')).not_to_be_checked()
   assert p.locator('#file').evaluate('el=>el.files.length')==0
   pick(p,'Independent example?');p.locator('#group').fill('External evaluation')
   p.locator('#purpose').select_option('eval')
   p.locator('#add').click()
   expect(p.locator('#status')).to_contain_text('Nothing was added')
   p.locator('#license').fill('Fictional test permission')
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#counts')).to_have_text('1 training · 1 evaluation')
   with p.expect_download() as e:p.locator('#quick-save').click()
   draft=json.loads(Path(e.value.path()).read_bytes())
   former,added=draft['sources']
   assert former['group']=='Current training' and former['purpose']=='train' and former['rows'][0]['messages'][0]['content']=='Current file?'
   assert added['group']=='External evaluation' and added['purpose']=='eval' and added['reference']==candidate.rstrip('/').replace('A'*40,'a'*40)
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not errors and not requests,(errors,requests)
   print('Public reference preserved project: valid/invalid links, pending file, license, split and saved draft.',width,flush=True)
