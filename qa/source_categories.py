"""Model researcher: inspect exact chosen answer labels, without altering source data."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
def download(page, selector):
    with page.expect_download() as e: page.locator(selector).click()
    return Path(e.value.path()).read_bytes()
def add(p,name,purpose,answers):
    p.locator('#file').set_input_files({'name':name+'.jsonl','mimeType':'application/x-ndjson','buffer':'\n'.join(json.dumps({'messages':[{'role':'user','content':f'Fictional {name} example {i+1}'},{'role':'assistant','content':a}]}) for i,a in enumerate(answers)).encode()})
    p.locator('#label').fill(name)
    p.locator('#group').fill('group-'+name)
    p.locator('#purpose').select_option(purpose)
    p.locator('#allow').check()
    p.locator('#add').click()
    expect(p.locator('#status')).to_have_text('Source added.')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for size in (320,412,1440):
        with browser.new_context(viewport={'width':size,'height':920},is_mobile=size<500,has_touch=size<500) as ctx:
            ctx.set_default_timeout(3700)
            p=ctx.new_page()
            p.on('dialog',lambda dialog:dialog.accept())
            requests=[]
            p.on('request',lambda r:requests.append(r.url))
            p.goto(BASE+'/tools/sources/')
            ctx.set_offline(True)
            initial_requests=len(requests)
            expect(p.locator('#category-view')).to_be_hidden()
            add(p,'Fictional train','train',['billing']*12+['shipping','billing please'])
            add(p,'Fictional held out','eval',['billing','Billing','<em>billing</em>'])
            baseline=download(p,'#bundle')
            p.locator('#category-view summary').click()
            p.get_by_role('button',name='Count labels').click()
            expect(p.locator('#category-status')).to_have_text('Enter 1–15 labels, up to 48 characters each.')
            p.locator('#category-labels').fill(' billing \nshipping\nreturns\nbilling\n<em>billing</em>')
            p.get_by_role('button',name='Count labels').click()
            expect(p.locator('#category-counts li')).to_have_text(['billing12 training · 1 evaluationInspect matches','shipping1 training · 0 evaluationInspect matches','returns0 training · 0 evaluationInspect matches','<em>billing</em>0 training · 1 evaluationInspect matches','Unmatched answers1 training · 1 evaluationInspect matches'])
            expect(p.get_by_role('button',name='Inspect returns',exact=True)).to_be_disabled()
            expect(p.locator('#category-counts em')).to_have_count(0)
            p.get_by_role('button',name='Inspect billing',exact=True).click()
            expect(p.locator('#category-position')).to_have_text('1–12 of 13 matches')
            p.locator('#category-next').click()
            expect(p.locator('#category-position')).to_have_text('13–13 of 13 matches')
            p.locator('#category-rows button').click()
            expect(p.locator('#example-answer')).to_have_text('billing')
            assert download(p,'#bundle')==baseline
            p.locator('#example-exclude').click()
            expect(p.locator('#category-position')).to_have_text('1–12 of 12 matches')
            expect(p.locator('#category-counts li').first).to_contain_text('12 training · 0 evaluation')
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert len(requests)==initial_requests, requests
    print('3 widths passed; exact labels, counts, pagination, exclusions, safe text, unchanged read-only export and no processing requests')
