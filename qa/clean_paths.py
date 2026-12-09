"""Desktop / phone: home actions go to the right workspace, file-first starts visible."""
import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,390,412,768,1440):
  with br.new_context(viewport={'width':width,'height':820},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   p=ctx.new_page();p.goto(base+'/')
   assert p.locator('#record').bounding_box()['y'] < p.locator('#method').bounding_box()['y']
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   p.locator('.press-cover').get_by_role('link',name='Try the demo').click()
   p.get_by_role('link',name='Mask',exact=True).click()
   expect(p.get_by_role('link',name='Download JSONL')).to_be_visible()
   p.locator('.press-cover').get_by_role('link',name='Prepare a dataset').click()
   p.wait_for_url('**/tools/prepare/#app')
   for name in ('Choose files','Add examples','Try an example'):
    btn=p.get_by_role('button',name=name,exact=True)
    expect(btn).to_be_visible()
    assert p.evaluate('(e)=>e.getBoundingClientRect().bottom<=innerHeight',btn.element_handle())
   p.get_by_role('button',name='Try an example',exact=True).click()
   expect(p.get_by_role('heading',name='Check the prepared examples')).to_be_visible()
   p.goto(base+'/tools/sources/')
   file=p.locator('#file')
   assert file.bounding_box()['y']<p.locator('#label').bounding_box()['y']
   assert file.bounding_box()['y']<440
   file.set_input_files({'name':'test-sample.jsonl','mimeType':'application/x-ndjson','buffer':b'{"messages":[{"role":"user","content":"Test?"},{"role":"assistant","content":"Yes."}]}\n'})
   expect(p.locator('#label')).to_have_value('test-sample')
   p.locator('#group').fill('Example topic')
   expect(p.locator('#allow')).not_to_be_checked()
   p.locator('#add').click();expect(p.locator('#rows > li')).to_have_count(0)
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#counts')).to_have_text('1 training · 0 evaluation')
   expect(p.locator('#snapshot')).to_be_disabled()
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Live demo, direct prep, file-first and permission gate:',width,flush=True)
