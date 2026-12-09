"""Public metadata only, shortlisting across queries and returning in the same browser."""
import json,os
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
KEY='recordline.public-dataset-shortlist.v1'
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
                q=parse_qs(urlsplit(route.request.url).query)['search'][0]
                rev={'shortlist alpha':'a','shortlist beta':'b','shortlist gamma':'c'}[q]
                name='second' if q=='shortlist beta' else 'first'
                route.fulfill(json=[{'id':'qa/'+name,'sha':rev*40,'gated':False,'private':False,'tags':['license:cc-by-4.0','language:es','task_categories:text-classification']}],headers={'Access-Control-Allow-Origin':'*'})
            p.route('https://huggingface.co/api/datasets?*',respond)
            p.goto(BASE+'/tools/find-data/')
            expect(p.locator('#shortlist-status')).to_have_text('No datasets shortlisted yet.')
            for q in ('shortlist alpha','shortlist beta','shortlist gamma'):
                p.locator('#keyword').fill(q)
                p.locator('#submit').click()
                b=p.locator('#results button[data-candidate-key]')
                expect(b).to_have_count(1)
                expect(b).to_have_attribute('aria-pressed','false')
                b.click()
                expect(b).to_have_attribute('aria-pressed','true')
            assert len(requests)==3
            expect(p.locator('#shortlist li')).to_have_count(3)
            assert len(set(p.locator('#shortlist a').filter(has_text='Browse files').evaluate_all('(links)=>links.map(a=>a.href)')))==3
            raw=p.evaluate('(key)=>localStorage.getItem(key)',KEY)
            saved=json.loads(raw)
            assert len(saved)==3 and all(set(x)=={'id','sha','licenses','languages','tasks'} for x in saved)
            assert 'shortlist alpha' not in raw
            p.reload()
            expect(p.locator('#shortlist li')).to_have_count(3)
            expect(p.locator('#results li')).to_have_count(0)
            candidate=p.locator('#shortlist li').filter(has_text='qa/second')
            expect(candidate).to_contain_text('Use permission: not verified')
            expect(candidate.get_by_text('Record this source')).to_have_attribute('href','/tools/sources/#hf=qa%2Fsecond&rev='+'b'*40)
            candidate.get_by_role('button',name='Remove qa/second at revision bbbbbbbb',exact=True).click()
            expect(p.locator('#shortlist li')).to_have_count(2)
            p.reload()
            expect(p.locator('#shortlist li')).to_have_count(2)
            assert len(requests)==3 and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    print('2 shortlist personas passed: explicit local save, distinct pinned revisions, reload and remove, metadata only')
