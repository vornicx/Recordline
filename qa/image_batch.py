"""Novice and researcher: label only unedited rows of the latest successful image batch."""
import hashlib,io,json,os,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from PIL import Image,ImageDraw,PngImagePlugin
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
base=os.environ['RECORDLINE_QA_URL']
def take(p):
 with p.expect_download() as e:p.locator('#export').click()
 return Path(e.value.path()).read_bytes()
def pick(p,items,count):
 p.locator('#images').set_input_files(items)
 expect(p.locator('#import-status')).to_contain_text(f'{count} added')
def manually(p,ident):
 return p.get_by_role('textbox',name=f'Class for image {ident}',exact=True)
def split(p,ident):
 return p.get_by_role('combobox',name=f'Set for image {ident}',exact=True)
def fill_batch(p,label,part,n,must_test=False):
 p.get_by_text('Label the last import together',exact=True).click()
 f=p.locator('#batch-label');s=p.locator('#batch-set');a=p.locator('#batch-apply')
 expect(p.locator('#batch-scope')).to_contain_text(f'{n} unedited')
 expect(s).to_have_value('');expect(f).to_have_value('')
 if must_test:
  f.fill('Bad Label');s.select_option(part)
  expect(a).to_be_disabled();expect(p.locator('#batch-invalid')).to_be_visible()
  s.select_option('')
 f.fill(label);expect(a).to_be_disabled()
 s.select_option(part);expect(a).to_have_text(f'Apply to {n} images')
 a.click();expect(p.locator('#batch-status')).to_contain_text(f'Assigned {label} to {n}')
 expect(p.locator('#image-batch')).to_be_hidden()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width!=1440,has_touch=width!=1440,accept_downloads=True) as ctx:
   ctx.set_default_timeout(12000)
   p=ctx.new_page();full=ctx.new_page()
   for page in [p,full]:page.goto(base+'/tools/images/')
   net=[];errors=[]
   ctx.on('request',lambda r:net.append(r.url) if r.url.startswith(('http://','https://')) else None)
   for page in [p,full]:page.on('pageerror',lambda e:errors.append(str(e)))
   ctx.set_offline(True)
   expect(p.locator('#image-batch')).to_be_hidden()
   pick(p,[upload(0),upload(1)],2)
   manually(p,1).fill('prior');manually(p,2).fill('prior')
   pick(p,[upload(2),upload(3),upload(4),upload(5)],4)
   manually(p,3).fill('handpicked');split(p,4).select_option('eval')
   fill_batch(p,'circle','train',2,True)
   expect(manually(p,1)).to_have_value('prior');expect(manually(p,2)).to_have_value('prior');expect(manually(p,3)).to_have_value('handpicked')
   expect(manually(p,4)).to_have_value('');expect(split(p,4)).to_have_value('eval')
   expect(manually(p,5)).to_have_value('circle');expect(manually(p,6)).to_have_value('circle')
   expect(manually(p,5)).to_be_focused()
   manually(p,4).fill('circle')
   d=upload(2);d['name']='same-image.png'
   pick(p,[d,upload(6)],2)
   fill_batch(p,'handpicked','eval',2)
   expect(p.locator('#blockers')).to_contain_text('Remove duplicate copies')
   expect(p.locator('#export')).to_be_disabled()
   p.get_by_role('button',name='Remove image 7',exact=True).click()
   expect(p.locator('#export')).to_be_enabled()
   with zipfile.ZipFile(io.BytesIO(take(p))) as z:
    m=json.loads(z.read('manifest.json'))
    assert m['counts']=={'train':5,'eval':2}
   for cls,label in enumerate(groups):
    for part,ids in [('train',range(cls*10,cls*10+8)),('eval',range(cls*10+8,cls*10+10))]:
     pick(full,[upload(i,'PNG' if i==0 else None) for i in ids],len(ids));fill_batch(full,label,part,len(ids))
   expect(full.locator('#counts')).to_have_text('32 training · 8 evaluation · 0 unlabeled')
   body=take(full)
   with zipfile.ZipFile(io.BytesIO(body)) as z:
    assert z.testzip() is None
    m=json.loads(z.read('manifest.json'));assert m['counts']=={'train':32,'eval':8} and set(m['classes'])==set(groups)
    index=0
    for cls in groups:
     for part,num in [('train',8),('eval',2)]:
      for row in m['images'][index:index+num]:
       assert row['label']==cls and row['split']==part
       assert row['sha256']==hashlib.sha256(z.read(row['path'])).hexdigest()
      index+=num
   assert not net and not errors
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and full.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('40 images assigned in 8 batches; old/manual rows preserved; cross-split duplicate blocked:',width,hashlib.sha256(body).hexdigest(),flush=True)
