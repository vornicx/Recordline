import os
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   p=ctx.new_page();p.goto(BASE+'/guides/#practice')
   guide=p.locator('#practice')
   expect(guide).to_contain_text('Check results')
   expect(guide).to_contain_text('Make choices')
   guide.get_by_role('link',name='Open the practice batch').click()
   p.wait_for_url('**/#example')
   expect(p.locator('#workbench')).to_contain_text('Check results')
   expect(p.locator('#workbench')).to_contain_text('Make choices')
   p.locator('#workbench [data-step="2"]').click()
   n=0
   while p.locator('#rl-panel [data-action="exclude"]').count():
    p.locator('#rl-panel [data-action="exclude"]').click(); n+=1;assert n<=8
   p.locator('#workbench [data-step="3"]').click()
   expect(p.get_by_text('Project Sources opens in a new tab',exact=False)).to_be_visible()
   with ctx.expect_page() as tab: p.get_by_role('link',name='Open Project Sources').click()
   tab.value.wait_for_url('**/tools/sources/')
   expect(tab.value.get_by_text('The overlap check matches normalized text, not paraphrases.',exact=False)).to_be_visible()
   s=tab.value
   def required_fields():
    s.locator('#label').fill('Fictional support batch')
    s.locator('#group').fill('Fictional records')
    s.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':b'{"messages":[{"role":"user","content":"Where is the fictional exhibit?"},{"role":"assistant","content":"Upstairs."}]}\n'})
   required_fields()
   s.locator('#allow').check();s.locator('#add').click()
   expect(s.locator('#status')).to_have_text('Source added.')
   required_fields()
   s.locator('#add').click()
   expect(s.locator('#status')).to_have_text('Confirm that you can use this source for the selected purpose. Nothing was added.')
   expect(s.locator('#rows > li')).to_have_count(1)
   s.locator('#kind').select_option('public')
   s.locator('#allow').check();s.locator('#add').click()
   expect(s.locator('#status')).to_have_text('Enter the source license or use terms before adding it. Nothing was added.')
   expect(s.locator('#rows > li')).to_have_count(1)
   expect(s.locator('#snapshot')).to_be_disabled()
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('guidance and handoff PASS',width)
