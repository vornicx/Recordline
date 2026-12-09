"""Researcher and mobile beginner: organize a local project without changing exports."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
def get(page,selector):
    with page.expect_download() as e: page.locator(selector).click()
    return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    for size in (412,1440):
        with browser.new_context(viewport={'width':size,'height':920},is_mobile=size==412,has_touch=size==412) as ctx:
            ctx.set_default_timeout(3700)
            p=ctx.new_page()
            p.goto(BASE+'/tools/sources/')
            ctx.set_offline(True)
            expect(p.locator('#source-filters')).to_be_hidden()
            p.locator('#examples').click()
            initial=get(p,'#bundle')
            p.locator('#source-split').select_option('eval')
            expect(p.locator('#rows li')).to_have_count(1)
            expect(p.locator('#rows li')).to_contain_text('Fictional evaluation tickets')
            p.locator('#rows summary').click()
            expect(p.locator('#rows li')).to_contain_text('Reference: Recordline sample')
            expect(p.locator('#counts')).to_have_text('2 training · 2 evaluation')
            assert get(p,'#bundle')==initial
            p.locator('#source-query').fill('demo-training')
            expect(p.locator('#source-results')).to_contain_text('No matching sources')
            p.locator('#source-split').select_option('')
            expect(p.locator('#rows li')).to_have_count(1)
            expect(p.locator('#rows li')).to_contain_text('Fictional training tickets')
            p.locator('#source-query').fill('recordline sample')
            expect(p.locator('#rows li')).to_have_count(2)
            assert get(p,'#bundle')==initial
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    print('2 source organization personas passed; local filter, provenance and unchanged exports')
