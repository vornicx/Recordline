"""One-at-a-time source inspection and private cross-split conflict diagnosis."""
import json, os
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
BASE=os.environ['RECORDLINE_QA_URL']
def add(p,name,group,split,samples):
    p.locator('#label').fill(name)
    p.locator('#group').fill(group)
    p.locator('#purpose').select_option(split)
    rows=[{'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]} for q,a in samples]
    p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':('\n'.join(map(json.dumps,rows))+'\n').encode()})
    p.locator('#allow').check()
    p.locator('#add').click()
    expect(p.locator('#status')).to_have_text('Source added.')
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
            add(p,'Synthetic training','Training batch','train',[('Fictional package for your desk?','Fictional answer 1.'),('Where is the demo lamp?', 'Fictional reference 2.')])
            add(p,'Synthetic eval','Eval batch','eval',[('WHERE IS THE DEMO LAMP', '<b>Review this example as text.</b>'),('Can I return this sample?', 'x'*12001)])
            expect(p.locator('#bundle')).to_be_disabled()
            expect(p.locator('#example-view')).to_be_hidden()
            expect(p.locator('#example-question')).to_be_empty()
            p.locator('#source-split').select_option('train')
            p.get_by_role('button',name='Inspect Synthetic eval (Eval batch), example 1',exact=True).click()
            expect(p.locator('#example-heading')).to_be_focused()
            expect(p.locator('#example-position')).to_have_text('Example 1 of 2 · Evaluation · Eval batch')
            expect(p.locator('#example-answer')).to_have_text('<b>Review this example as text.</b>')
            expect(p.locator('#example-answer b')).to_have_count(0)
            expect(p.locator('#example-prev')).to_be_disabled()
            p.locator('#example-next').click()
            expect(p.locator('#example-question')).to_have_text('Can I return this sample?')
            expect(p.locator('#example-truncated')).to_be_visible()
            assert len(p.locator('#example-answer').text_content())==12000
            expect(p.locator('#example-next')).to_be_disabled()
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            p.locator('#example-close').click()
            expect(p.locator('#example-answer')).to_be_empty()
            expect(p.get_by_role('button',name='Inspect Synthetic eval (Eval batch), example 1',exact=True)).to_be_focused()
            p.get_by_role('button',name='Inspect Synthetic training (Training batch), example 2',exact=True).click()
            expect(p.locator('#example-question')).to_have_text('Where is the demo lamp?')
            p.keyboard.press('Escape')
            expect(p.locator('#example-view')).to_be_hidden()
            p.get_by_role('button',name='Inspect examples from Synthetic training',exact=True).click()
            expect(p.locator('#example-position')).to_have_text('Example 1 of 2 · Training · Training batch')
            expect(p.locator('#bundle')).to_be_disabled()
            p.get_by_role('button',name='Remove Synthetic training',exact=True).click()
            expect(p.locator('#example-view')).to_be_hidden()
            expect(p.locator('#example-answer')).to_be_empty()
    print('2 source inspection scenarios passed: real row navigation, split conflict links, clear on close/removal, export remains locked')
