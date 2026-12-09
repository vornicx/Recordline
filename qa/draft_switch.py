"""Research persona: invalid, cancelled and confirmed drafts are distinct."""
import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def pair(q,a):return {'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}
def pick(p,sel,data,extension='json'):
 body=data if isinstance(data,bytes) else json.dumps(data).encode()
 p.locator(sel).set_input_files({'name':'test.'+extension,'mimeType':'application/json','buffer':body})
def download(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    asset=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
    ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=asset,content_type='text/html'))
   p=ctx.new_page();p.goto(BASE+'/tools/sources/')
   network=[];ctx.on('request',lambda r:network.append(r.url) if r.url.startswith(('http://','https://')) else None)
   ctx.set_offline(True)
   draft={'schema':'recordline.sources-draft.v1','sources':[{'id':'s9','label':'Draft source','group':'Draft group','kind':'synthetic','purpose':'train','license':'','reference':'Fictional 01','permission_declared':True,'rows':[pair('Draft example?','Fictional answer.')] }]}
   p.locator('#label').fill('Unsubmitted source');p.locator('#group').fill('Unsubmitted group')
   pick(p,'#file',pair('Unsubmitted example?','Ignore me.'),'jsonl');p.locator('#allow').check()
   p.locator('#add-batch summary').click()
   handoff={'schema':'recordline.source-handoff.v1','sources':[{'label':'Other batch','group':'Other group','kind':'synthetic','purpose':'train','license':'','reference':'','rows':[pair('Staged handoff?','Not intended.')] }]}
   pick(p,'#handoff-file',handoff)
   p.locator('#handoff-inspect').click()
   expect(p.locator('#handoff-confirm')).to_be_visible()
   p.locator('#handoff-rights').check()
   p.get_by_text('Save or resume your draft',exact=True).click()
   pick(p,'#open-draft',b'{bad')
   expect(p.locator('#draft-status')).to_contain_text('Could not open draft')
   expect(p.locator('#allow')).to_be_checked()
   expect(p.locator('#handoff-rights')).to_be_checked()
   dialogs=[]
   def cancel(dialog):
    dialogs.append(dialog.message);dialog.dismiss()
   p.once('dialog',cancel)
   pick(p,'#open-draft',draft)
   expect(p.locator('#draft-status')).to_have_text('Unsubmitted selections kept.')
   assert 'unsubmitted selections' in dialogs[0]
   expect(p.locator('#label')).to_have_value('Unsubmitted source')
   expect(p.locator('#allow')).to_be_checked()
   expect(p.locator('#handoff-rights')).to_be_checked()
   assert p.locator('#file').evaluate('el=>el.files.length')==1
   assert p.locator('#handoff-file').evaluate('el=>el.files.length')==1
   p.once('dialog',lambda dialog:dialog.accept())
   pick(p,'#open-draft',draft)
   expect(p.locator('#draft-status')).to_have_text('Draft reopened: 1 source.')
   expect(p.locator('#label')).to_have_value('')
   expect(p.locator('#allow')).not_to_be_checked()
   expect(p.locator('#handoff-confirm')).to_be_hidden()
   for selector in ('#file','#handoff-file'):
    assert p.locator(selector).evaluate('el=>el.files.length')==0
   saved=json.loads(download(p,'#save-draft'))
   assert saved['sources']==draft['sources'] or {k:v for k,v in saved['sources'][0].items() if k!='demo'}==draft['sources'][0]
   # Hold a read until after switching drafts. No late import may land in the new project.
   p.locator('#label').fill('Delayed source');p.locator('#group').fill('Delayed group')
   pick(p,'#file',json.dumps(pair('Late example?','Ignore the old project.')).encode()+b'\n','jsonl')
   p.locator('#allow').check()
   p.evaluate('''() => {
    const file=document.querySelector('#file').files[0];
    const read=file.arrayBuffer.bind(file);
    file.arrayBuffer=()=>new Promise(resolve=>{window.finishDelayedRead=()=>read().then(resolve);});
   }''')
   p.locator('#add').click()
   expect(p.locator('#add')).to_be_disabled()
   draft['sources'][0]['label']='Another saved draft'
   p.once('dialog',lambda dialog:dialog.accept())
   pick(p,'#open-draft',draft)
   expect(p.locator('#rows > li')).to_contain_text('Another saved draft')
   p.evaluate('window.finishDelayedRead()')
   expect(p.locator('#add')).to_be_enabled()
   expect(p.locator('#rows > li')).to_have_count(1)
   expect(p.locator('#counts')).to_have_text('1 training · 0 evaluation')
   assert not network
   print('Malformed draft kept inputs; cancel kept both selections; confirmation isolated the saved draft:',width,flush=True)
