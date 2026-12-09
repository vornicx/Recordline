"""Existing project and staged import remain intact when opening the example."""
import json, os, io, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
    with p.expect_download() as e: p.locator(sel).click()
    return Path(e.value.path()).read_bytes()
def stage(p, name, split):
    p.locator('#label').fill(name);p.locator('#group').fill(name)
    p.locator('#purpose').select_option(split)
    row={'messages':[{'role':'user','content':'How do I visit '+name+'?'},{'role':'assistant','content':'Use the fictional entrance.'}]}
    p.locator('#file').set_input_files({'name':'museum.jsonl','mimeType':'application/x-ndjson','buffer':(json.dumps(row)+'\n').encode()})
    p.locator('#allow').check()
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for width in (320,412,1440):
      with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
        if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
            asset=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
            ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=asset,content_type='text/html'))
        p=ctx.new_page();p.goto(BASE+'/tools/sources/')
        stage(p,'Imaginary Train Gallery','train')
        p.locator('#examples').click()
        expect(p.locator('#counts')).to_have_text('0 training · 0 evaluation')
        expect(p.locator('#allow')).to_be_checked()
        assert p.locator('#file').evaluate('el=>el.files.length')==1
        p.locator('#add').click();expect(p.locator('#counts')).to_have_text('1 training · 0 evaluation')
        stage(p,'Imaginary Eval Pavilion','eval')
        p.locator('#add').click();expect(p.locator('#counts')).to_have_text('1 training · 1 evaluation')
        before=take(p,'#snapshot')
        p.locator('#examples').click()
        expect(p.locator('#practice-status')).to_contain_text('Your project is unchanged.')
        with ctx.expect_page() as popup: p.locator('#practice-link').click()
        example=popup.value
        example.wait_for_url('**/#fictional-practice')
        expect(example.locator('#counts')).to_have_text('2 training · 2 evaluation')
        assert example.evaluate('window.opener === null')
        ctx.set_offline(True)
        with zipfile.ZipFile(io.BytesIO(take(example,'#snapshot'))) as f:
            assert len(f.read('train.jsonl').splitlines())==len(f.read('eval.jsonl').splitlines())==2
        assert before==take(p,'#snapshot')
        for tab in (p,example): assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print('Staged file and permission kept, separate practice, unchanged original ZIP:',width,flush=True)
