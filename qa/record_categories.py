"""Private workspace categories persist without affecting training or audit bytes."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
def take(page,selector):
 with page.expect_download() as e:page.locator(selector).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   ctx.set_default_timeout(6000)
   page,resume=[ctx.new_page() for _ in range(2)]
   for p in (page,resume):p.goto(base+'/tools/prepare/#app')
   page.bring_to_front(); network=[];errors=[]
   ctx.on('request',lambda r:network.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
   ctx.set_offline(True)
   def add(name,data):
    page.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/csv','buffer':data.encode()})
   add('fictional.csv','question,answer\nWhere is the imaginary charger?,In the box.\nHow can the model start?,Press go.\n')
   panel=page.locator('#rl-panel');expect(panel).to_contain_text('2 records found')
   page.locator('[data-step="3"]').click()
   original=take(page,'#rl-panel [data-action="train"]')
   panel.get_by_text('More formats and technical options',exact=True).click()
   original_audit=take(page,'#rl-panel [data-action="audit-json"]')
   page.locator('[data-step="1"]').click()
   button=panel.locator('[data-action="record-category"]')
   button.click();page.locator('#rl-category-name').fill('reader@example.test')
   page.locator('#rl-category-set').click();expect(page.locator('#rl-category-alert')).to_be_visible()
   page.locator('#rl-category-name').fill('  Envíos   internos ')
   page.locator('#rl-category-set').click()
   expect(button).to_have_text('Category: Envíos internos')
   panel.get_by_role('button',name='Browse records').click()
   page.locator('#rl-index-category').select_option('c:Envíos internos');expect(page.locator('#rl-index-list li')).to_have_count(1)
   expect(page.locator('#rl-index-list li').first).to_contain_text('imaginary charger')
   page.locator('#rl-index-category').select_option('untagged');expect(page.locator('#rl-index-list li')).to_have_count(1)
   expect(page.locator('#rl-index-list li').first).to_contain_text('model start')
   page.locator('#rl-index-close').click()
   page.locator('[data-step="3"]').click()
   assert take(page,'#rl-panel [data-action="train"]')==original
   panel.get_by_text('More formats and technical options',exact=True).click()
   assert take(page,'#rl-panel [data-action="audit-json"]')==original_audit
   page.once('dialog',lambda d:d.accept())
   draft=take(page,'#rl-save')
   assert json.loads(draft)['files'][0]['records'][0]['category']=='Envíos internos'
   resume.bring_to_front();resume.on('pageerror',lambda e:errors.append(str(e)))
   resume.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':draft})
   trigger=resume.locator('#rl-panel [data-action="record-category"]')
   expect(trigger).to_have_text('Category: Envíos internos')
   trigger.click();resume.locator('#rl-category-clear').click();expect(trigger).to_have_text('Add category')
   assert resume.evaluate('document.documentElement.scrollWidth <= innerWidth') and not network and not errors,(network,errors)
   print(width,'manual category, invalid rejected, filters, exact unchanged exports, draft persistence and removal pass')
