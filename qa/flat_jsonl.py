"""Browser QA: map flat JSONL; don't silently flatten existing chats or malformed input."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
save_to=os.getenv('TRIAGE_OUTPUT_DIR')
def data(*rows):
 return ('\n'.join(json.dumps(x,ensure_ascii=False) for x in rows)+'\n').encode()
def attach(p,name,buffer):
 p.locator('#rl-files').set_input_files({'name':name,'mimeType':'application/x-ndjson','buffer':buffer})
def open_prep(ctx):
 p=ctx.new_page()
 asset=os.getenv('RECORDLINE_PUBLIC_PREP_FILE')
 if asset:
  contents=Path(asset).read_bytes()
  p.route(BASE+'/tools/prepare/',lambda x:x.fulfill(body=contents,content_type='text/html'))
 p.goto(BASE+'/tools/prepare/#app')
 ctx.set_offline(True)
 return p
def add_and_map(p,name,buffer,n):
 attach(p,name,buffer)
 expect(p.locator('#rl-panel')).to_contain_text('Choose the two JSONL fields before reviewing.')
 expect(p.locator('#rl-panel')).to_contain_text('0 records found')
 p.get_by_role('button',name='Map columns for '+name,exact=True).click()
 expect(p.locator('#rl-map-title')).to_have_text('Map JSONL fields')
 expect(p.locator('#rl-map-name')).to_contain_text(f'{n:,} records')
 p.locator('#rl-map-user').select_option(label='text')
 p.locator('#rl-map-assistant').select_option(label='category')
 p.locator('#rl-map-submit').click()
 expect(p.locator('#rl-panel')).to_contain_text(f'{n:,} records found')
 p.locator('#rl-panel [data-action="to-1"]').click()
 p.locator('#workbench [data-step="3"]').click()
def dl(p):
 with p.expect_download() as e: p.locator('#rl-panel [data-action="train"]').click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   ctx.set_default_timeout(10000)
   p=open_prep(ctx)
   samples=data({'text':'¿Cómo abro una factura?','category':'billing','urgency':'medium','id':1},{'text':'La pantalla de esta lámpara está negra.','category':'technical','id':2},{'text':'Petición ficticia sin etiqueta','category':None})
   add_and_map(p,'categorias.jsonl',b'\xef\xbb\xbf'+samples,3)
   expect(p.locator('#rl-panel [data-action="train"]')).to_be_disabled()
   p.locator('#rl-panel [data-action="to-2"]').click()
   p.locator('#rl-panel [data-action="exclude"]').click()
   p.locator('#workbench [data-step="3"]').click()
   out=[json.loads(line)['messages'] for line in dl(p).splitlines()]
   assert [x[1]['content'] for x in out]==['billing','technical']
   assert out[0][0]['content']=='¿Cómo abro una factura?'
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412) as ctx:
   ctx.set_default_timeout(5000)
   p=open_prep(ctx)
   strings=data({'text':'Synthetic customer asks for a lamp','category':'technical'})
   blobs={
    'mixed.jsonl':strings+data({'messages':[{'role':'user','content':'Synthetic structured question'},{'role':'assistant','tool_calls':[{'id':'fictional'}]}]}),
    'bad-row.jsonl':strings+b'{not json}\n',
    'encoding.jsonl':strings+b'\xff',
    'nested.jsonl':data({'text':'Test prompt','category':'technical','metadata':{'nested':'unsupported'}})
   }
   for name,blob in blobs.items():
    attach(p,name,blob)
    expect(p.get_by_role('button',name='Remove '+name,exact=True)).to_be_visible()
    expect(p.get_by_role('button',name='Map columns for '+name,exact=True)).to_have_count(0)
   expect(p.locator('#rl-panel')).to_contain_text('not valid UTF-8')
 if os.getenv('TRIAGE_ORIGINAL_DIR'):
  original=Path(os.environ['TRIAGE_ORIGINAL_DIR'])
  for g,n,flags in [('train',1398,1),('val',298,0),('test',304,0)]:
   with br.new_context(viewport={'width':1440,'height':920},accept_downloads=True) as ctx:
    ctx.set_default_timeout(12000)
    p=open_prep(ctx)
    name=g+'.jsonl'
    add_and_map(p,name,(original/name).read_bytes(),n)
    for _ in range(flags):
     expect(p.locator('#rl-panel [data-action="train"]')).to_be_disabled()
     p.locator('#rl-panel [data-action="to-2"]').click()
     expect(p.locator('#rl-panel .notice.flagged').first).to_contain_text('already in the dataset')
     p.locator('#rl-panel [data-action="exclude"]').click()
     p.locator('#workbench [data-step="3"]').click()
    exported=dl(p)
    assert len(exported.splitlines())==n-flags
    oldfile=original/(g+'-prepared.jsonl')
    if oldfile.exists():assert exported==oldfile.read_bytes(),g+' output differs from previously verified CSV route'
    print(f'{g}: {n} raw mapped → {n-flags} Chat JSONL',flush=True)
    if save_to: (Path(save_to)/(g+'.jsonl')).write_bytes(exported)
 print('Flat JSONL browser tests passed (412/1440); known unsupported structure, malformed and bad encoding cannot enter mapper')
