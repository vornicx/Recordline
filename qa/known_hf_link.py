"""Known Hugging Face links: no implicit browse, requests or permission."""
import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
card='https://huggingface.co/datasets/fictional-lab/recordline-fixture'
sha='ABCDEF0123456789'*2+'ABCDEF01'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440) as ctx:
   ctx.set_default_timeout(3700);p=ctx.new_page()
   outside=[];errors=[]
   ctx.on('request',lambda r:outside.append(r.url) if not r.url.startswith(base+'/') else None)
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(base+'/tools/find-data/')
   expect(p.get_by_label('Public Hugging Face dataset link')).to_be_hidden()
   p.get_by_text('Already have a Hugging Face dataset link?',exact=True).click()
   field=p.get_by_label('Public Hugging Face dataset link')
   preview=p.get_by_role('button',name='Review dataset link')
   for invalid in [card.replace('huggingface.co','huggingface.co.example.net'),card.replace('https','http'),card.replace('datasets/',''),card+'/resolve/main/secret.jsonl',card+'/tree/branch',card+'?token=fictional',card+'#readme',card.replace('fictional-lab','%2e%2e')]:
    field.fill(invalid);preview.click()
    expect(field).to_have_attribute('aria-invalid','true')
    expect(field).to_be_focused()
    expect(p.locator('#hf-link-status')).to_be_visible()
    expect(p.locator('#hf-link-review')).to_be_hidden()
    assert p.url.endswith('/tools/find-data/')
   field.fill(card+'/tree/main/')
   field.press('Enter')
   expect(p.locator('#hf-link-reference')).to_contain_text('No fixed revision')
   expect(p.locator('#hf-link-card')).to_have_attribute('href',card)
   field.fill(card+'/tree/'+sha if width==412 else card+'/')
   expect(p.locator('#hf-link-review')).to_be_hidden()
   field.press('Enter')
   expect(p.locator('#hf-link-reference')).to_contain_text('License and permission not verified.')
   expect(p.locator('#hf-link-card')).to_have_attribute('href',card+('/blob/'+sha.lower()+'/README.md' if width==412 else ''))
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   p.get_by_role('link',name='Continue to Project Sources').click()
   expect(p.locator('#reference')).to_have_value(card+('/tree/'+sha.lower() if width==412 else ''))
   expect(p.locator('#label')).to_have_value('fictional-lab/recordline-fixture')
   expect(p.locator('#kind')).to_have_value('public')
   expect(p.locator('#license')).to_have_value('')
   expect(p.locator('#allow')).not_to_be_checked()
   expect(p.locator('#counts')).to_have_text('0 training · 0 evaluation')
   expect(p.locator('#snapshot')).to_be_disabled()
   assert p.locator('#file').evaluate('el=>el.files.length')==0
   assert not outside and not errors
   print('Known Hugging Face link passed: no external request, files, license or permission; width',width,flush=True)
