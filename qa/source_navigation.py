"""Research persona: exploring tools doesn't discard a paid-down review or a staged file."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
 with p.expect_download() as e: p.locator(sel).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
   if os.getenv('RECORDLINE_PUBLIC_SOURCES_FILE'):
    seen=Path(os.environ['RECORDLINE_PUBLIC_SOURCES_FILE']).read_bytes()
    ctx.route(BASE+'/tools/sources/**',lambda route:route.fulfill(body=seen,content_type='text/html'))
   p=ctx.new_page();p.goto(BASE+'/tools/sources/')
   foreign=[];ctx.on('request',lambda r:foreign.append(r.url) if not r.url.startswith(BASE+'/') else None)
   expect(p.locator('#quick-save')).to_be_hidden()
   p.locator('#examples').click()
   original=take(p,'#snapshot')
   p.locator('#group').fill('Unsubmitted audit')
   row={'messages':[{'role':'user','content':'Synthetic pending item?'},{'role':'assistant','content':'Not yet added.'}]}
   p.locator('#file').set_input_files({'name':'pending.jsonl','mimeType':'application/x-ndjson','buffer':json.dumps(row).encode()+b'\n'})
   p.locator('#allow').check()
   for selector,url in [('#discovery-link','**/tools/find-data/'),('#prepare-link','**/tools/prepare/#app'),('#all-tools','**/tools/')]:
    with ctx.expect_page() as tab: p.locator(selector).click()
    tab.value.wait_for_url(url)
    assert tab.value.evaluate('window.opener === null')
    tab.value.close()
    expect(p.locator('#counts')).to_have_text('2 training · 2 evaluation')
    expect(p.locator('#allow')).to_be_checked()
    assert p.locator('#file').evaluate('el=>el.files.length')==1
   draft=take(p,'#quick-save')
   expect(p.locator('#quick-save-status')).to_have_text('Draft saved locally. Unsubmitted files are not included.')
   assert b'Pending item' not in draft and b'Unsubmitted audit' not in draft and len(json.loads(draft)['sources'])==2
   p.get_by_text('Save or resume your draft',exact=True).click()
   assert draft==take(p,'#save-draft') and original==take(p,'#snapshot')
   assert not foreign and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Search, Prep, tools preserve open workspace; quick draft equals existing save:',width,flush=True)
