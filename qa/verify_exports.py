"""Research persona: check an exported pair, wrong split, and a previous draft."""
import os,io,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
    with p.expect_download() as e: p.locator(sel).click()
    return Path(e.value.path()).read_bytes()
def pick(p,sel,name,b):
    p.locator(sel).set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':b})
def verify(p,a,b,expected):
    pick(p,'#verify-train','train.jsonl',a)
    pick(p,'#verify-eval','eval.jsonl',b)
    p.locator('#verify-files').click()
    expect(p.locator('#verify-status')).to_have_text(expected)
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for width in (412,1440):
        with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
            ctx.set_default_timeout(6200)
            if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
                asset=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
                ctx.route(BASE+'/tools/sources/',lambda route:route.fulfill(body=asset,content_type='text/html'))
            p=ctx.new_page();p.goto(BASE+'/tools/sources/')
            second=ctx.new_page();second.goto(BASE+'/tools/sources/')
            q=[]
            ctx.on('request',lambda r:q.append(r.url) if r.url.startswith(('http://','https://')) else None)
            ctx.set_offline(True)
            p.locator('#verify-export summary').click()
            expect(p.locator('#verify-files')).to_be_disabled()
            p.locator('#examples').click()
            with zipfile.ZipFile(io.BytesIO(take(p,'#snapshot'))) as z:
                train=z.read('train.jsonl');ev=z.read('eval.jsonl')
            verify(p,train,ev,'Both files match this project exactly.')
            mutated=train.replace(b'"user"',b'"USER"',1)
            assert mutated!=train and len(mutated)==len(train)
            verify(p,mutated,ev,'Training does not match. Evaluation matches. Check the selected file and project version.')
            verify(p,ev,train,'Training does not match. Evaluation does not match. Check the selected file and project version.')
            assert train==take(p,'#train') and ev==take(p,'#eval')
            p.get_by_text('Save or resume your draft',exact=True).click()
            saved=take(p,'#save-draft')
            verify(p,train,ev,'Both files match this project exactly.')
            p.get_by_role('button',name='Remove Fictional evaluation tickets',exact=True).click()
            expect(p.locator('#verify-status')).to_be_empty()
            expect(p.locator('#verify-files')).to_be_disabled()
            second.get_by_text('Save or resume your draft',exact=True).click()
            pick(second,'#open-draft','draft.json',saved)
            expect(second.locator('#draft-status')).to_contain_text('Draft reopened')
            second.locator('#verify-export summary').click()
            verify(second,train,ev,'Both files match this project exactly.')
            assert not q and second.evaluate('document.documentElement.scrollWidth <= innerWidth')
            print('match, same-length mutation, swapped splits, restore and no network PASS',width)
