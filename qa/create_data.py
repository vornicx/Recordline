"""Mobile/browser tests of the local authoring tool; no real user data."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.getenv('RECORDLINE_QA_URL','http://127.0.0.1:4393')
ROUTE='/tools/create-data/'
def download(p,selector):
    with p.expect_download() as e: p.locator(selector).click()
    return [json.loads(line)['messages'] for line in Path(e.value.path()).read_text().splitlines()]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':412,'height':920},is_mobile=True,has_touch=True)
    ctx.set_default_timeout(2200)
    requests=[];errors=[]
    ctx.on('request',lambda r:requests.append(r.url))
    p=ctx.new_page();p.on('pageerror',lambda error:errors.append(str(error)))
    p.goto(BASE+ROUTE)
    original_requests=len(requests)
    ctx.set_offline(True)
    expect(p.locator('#train')).to_be_disabled()
    p.locator('#sample').click()
    expect(p.locator('#counts')).to_have_text('3 training · 3 evaluation · 6 to review')
    expect(p.locator('#eval')).to_be_disabled()
    expect(p.locator('#rows li').first).to_contain_text('Synthetic template')
    for i in range(1,7): p.get_by_role('button',name=f'Mark reviewed example {i}',exact=True).click()
    expect(p.locator('#train')).to_be_enabled()
    train,ev=download(p,'#train'),download(p,'#eval')
    assert len(train)==len(ev)==3
    assert {x[1]['content'] for x in train}=={'billing','returns','technical'}
    assert {x[1]['content'] for x in ev}=={'shipping','account','unknown'}
    assert not ({x[0]['content'] for x in train}&{x[0]['content'] for x in ev})
    p.get_by_role('button',name='Edit example 1',exact=True).click()
    expect(p.locator('#train')).to_be_disabled()
    p.locator('#answer').fill('invoice')
    p.locator('#save').click()
    expect(p.locator('#counts')).to_contain_text('1 to review')
    p.get_by_role('button',name='Mark reviewed example 1',exact=True).click()
    assert download(p,'#train')[0][1]['content']=='invoice'
    def add(q,group,split):
        p.locator('#question').fill(q);p.locator('#answer').fill('test label');p.locator('#group').fill(group);p.locator('#split').select_option(split);p.locator('#save').click()
    add('A second delivery-address message for the test.','FICTIONAL delivery address','train')
    expect(p.locator('#draft-status')).to_contain_text('already used in the other set')
    add('Where do I find the receipt for the fictional desk now?','another-group','eval')
    expect(p.locator('#draft-status')).to_contain_text('very similar question')
    add('How can I set a new PIN on the practice reader?','pin-change','eval')
    expect(p.locator('#counts')).to_contain_text('4 evaluation')
    expect(p.locator('#rows li').last).to_contain_text('Written in this project')
    p.get_by_role('button',name='Remove example 7',exact=True).click()
    expect(p.locator('#counts')).to_contain_text('3 evaluation')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    assert all(r.startswith('blob:') for r in requests[original_requests:]),requests
    print('Local dataset authoring on 412 px: generated/written, review lock, exports, edit/review again, group and near-question blocking, no HTTP — PASS.')
