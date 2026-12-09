"""Company/researcher: publish reviewed credits beside a ZIP without sharing the draft."""
import hashlib,io,json,os,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
def take(p,selector):
 with p.expect_download() as e:p.locator(selector).click()
 d=e.value;return d.suggested_filename,Path(d.path()).read_bytes()
def add(p,name,kind,ref,license,split,q):
 p.locator('#label').fill(name);p.locator('#group').fill('Internal group · '+name)
 p.locator('#kind').select_option(kind);p.locator('#purpose').select_option(split);p.locator('#reference').fill(ref)
 if kind=='public':p.locator('#license').fill(license)
 b=(json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':'Private fictional answer to '+q}]})+'\n').encode()
 p.locator('#file').set_input_files({'name':'internal-only.jsonl','mimeType':'application/x-ndjson','buffer':b})
 p.locator('#allow').check();p.locator('#add').click();expect(p.locator('#status')).to_have_text('Source added.')
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
   ctx.set_default_timeout(12000);p=ctx.new_page();check=ctx.new_page()
   p.goto(base+'/tools/sources/#source-credits');check.goto(base+'/tools/sources/#verify-zip')
   req=[];errors=[];p.on('pageerror',lambda e:errors.append(str(e)));ctx.on('request',lambda r:req.append(r.url));ctx.set_offline(True)
   field=p.locator('#credit-text');button=p.locator('#credit-download');consent=p.locator('#credit-allow')
   expect(field).to_be_disabled()
   add(p,'Internal project label A','public','https://zenodo.org/records/16669858','Private source note - do not share','train','How did the fictional archive start?')
   add(p,'Internal project label B','own','https://zenodo.org/records/918273645','','eval','When is the imaginary pavilion open?')
   add(p,'Internal project label C','public','https://zenodo.org/records/444444?note=internal','Private note B','train','How do synthetic data credits work?')
   pinned='https://huggingface.co/datasets/neurocheckout-ai/synthetic-ecommerce-support-intents/tree/9348de8280f3dc75537cdd1e9fb61e23a6efec0a'
   add(p,'Internal project label D','public',pinned,'Private provider note','train','Can I track a fictional parcel?')
   add(p,'Internal project label E','public',pinned,'Private duplicate-link note','eval','What is the fictional warranty?')
   add(p,'Unpinned label','public','https://huggingface.co/datasets/demo/synthetic/tree/main','Private note','train','When is pickup available?')
   name,blob=take(p,'#snapshot')
   with zipfile.ZipFile(io.BytesIO(blob)) as z:
    assert z.namelist()==['train.jsonl','eval.jsonl','manifest.json'];m=json.loads(z.read('manifest.json'))
    assert [len(z.read(n).splitlines()) for n in ('train.jsonl','eval.jsonl')]==[4,2]
   expect(field).to_be_enabled();expect(field).to_have_value('');expect(button).to_be_disabled()
   consent.check();expect(button).to_be_disabled()
   p.locator('#credit-links').click();p.locator('#credit-links').click()
   expect(field).to_have_value('https://zenodo.org/records/16669858\n'+pinned)
   expect(consent).not_to_be_checked()
   credit='Example citation: QuerIA, Badenes-Olmedo & Eyzaguirre-Barreda.\nhttps://zenodo.org/records/16669858\nCC BY 4.0: https://creativecommons.org/licenses/by/4.0/\nChanges: selected and formatted questions.'
   field.fill(credit);expect(button).to_be_disabled()
   consent.check();field.fill(credit+'\nFormatting only.');expect(button).to_be_disabled()
   field.fill(credit);consent.check()
   txtfile,data=take(p,'#credit-download')
   expected='Recordline source credits\nSnapshot ID: '+m['snapshot_id']+'\n\n'+credit+'\n'
   assert data.decode()==expected and txtfile==f"recordline-credits-{m['snapshot_id'][:12]}.txt"
   assert take(p,'#snapshot')[1]==blob
   check.locator('#verify-archive').set_input_files({'name':name,'mimeType':'application/zip','buffer':blob})
   check.locator('#expected-snapshot').fill(m['snapshot_id']);check.locator('#check-archive').click()
   expect(check.locator('#zip-status')).to_contain_text('ZIP matches the expected snapshot.')
   p.get_by_role('button',name='Remove Internal project label A',exact=True).click()
   expect(field).to_be_disabled();expect(field).to_have_value('');expect(consent).not_to_be_checked()
   for label in ('Internal project label D','Internal project label E'):
    p.get_by_role('button',name='Remove '+label,exact=True).click()
   take(p,'#snapshot');expect(p.locator('#credit-links')).to_be_hidden()
   assert not req and not errors and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Source credits: explicit opt-in, exact text, no internal metadata, unchanged snapshot',width,flush=True)
