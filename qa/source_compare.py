"""Public browser scenario: inspect both examples, decide, undo and keep moving."""
import io,json,os,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def pair(q,a):return {'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}
def add(p,name,g,split,rows):
 p.locator('#label').fill(name);p.locator('#group').fill(g);p.locator('#purpose').select_option(split)
 data=''.join(json.dumps(pair(q,a))+'\n' for q,a in rows)
 p.locator('#file').set_input_files({'name':name+'.jsonl','mimeType':'application/x-ndjson','buffer':data.encode()})
 p.locator('#allow').check();p.locator('#add').click();expect(p.locator('#status')).to_have_text('Source added.')
def grab(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   if f:=os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    seen=Path(f).read_bytes()
    ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=seen,content_type='text/html'))
   p=ctx.new_page()
   errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(BASE+'/tools/sources/')
   req=[];ctx.on('request',lambda r:req.append(r.url) if r.url.startswith(('http://','https://')) else None);ctx.set_offline(True)
   questions=['Is the example '+s+' ready?' for s in ('mural','cabin','desk','lamp','coat','cup','brush','mat')]
   add(p,'Fiction training','group one','train',[(q,'Training answer') for q in questions]+[('Where is my receipt?','Keep this training answer')])
   add(p,'Fiction evaluation','group two','eval',[(q.upper(),[ '<b>Evaluation answer</b>', 'X'*12001 ][i==1]) for i,q in enumerate(questions)]+[('Can I return this sample?','Keep this evaluation answer')])
   comp=p.get_by_role('button',name='Compare Fiction training (group one), example 1 with Fiction evaluation (group two), example 1',exact=True)
   panel=p.locator('#overlap-view'); cards=panel.locator('.overlap-side')
   expect(panel).to_be_hidden()
   comp.click()
   expect(p.locator('#overlap-heading')).to_be_focused();expect(cards).to_have_count(2)
   expect(cards.nth(0)).to_contain_text(questions[0]);expect(cards.nth(1)).to_contain_text(questions[0].upper())
   expect(cards.nth(1)).to_contain_text('<b>Evaluation answer</b>');expect(cards.nth(1).locator('b')).to_have_count(0)
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   panels=[c.bounding_box() for c in cards.all()]
   if width>=641: assert panels[0]['x']<panels[1]['x'] and panels[0]['y']==panels[1]['y']
   else: assert panels[0]['x']==panels[1]['x'] and panels[0]['y']<panels[1]['y']
   if not os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    p.locator('#overlap-heading').scroll_into_view_if_needed()
    p.locator('#overlap-view').screenshot(path=f'/tmp/recordline-overlap-v72-{width}.png')
   p.keyboard.press('Escape');expect(panel).to_be_hidden();expect(cards).to_have_count(0);expect(comp).to_be_focused()
   comp.click()
   def choose(side,verb='Exclude',accept=True):
    p.once('dialog',lambda d:d.accept() if accept else d.dismiss())
    cards.nth(side).get_by_role('button',name=verb+' ',exact=False).click()
   choose(1,accept=False)
   expect(p.locator('#overlap-status')).to_have_text('8 row conflicts left.')
   choose(0);expect(p.locator('#overlap-status')).to_contain_text('7 row conflicts left.')
   expect(cards.nth(0).get_by_role('button',name='Restore ',exact=False)).to_be_focused()
   choose(0,'Restore');expect(p.locator('#overlap-status')).to_contain_text('8 row conflicts left.')
   choose(1);expect(p.locator('#snapshot')).to_be_disabled()
   for i in range(2,9):
    p.locator('#overlap-next').click()
    expect(cards.nth(1).get_by_role('heading')).to_have_text(f'Fiction evaluation · example {i}')
    if i==2:
     expect(cards.nth(1)).to_contain_text('Long text is shortened here.')
     assert len(cards.nth(1).locator('pre').last.text_content())==12000
    choose(1)
   expect(p.locator('#overlap-next')).to_be_hidden()
   expect(p.locator('#snapshot')).to_be_enabled()
   p.locator('#overlap-close').click()
   expect(p.locator('#snapshot')).to_be_focused()
   bundle=grab(p,'#snapshot')
   with zipfile.ZipFile(io.BytesIO(bundle)) as z:
    assert [json.loads(x) for x in z.read('train.jsonl').splitlines()]==[pair(q,'Training answer') for q in questions]+[pair('Where is my receipt?','Keep this training answer')]
    assert json.loads(z.read('eval.jsonl'))==pair('Can I return this sample?','Keep this evaluation answer')
   assert not req and not errors
   print('Passed:',width,'both records, focus/escape, cancel, undo, next, truncation, ZIP and no requests',flush=True)
