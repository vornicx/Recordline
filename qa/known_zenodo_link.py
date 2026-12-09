"""Researcher: use a verified Zenodo link without making a search or fetching files."""
import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
known='https://zenodo.org/records/16669858'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440) as ctx:
   ctx.set_default_timeout(10000);p=ctx.new_page()
   outside=[];errors=[]
   ctx.on('request',lambda r:outside.append(r.url) if not r.url.startswith(base+'/') else None)
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(base+'/tools/find-data/')
   expect(p.get_by_label('Public Zenodo record link')).to_be_hidden()
   p.get_by_text('Already have a Zenodo link?',exact=True).click()
   field=p.get_by_label('Public Zenodo record link');use=p.get_by_role('button',name='Use this reference')
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   for invalid in ['https://example.org/records/16669858','http://zenodo.org/records/16669858','https://doi.org/10.5281/zenodo.16669858','https://zenodo.org/records/000123','https://zenodo.org/records/16669858/files/sample.csv','https://zenodo.org/records/16669858?download=1']:
    field.fill(invalid);use.click()
    expect(field).to_have_attribute('aria-invalid','true')
    expect(field).to_be_focused()
    expect(p.locator('#record-link-status')).to_be_visible()
    assert p.url.endswith('/tools/find-data/')
   field.fill(known+('/' if width==320 else ''))
   expect(p.locator('#record-link-status')).to_be_hidden()
   field.press('Enter')
   p.wait_for_url('**/#zenodo=16669858')
   expect(p.locator('#reference')).to_have_value(known)
   expect(p.locator('#label')).to_have_value('Zenodo record 16669858')
   expect(p.locator('#kind')).to_have_value('public')
   expect(p.locator('#license')).to_have_value('')
   expect(p.locator('#allow')).not_to_be_checked()
   expect(p.locator('#counts')).to_have_text('0 training · 0 evaluation')
   expect(p.locator('#snapshot')).to_be_disabled()
   assert p.locator('#file').evaluate('el=>el.files.length')==0
   assert not outside and not errors
   print('Known Zenodo reference accepted; no fetch, file, license or permission:',width,flush=True)
