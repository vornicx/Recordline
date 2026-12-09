"""Replace a corrected file without losing its provenance or changing split."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
def payload(*pairs):
    rows=[{'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]} for q,a in pairs]
    return ('\n'.join(map(json.dumps,rows))+'\n').encode()
def attach(p,sel,data):
    p.locator(sel).set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':data})
def save(p,sel):
    with p.expect_download() as e: p.locator(sel).click()
    return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for size in (412,1440):
        with browser.new_context(viewport={'width':size,'height':920},is_mobile=size==412,has_touch=size==412) as ctx:
            ctx.set_default_timeout(3700)
            p=ctx.new_page()
            if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
                asset=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
                p.route(BASE+'/tools/sources/',lambda route:route.fulfill(body=asset,content_type='text/html'))
            p.goto(BASE+'/tools/sources/')
            ctx.set_offline(True)
            p.locator('#examples').click()
            orig=json.loads(save(p,'#bundle'))
            p.locator('#label').fill('Licensed synthetic fixture')
            p.locator('#kind').select_option('public')
            p.locator('#license').fill('Fictional test permit')
            p.locator('#reference').fill('Test revision 1')
            p.locator('#group').fill('fixture eval group')
            p.locator('#purpose').select_option('eval')
            attach(p,'#file',payload(('Dónde descargo la factura de mi mesa','Conflicting fictional answer')))
            p.locator('#allow').check()
            p.locator('#add').click()
            expect(p.locator('#bundle')).to_be_disabled()
            expect(p.locator('#warning')).to_contain_text('across training and evaluation')
            p.get_by_role('button',name='Inspect Licensed synthetic fixture (fixture eval group), example 1',exact=True).click()
            p.locator('#start-replace').click()
            expect(p.locator('#replace-heading')).to_be_focused()
            attach(p,'#replace-file',b'invalid JSONL\n')
            p.locator('#commit-replace').click()
            expect(p.locator('#replace-status')).to_be_empty()
            p.locator('#replace-allow').check()
            p.locator('#commit-replace').click()
            expect(p.locator('#replace-status')).to_contain_text('Existing examples were kept')
            expect(p.locator('#example-answer')).to_have_text('Conflicting fictional answer')
            expect(p.locator('#bundle')).to_be_disabled()
            attach(p,'#replace-file',b'\xff\xfe')
            p.locator('#commit-replace').click()
            expect(p.locator('#replace-status')).to_contain_text('not valid UTF-8')
            p.locator('#cancel-replace').click()
            expect(p.locator('#replace-form')).to_be_hidden()
            p.locator('#start-replace').click()
            expect(p.locator('#replace-allow')).not_to_be_checked()
            attach(p,'#replace-file',payload(('Can I return a fictional chair?','Fictional response.')))
            p.locator('#replace-allow').check()
            p.locator('#commit-replace').click()
            expect(p.locator('#split-status')).to_contain_text('Source details and split were kept.')
            expect(p.locator('#example-view')).to_be_hidden()
            expect(p.locator('#bundle')).to_be_enabled()
            data=json.loads(save(p,'#bundle'))
            meta=data['sources'][-1]
            assert meta['id']=='s3' and meta['license']=='Fictional test permit' and meta['reference']=='Test revision 1'
            assert meta['group']=='fixture eval group' and meta['purpose']=='eval'
            assert data['train']==orig['train'] and data['evaluation'][:-1]==orig['evaluation']
            assert data['evaluation'][-1]['source_id']==meta['id']
            assert data['evaluation'][-1]['messages'][0]['content']=='Can I return a fictional chair?'
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    print('2 source replacement scenarios passed: preserve provenance/split, reject malformed and wrong encoding, rerun conflict gate')
