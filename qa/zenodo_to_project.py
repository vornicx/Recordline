"""Researcher: discovery transfers only a canonical reference, then an explicitly approved local file."""
import io,json,os,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
def take(p,sel):
    with p.expect_download() as e: p.locator(sel).click()
    return Path(e.value.path()).read_bytes()
def row(q,a):
    return {'name':'fictional.jsonl','mimeType':'application/x-ndjson','buffer':(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]})+'\n').encode()}
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   for tool in ('finder','sources'):
    if os.getenv('RECORDLINE_PUBLIC_'+tool.upper()+'_FILE'):
     asset=Path(os.environ['RECORDLINE_PUBLIC_'+tool.upper()+'_FILE']).read_bytes()
     def serve(body):
      return lambda route:route.fulfill(body=body,content_type='text/html')
     path='find-data' if tool=='finder' else tool
     ctx.route(base+'/tools/'+path+'/**',serve(asset))
   reqs=[]
   ctx.on('request',lambda r:reqs.append(r.url) if r.url.startswith(('https://','http://')) and not r.url.startswith(base+'/') else None)
   ctx.route('https://zenodo.org/api/records?*',lambda route:route.fulfill(json={'hits':{'hits':[{'id':918273645,'metadata':{'title':'Fictional research catalog item','access_right':'open','resource_type':{'type':'dataset'},'license':{'id':'cc-by-4.0'}},'links':{'html':'https://example.invalid/ignore'},'files':[{'key':'never-download.txt'}]}]}},headers={'Access-Control-Allow-Origin':'*'}))
   p=ctx.new_page();p.goto(base+'/tools/find-data/')
   p.locator('#provider').select_option('zenodo');p.locator('#keyword').fill('imaginary museum');p.locator('#submit').click()
   p.locator('#results').get_by_role('button',name='Shortlist Zenodo record 918273645').click()
   p.reload()
   p.locator('#shortlist').get_by_role('link',name='Record this source').click()
   p.wait_for_url('**/#zenodo=918273645')
   expect(p.locator('#reference')).to_have_value('https://zenodo.org/records/918273645')
   expect(p.locator('#label')).to_have_value('Zenodo record 918273645')
   expect(p.locator('#kind')).to_have_value('public')
   expect(p.locator('#license')).to_have_value('')
   expect(p.locator('#allow')).not_to_be_checked()
   expect(p.locator('#counts')).to_have_text('0 training · 0 evaluation')
   assert p.locator('#file').evaluate('el=>el.files.length')==0
   assert len(reqs)==1
   ctx.set_offline(True)
   p.locator('#group').fill('Fictional archive')
   p.locator('#file').set_input_files(row('Where is the imaginary ward?','By the blue gate.'))
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#status')).to_contain_text('Enter the source license')
   expect(p.locator('#rows > li')).to_have_count(0)
   p.locator('#license').fill('Fictional QA permission')
   p.locator('#allow').check();p.locator('#add').click()
   expect(p.locator('#status')).to_have_text('Source added.')
   p.locator('#kind').select_option('synthetic');p.locator('#label').fill('Independent evaluation')
   p.locator('#reference').fill('');p.locator('#group').fill('Fictional eval')
   p.locator('#purpose').select_option('eval')
   p.locator('#file').set_input_files(row('When is the imaginary pavilion open?','On Thursdays.'))
   p.locator('#allow').check();p.locator('#add').click()
   project=json.loads(take(p,'#bundle'))
   assert project['sources'][0]['reference']=='https://zenodo.org/records/918273645'
   assert project['sources'][0]['license']=='Fictional QA permission'
   with zipfile.ZipFile(io.BytesIO(take(p,'#snapshot'))) as z:
    assert all(len(z.read(x).splitlines())==1 for x in ('train.jsonl','eval.jsonl'))
    assert b'zenodo.org' not in z.read('train.jsonl')
   assert len(reqs)==1 and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   ctx.set_offline(False)
   for frag in ('zenodo=001','zenodo=918273645&zenodo=2','zenodo=918273645&hf=public/demo','zenodo=https%3A%2F%2Fexample.invalid'):
    p.goto(base+'/tools/sources/?negative='+frag.split('=')[1].split('&')[0]+'#'+frag)
    expect(p.locator('#reference')).to_have_value('')
    expect(p.locator('#kind')).to_have_value('own')
   print('Zenodo shortlist to authorized local file, private provenance, invalid refs rejected:',width,flush=True)
