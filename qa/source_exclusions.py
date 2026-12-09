"""One-row exclusion/undo through browser conflict review and draft round-trip."""
import io,json,os,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def blob(rows):
 return ''.join(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]})+'\n' for q,a in rows).encode()
def attach(p,sel,name,data):
 p.locator(sel).set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':data})
def add(p,name,g,split,rows):
 p.locator('#label').fill(name);p.locator('#group').fill(g);p.locator('#purpose').select_option(split)
 attach(p,'#file',name+'.jsonl',blob(rows));p.locator('#allow').check();p.locator('#add').click()
 expect(p.locator('#status')).to_have_text('Source added.')
def grab(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   if f:=os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    seen=Path(f).read_bytes()
    ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=seen,content_type='text/html'))
   p,fresh=ctx.new_page(),ctx.new_page()
   for page in [p,fresh]:page.goto(BASE+'/tools/sources/')
   req=[];ctx.on('request',lambda r:req.append(r.url) if r.url.startswith(('http://','https://')) else None);ctx.set_offline(True)
   questions=['Is the example '+s+' ready?' for s in ('mural','cabin','desk','lamp','coat','cup','brush','mat')]
   add(p,'Fiction training','group one','train',[(q,'Training only.') for q in questions])
   add(p,'Fiction evaluation','group two','eval',[(q.upper(),'Excluded reason text '+str(i)) for i,q in enumerate(questions)]+[('Where is the fictional invoice?','Verified answer.')])
   expect(p.locator('#warning')).to_contain_text('across training and evaluation')
   expect(p.locator('#conflict-list')).to_contain_text('Showing 6 of 8')
   expect(p.locator('#snapshot')).to_be_disabled()
   def inspect(ix):
    p.get_by_role('button',name=f'Inspect Fiction evaluation (group two), example {ix}',exact=True).click()
   def toggle(accept=True):
    p.once('dialog',lambda d:d.accept() if accept else d.dismiss())
    p.locator('#example-exclude').click()
   inspect(1);toggle(False)
   expect(p.locator('#example-exclusion')).to_be_hidden()
   expect(p.locator('#conflict-list')).to_contain_text('Showing 6 of 8')
   toggle()
   expect(p.locator('#example-exclusion')).to_be_visible()
   expect(p.locator('#example-exclude')).to_have_text('Restore to export')
   expect(p.locator('#conflict-list')).to_contain_text('Showing 6 of 7')
   toggle()
   expect(p.locator('#example-exclusion')).to_be_hidden()
   expect(p.locator('#conflict-list')).to_contain_text('Showing 6 of 8')
   toggle()
   for i in range(2,9):
    p.locator('#example-close').click();inspect(i);toggle()
   p.locator('#example-close').click()
   expect(p.locator('#warning')).to_be_hidden()
   expect(p.locator('#counts')).to_have_text('8 training · 1 evaluation')
   expect(p.locator('#rows')).to_contain_text('9 examples (8 excluded)')
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   original=grab(p,'#snapshot')
   with zipfile.ZipFile(io.BytesIO(original)) as z:
    assert json.loads(z.read('eval.jsonl'))==json.loads(blob([('Where is the fictional invoice?','Verified answer.')]))
    assert all(b'Excluded reason text' not in z.read(n) for n in z.namelist())
   project=json.loads(grab(p,'#bundle'))
   assert project['sources'][1]['excluded_example_numbers']==list(range(1,9)) and len(project['evaluation'])==1
   draft=grab(p,'#quick-save'); parsed=json.loads(draft)
   assert parsed['schema']=='recordline.sources-draft.v2' and len(parsed['sources'][1]['rows'])==9
   assert parsed['sources'][1]['excludedRows']==list(range(8))
   attach(fresh,'#open-draft','draft.json',draft);expect(fresh.locator('#draft-status')).to_have_text('Draft reopened: 2 sources.')
   assert original==grab(fresh,'#snapshot')
   for invalid,kind in [([1,0],'v2'),([0,0],'v2'),([9],'v2'),([1],'v1')]:
    broken=json.loads(draft);broken['schema']='recordline.sources-draft.'+kind
    broken['sources'][1]['excludedRows']=invalid
    attach(fresh,'#open-draft','bad.json',json.dumps(broken).encode())
    expect(fresh.locator('#draft-status')).to_contain_text('invalid excluded examples')
   assert original==grab(fresh,'#snapshot') and not req
   print('Passed:',width,'confirm/cancel/undo, all conflicts, manifests, prepared ZIP, v2 draft, invalid exclusion rejection, no network',flush=True)
