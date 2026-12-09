"""Private Recordline image classification regression: deterministic geometric fixtures."""
import io,json,os,time,zipfile,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,PngImagePlugin
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ['URL']
groups=['circle','square','triangle','cross']
def picture(i,fmt='PNG',tag=0):
 cls=i//10
 img=Image.new('RGB',(84,82),(225,232,248))
 d=ImageDraw.Draw(img);shift=(i%10)
 xy=(15+shift,12+shift,61+shift,58+shift)
 color=(20+12*i%180,92+9*i%96,135+(3*i)%116)
 if cls==0:d.ellipse(xy,fill=color)
 elif cls==1:d.rectangle(xy,fill=color)
 elif cls==2:d.polygon([(15+shift,60),(38+shift,12+shift),(66+shift,60)],fill=color)
 elif cls==3:
  d.rectangle((15+shift,33,65+shift,46),fill=color);d.rectangle((35+shift,12,47+shift,68),fill=color)
 d.point((6+i,5),fill=(i,30,70))
 b=io.BytesIO()
 extra={}
 if fmt=='PNG':
  meta=PngImagePlugin.PngInfo();meta.add_text('Comment',f'FictionalQA-Metadata-{tag}');extra['pnginfo']=meta
 img.save(b,format=fmt,**extra)
 return b.getvalue()
def upload(i,fmt=None,tag=0):
 fmt=fmt or ['PNG','JPEG','WEBP'][i%3]
 ext={'PNG':'png','JPEG':'jpg','WEBP':'webp'}[fmt]
 return {'name':f'local-private-name-{i}.{ext}','mimeType':'image/'+fmt.lower(),'buffer':picture(i,fmt,tag)}
def grab(p):
 with p.expect_download() as e:p.locator('#export').click()
 return Path(e.value.path()).read_bytes()
payload=[upload(i,'PNG' if i==0 else None) for i in range(39)]
payload += [dict(upload(0,'PNG',1),name='copy-with-different-metadata.png'),upload(39)]
bad=dict(name='broken.png',mimeType='image/png',buffer=b'not an image')
assert payload[0]['buffer']!=payload[39]['buffer']
result=[]
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width==412,has_touch=width==412,accept_downloads=True) as ctx:
   ctx.route(BASE+'/tools/images/**',lambda r:r.fulfill(body=(ROOT/'public/tools/images/index.html').read_bytes(),content_type='text/html'))
   p=ctx.new_page();p.goto(BASE+'/tools/images/');ctx.set_default_timeout(12000)
   requests=[];errors=[]
   p.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http://','https://')) else None)
   p.on('pageerror',lambda e:errors.append(str(e)))
   ctx.set_offline(True)
   t0=time.monotonic()
   f=p.locator('#images');f.set_input_files([bad]+payload)
   expect(p.locator('#import-status')).to_contain_text('40 added · 2 not added.')
   status=p.locator('#import-status').inner_text()
   explicit_limit_reported='1 over the 40-image limit.' in status
   assert explicit_limit_reported and 'broken.png:' in status
   expect(p.locator('#rows li')).to_have_count(40)
   expect(p.locator('#duplicate-1')).to_be_visible()
   expect(p.locator('#duplicate-40')).to_be_visible()
   expect(p.locator('#blockers')).to_contain_text('Remove duplicate copies')
   expect(p.locator('#export')).to_be_disabled()
   p.get_by_role('button',name='Remove image 40').click()
   f.set_input_files(upload(39));expect(p.locator('#import-status')).to_contain_text('1 added.')
   expect(p.locator('#rows li')).to_have_count(40)
   expected={}
   for i in range(40):
    ident=i+1 if i<39 else 41
    label=groups[i//10]; split='eval' if i%10>=8 else 'train'
    p.get_by_role('textbox',name=f'Class for image {ident}',exact=True).fill(label)
    if split=='eval':p.get_by_role('combobox',name=f'Set for image {ident}',exact=True).select_option('eval')
    expected[f'{split}/{label}/image-{ident:03}.png']=(split,label)
   expect(p.locator('#counts')).to_have_text('32 training · 8 evaluation · 0 unlabeled')
   p.get_by_role('textbox',name='Class for image 41',exact=True).fill('unseen')
   expect(p.locator('#export')).to_be_disabled();expect(p.locator('#blockers')).to_contain_text('Every evaluation class needs a training image')
   p.get_by_role('textbox',name='Class for image 41',exact=True).fill('cross')
   a=grab(p);assert a==grab(p)
   with zipfile.ZipFile(io.BytesIO(a)) as z:
    assert z.testzip() is None
    m=json.loads(z.read('manifest.json'))
    assert m['counts']=={'train':32,'eval':8} and set(m['classes'])==set(groups)
    assert set(z.namelist())==set(expected)|{'manifest.json'}
    splits={'train':set(),'eval':set()}
    for row in m['images']:
     data=z.read(row['path']); assert expected[row['path']]==(row['split'],row['label']);assert row['sha256']==hashlib.sha256(data).hexdigest()
     splits[row['split']].add(row['sha256'])
     assert b'FictionalQA-Metadata' not in data and b'local-private-name' not in data
     with Image.open(io.BytesIO(data)) as img:assert img.format=='PNG' and img.size==(84,82) and not img.getexif()
    assert len(splits['train'])==32 and len(splits['eval'])==8 and not (splits['train']&splits['eval'])
   assert b'local-private-name' not in a and not requests and not errors
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   run=dict(width=width,imported=40,training=32,evaluation=8,classes=4,network_after_load=len(requests),archive_sha256=hashlib.sha256(a).hexdigest(),explicit_limit_message_on_mixed_failure=explicit_limit_reported,script_time_seconds=round(time.monotonic()-t0,2))
   print(run,flush=True);result.append(run)
assert result[0]['archive_sha256']==result[1]['archive_sha256']
Path(os.environ['RESULT_PATH']).write_text(json.dumps(result,indent=2)+'\n')
