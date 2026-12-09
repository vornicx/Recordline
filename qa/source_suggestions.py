"""Researcher: recognize explicit, valid training labels only, preserving held-out independence."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
def attach(p,sel,name,b):p.locator(sel).set_input_files({'name':name,'mimeType':'application/json','buffer':b})
def take(p,sel):
 with p.expect_download() as e:p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
training=[('Need a fictional refund?','billing'),('Where is the imaginary package?','shipping'),('Can I return this demo product?','Please contact returns.'),('How do I log into my example profile?','constructor')]
held=[('Where was the second fictional parcel delivered?','shipping'),('Can I change this fictional purchase?','returns')]
def entries(rows):
 return b''.join(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}).encode()+b'\n' for q,a in rows)
def add(p,name,rows):
 p.locator('#group').fill('Fictional group '+name);p.locator('#kind').select_option('synthetic')
 p.locator('#purpose').select_option(name);attach(p,'#file',name+'.jsonl',entries(rows))
 p.locator('#allow').check();p.locator('#add').click();expect(p.locator('#status')).to_have_text('Source added.')
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
   ctx.set_default_timeout(12000);p,plain,guide,restore=[ctx.new_page() for _ in range(4)]
   p.goto(base+'/tools/sources/')
   for u in (plain,guide,restore):u.goto(base+'/crear/#open-data-project')
   outside=[];errors=[]
   ctx.on('request',lambda r:outside.append(r.url))
   for u in (p,plain,guide,restore):u.on('pageerror',lambda e:errors.append(str(e)))
   ctx.set_offline(True)
   add(p,'train',training);add(p,'eval',held)
   b=take(p,'#bundle')
   for page,explicit in [(plain,False),(guide,True)]:
    expect(page.locator('#project-suggest')).not_to_be_checked()
    attach(page,'#data-project','fictional-project.json',b)
    if explicit:page.locator('#project-suggest').check()
    page.locator('#project-import').click()
    expect(page.locator('#project-import-status')).to_contain_text('Confirm permission')
    page.locator('#project-import-rights').check();page.locator('#project-import').click()
    expect(page.locator('#project-import-status')).to_have_text('4 training messages added. 2 messages reserved for evaluation.')
    expect(page.locator('#project-suggest')).not_to_be_checked()
    page.locator('#to-two').click()
    expect(page.locator('#to-three')).to_be_disabled()
    for i in range(4):expect(page.locator(f'#category-{i}')).to_have_value('')
    expect(page.locator('#examples button')).to_have_count(2 if explicit else 0)
   for i,label in [(0,'Billing'),(1,'Shipping')]:
    key='billing' if i==0 else 'shipping'
    control=guide.get_by_role('button',name=f'Use {label} for training example {i+1}')
    control.click()
    expect(guide.locator(f'#category-{i}')).to_have_value(key)
    expect(guide.locator(f'#category-{i}')).to_be_focused()
   guide.locator('#category-1').select_option('technical');expect(guide.locator('#category-1')).to_have_value('technical')
   guide.locator('#category-1').select_option('shipping')
   for i,k in [(2,'returns'),(3,'account')]:guide.locator(f'#category-{i}').select_option(k)
   guide.locator('#to-three').click()
   guide.locator('#fit').click();expect(guide.locator('#run-status')).to_contain_text('Label the evaluation examples')
   guide.get_by_text('Evaluate with my own examples',exact=True).click()
   for i,(_,label) in enumerate(held):
    s=guide.locator(f'#eval-category-{i}');expect(s).to_have_value('');s.select_option(label)
   guide.locator('#fit').click();expect(guide.locator('#result-panel')).to_be_visible()
   guide.locator('.project-backup summary').click()
   saved=take(guide,'#backup-save');job=json.loads(saved)
   assert [r['l'] for r in job['records']]==['billing','shipping','returns','account']
   assert [r['suggestion'] for r in job['records']]==['billing','shipping','','']
   assert all(set(r)=={'q','l','origin'} for r in job['evaluation'])
   assert b'constructor' not in saved and b'Please contact returns.' not in saved
   restore.locator('.project-backup summary').click()
   attach(restore,'#backup-file','draft.json',saved);restore.locator('#backup-open').click()
   expect(restore.locator('#backup-status')).to_contain_text('4 training examples restored and 2 evaluation examples restored.')
   assert not outside and not errors
   assert guide.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Source label suggestions require opt-in and per-row confirmation; held-out unchanged and draft reopens:',width,flush=True)
