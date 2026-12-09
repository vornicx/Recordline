"""Research persona: discover public metadata, never download files."""
import os
from urllib.parse import parse_qs,urlsplit,urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
LIVE=os.getenv('ZENODO_LIVE')=='1'

def rec(i,title,access='open',kind='dataset'):
    return {'id':i,'metadata':{'title':title,'access_right':access,'resource_type':{'type':kind},'license':{'id':'cc-by-4.0'}},'links':{'html':'https://example.invalid/ignore'},'files':[{'key':'never-download.txt'}]}

with sync_playwright() as pw:
    env=urlparse(os.getenv('HTTPS_PROXY',''))
    proxy={'server':env.scheme+'://'+env.netloc,'bypass':'127.0.0.1,localhost'} if LIVE and env.netloc else None
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'],proxy=proxy)
    for size in ((1440,) if LIVE else (412,1440)):
        with browser.new_context(viewport={'width':size,'height':920},is_mobile=size==412,has_touch=size==412,ignore_https_errors=bool(proxy)) as ctx:
            p=ctx.new_page()
            p.set_default_timeout(16000 if LIVE else 4000)
            outgoing=[]
            p.on('request',lambda r:outgoing.append(r) if r.url.startswith(('https://zenodo.org/','https://huggingface.co/')) else None)
            if not LIVE:
                p.route('https://zenodo.org/api/records?*',lambda route:route.fulfill(json={'hits':{'hits':[rec(12,'QA open corpus'),rec(13,'restricted','restricted'),rec(14,'not a dataset',kind='publication'),rec('15/path','invalid id'),rec(16,'<img src=x onerror=alert(1)>'),rec(12,'duplicate')] }},headers={'Access-Control-Allow-Origin':'*'}))
            p.goto(BASE+'/tools/find-data/')
            p.locator('#language').select_option('es')
            p.locator('#provider').select_option('zenodo')
            expect(p.locator('#language')).to_be_hidden()
            expect(p.locator('#connection')).to_contain_text('Only the topic')
            assert not outgoing
            p.locator('#submit').click()
            expect(p.locator('#status')).to_have_text('Enter a research topic first.')
            assert not outgoing
            p.locator('#keyword').fill('sentiment')
            p.locator('#submit').click()
            result=p.locator('#results li').first
            expect(result).to_be_visible(timeout=17000)
            expect(result).to_contain_text('Use permission: not verified')
            assert len(outgoing)==1 and outgoing[0].method=='GET'
            assert parse_qs(urlsplit(outgoing[0].url).query)=={'q':['sentiment'],'type':['dataset'],'size':['8']}
            assert 'cookie' not in outgoing[0].all_headers() and 'referer' not in outgoing[0].all_headers()
            href=result.get_by_text('Read Zenodo record').get_attribute('href')
            assert href.startswith('https://zenodo.org/records/') and href.rsplit('/',1)[1].isdigit()
            if not LIVE:
                expect(p.locator('#results li')).to_have_count(2)
                expect(result).to_contain_text('QA open corpus')
                expect(p.locator('#results img')).to_have_count(0)
            print(size,p.locator('#results li').count(),href)
            result.get_by_role('button',name='Shortlist Zenodo record '+href.rsplit('/',1)[1]).click()
            expect(p.locator('#shortlist li')).to_have_count(1)
            p.reload()
            expect(p.locator('#shortlist li')).to_have_count(1)
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            p.locator('#provider').select_option('zenodo')
            p.get_by_role('button',name='Answer questions').click()
            expect(p.locator('#provider')).to_have_value('hf')
            expect(p.locator('#task')).to_have_value('question-answering')
            assert len(outgoing)==1
