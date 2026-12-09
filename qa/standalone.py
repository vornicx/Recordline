"""Both surfaces derive from one workspace, without shipping the inline notebook offline."""
import json, os, re, tempfile
from pathlib import Path
from urllib.request import urlopen, Request
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ['RECORDLINE_QA_URL']
route=BASE+'/recordline-offline.html'
canonical=(ROOT/'public/tools/prepare/index.html').read_text(encoding='utf-8')
marker=r'<!-- RL_NOTEBOOK_START -->.*?<!-- RL_NOTEBOOK_END -->\n'
expected,n=re.subn(marker,'',canonical,flags=re.S)
assert n==1
with urlopen(route) as r:
 assert r.status==200 and r.headers['X-Robots-Tag']=='noindex, nofollow'
 assert r.headers['Content-Disposition']=='attachment; filename="recordline-offline.html"'
 assert r.headers['Content-Type'].startswith('text/html')
 actual=r.read()
assert actual==expected.encode()
if os.getenv('RECORDLINE_STANDALONE_BASELINE'):assert actual==Path(os.environ['RECORDLINE_STANDALONE_BASELINE']).read_bytes()
with urlopen(Request(route,method='HEAD')) as r:
 assert r.status==200 and not r.read() and r.headers['Content-Disposition'].startswith('attachment;')
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
 path=Path(d)/'recordline-offline.html';path.write_bytes(actual)
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  req=[];err=[];page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http://','https://')) else None);page.on('pageerror',lambda e:err.append(str(e)))
  page.context.set_offline(True)
  page.goto(path.as_uri()+'#app')
  page.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':b'question,answer\nWhere is the map?,At the visitor desk.\n'})
  expect(page.locator('#rl-panel')).to_contain_text('1 records found')
  page.locator('[data-step="3"]').click()
  with page.expect_download() as e:page.locator('#rl-panel [data-action="train"]').click()
  assert json.loads(Path(e.value.path()).read_bytes())=={'messages':[{'role':'user','content':'Where is the map?'},{'role':'assistant','content':'At the visitor desk.'}]}
  assert not req and not err
  page.close()
print('GET and HEAD stable; exact standalone bytes; local import and export at 412/1440.')
