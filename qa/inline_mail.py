"""Interleaved email replies must be reviewed before export, never partially inferred."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
question='Where is the reading room?\nIs it open at noon?'
reply='The room is by the blue stairs.\nIt stays open at noon.'
normal='The room is by the blue stairs.\nIt stays open at noon.\n\nOn Monday, the visitor wrote:\n> Where is the reading room?\n> Is it open at noon?\n\nRegards,\nThe museum team\n'
inline='Here are the answers.\n\nOn Monday, the visitor wrote:\n> Where is the reading room?\nThe room is by the blue stairs.\n> Is it open at noon?\nIt stays open at noon.\n'
def mail(body,parent=False,mbox=False):
 sender='visitor' if parent else 'guide'
 part=('From '+sender+'@example.test Mon Dec 7 11:10:00 2026\n') if mbox else ''
 return part+'From: '+sender+'@example.test\nSubject: Fictional museum rooms\nMessage-ID: <'+sender+'@example.test>\n'+('In-Reply-To: <visitor@example.test>\n' if not parent else '')+'Content-Type: text/plain; charset=UTF-8\n\n'+body
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width,name,blob in [(412,'inline.eml',mail(inline)),(1440,'linked.mbox',mail(question,True,True)+'\n'+mail(inline,False,True)),(412,'normal.eml',mail(normal))]:
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   ctx.set_default_timeout(3900);p=ctx.new_page()
   if os.getenv('RECORDLINE_PUBLIC_PREP_FILE'):
    asset=Path(os.environ['RECORDLINE_PUBLIC_PREP_FILE']).read_bytes()
    h=json.loads(Path(os.environ['RECORDLINE_PUBLIC_PREP_HEADERS']).read_text())
    p.route(BASE+'/tools/prepare/',lambda route:route.fulfill(body=asset,headers=h))
   p.goto(BASE+'/tools/prepare/#app')
   net=[];errs=[]
   p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:errs.append(str(e)))
   ctx.set_offline(True)
   p.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/plain','buffer':blob.encode()})
   p.locator('[data-step="2"]').click()
   panel=p.locator('#rl-panel')
   keep=panel.locator('[data-action="keep"]')
   if name=='normal.eml':
    expect(keep).to_be_enabled()
    keep.click()
   else:
    expect(panel).to_contain_text('Email replies could not be paired')
    expect(panel).to_contain_text('Replies are mixed with quoted questions.')
    expect(keep).to_be_disabled()
    panel.locator('[data-action="edit"]').click()
    panel.locator('#rl-edit-user').fill(question)
    panel.locator('#rl-edit-assistant').fill(reply)
    panel.locator('[data-action="save"]').click()
   p.locator('[data-step="3"]').click()
   with p.expect_download() as e:panel.locator('[data-action="train"]').click()
   rows=Path(e.value.path()).read_bytes().splitlines()
   assert len(rows)==1 and [m['content'] for m in json.loads(rows[0])['messages']]==[question,reply]
   assert not net and not errs and p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(net,errs)
   print('Mail export matches full reviewed reply:',width,name,flush=True)
