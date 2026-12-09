"""Beginner and researcher choose a goal, compare filters, and decide when to search."""
import os
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for size in (412,1440):
        with browser.new_context(viewport={'width':size,'height':920},is_mobile=size==412,has_touch=size==412) as ctx:
            ctx.set_default_timeout(3700)
            p=ctx.new_page()
            if os.getenv('RECORDLINE_PUBLIC_FINDER_FILE'):
                asset=Path(os.environ['RECORDLINE_PUBLIC_FINDER_FILE']).read_bytes()
                p.route(BASE+'/tools/find-data/',lambda route:route.fulfill(body=asset,content_type='text/html'))
            requests=[]
            def respond(route):
                requests.append(route.request.url)
                route.fulfill(json=[{'id':'example/review-sample','hash':'test','sha':'c'*40,'gated':False,'private':False,'tags':['language:es','task_categories:summarization','license:cc-by-4.0']}],headers={'Access-Control-Allow-Origin':'*'})
            p.route('https://huggingface.co/api/datasets?*',respond)
            p.goto(BASE+'/tools/find-data/')
            p.locator('#language').select_option('es')
            p.locator('#license').select_option('cc-by-4.0')
            for selector,q,task in (('route','support','text-classification'),('answer','squad','question-answering'),('summarize','news','summarization')):
                p.locator('[data-goal="'+selector+'"]').click()
                expect(p.locator('#keyword')).to_have_value(q)
                expect(p.locator('#task')).to_have_value(task)
                expect(p.locator('#language')).to_have_value('es')
                expect(p.locator('#license')).to_have_value('cc-by-4.0')
                expect(p.locator('#status')).to_contain_text('No request has been sent yet.')
                assert requests==[]
            expect(p.locator('#goal-note')).to_contain_text('rights to both')
            p.locator('#keyword').fill('science news')
            p.locator('#submit').click()
            expect(p.locator('#results li')).to_have_count(1)
            assert len(requests)==1
            url=urlsplit(requests[0]);q=parse_qs(url.query)
            assert url.netloc=='huggingface.co' and set(q)=={'search','filter','full','limit'}
            assert q['search']==['science news'] and set(q['filter'])=={'language:es','task_categories:summarization','license:cc-by-4.0'}
            expect(p.locator('#results li')).to_contain_text('Use permission: not verified')
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    print('2 finder goal personas passed: no request before Search, editable filters, safe handoff')
