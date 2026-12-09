"""Image Dataset Prep end-to-end. Use IMAGE_TEST_URL for the Worker or localhost."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, PngImagePlugin
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP = os.environ.get('IMAGE_TEST_URL') or (ROOT / 'public/tools/images/index.html').as_uri()

def test_image(color, fmt='PNG', size=(20, 12)):
    image = Image.new('RGB', size, color)
    data = BytesIO()
    opts = {}
    if fmt == 'PNG':
        meta = PngImagePlugin.PngInfo()
        meta.add_text('Comment', 'Fictional marker not for export')
        opts['pnginfo'] = meta
    image.save(data, format=fmt, **opts)
    return data.getvalue()

def upload(name, fmt, data):
    return {'name': name, 'mimeType': 'image/'+fmt, 'buffer': data}

def check_run(browser, size):
    ctx = browser.new_context(viewport={'width':size,'height':900})
    p = ctx.new_page()
    net=[]; errors=[]
    p.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(APP)
    net.clear()
    ctx.set_offline(True)
    expect(p.locator('#export')).to_be_disabled()
    red=test_image('red')
    png=upload('invented-original-red-name.png','png',red)
    p.locator('#images').set_input_files([png, upload('invented-jpeg.jpg','jpeg',test_image('blue','JPEG',size=(1700,20))),
        upload('bad.png','png',b'not an image'), upload('same.png','png',red),
        upload('invented-webp.webp','webp',test_image('green','WEBP'))])
    expect(p.locator('#import-status')).to_contain_text('4 added · 1 not added.')
    assert p.locator('#rows li').count()==4
    expect(p.locator('#counts')).to_have_text('4 training · 0 evaluation · 4 unlabeled')
    expect(p.locator('#duplicate-1')).to_be_visible()
    expect(p.locator('#duplicate-3')).to_be_visible()
    assert p.locator('#image-2 .name').inner_text().endswith('1600 × 19 px')
    for n in (1,2,3,4):
        p.get_by_role('textbox',name=f'Class for image {n}').fill('box')
    p.get_by_role('combobox',name='Set for image 3').select_option('eval')
    expect(p.locator('#export')).to_be_disabled()
    expect(p.locator('#blockers')).to_contain_text('Remove duplicate copies')
    p.get_by_role('button',name='Remove image 3').click()
    expect(p.locator('#export')).to_be_disabled()
    p.get_by_role('combobox',name='Set for image 4').select_option('eval')
    p.get_by_role('textbox',name='Class for image 4').fill('other')
    expect(p.locator('#blockers')).to_contain_text('Every evaluation class needs a training image')
    p.get_by_role('textbox',name='Class for image 4').fill('box')
    expect(p.locator('#export')).to_be_enabled()
    for img in p.locator('#rows img').all():
        assert img.evaluate('el=>el.complete&&el.naturalWidth>0')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    with p.expect_download() as e: p.locator('#export').click()
    raw=Path(e.value.path()).read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None
        m=json.loads(z.read('manifest.json'))
        assert m['schema']=='recordline.image-classification.v1'
        assert m['counts']=={'train':2,'eval':1} and m['classes']==['box']
        assert set(z.namelist())=={'manifest.json','train/box/image-001.png','train/box/image-002.png','eval/box/image-004.png'}
        sizes=[(20,12),(1600,19),(20,12)]
        for row,size in zip(m['images'],sizes):
            data=z.read(row['path'])
            assert sha256(data).hexdigest()==row['sha256']
            assert b'Fictional marker not for export' not in data
            assert 'invented' not in row['path']
            with Image.open(BytesIO(data)) as img:
                assert img.format=='PNG' and img.size==size
        assert m['images'][0]['sha256']!=sha256(red).hexdigest()
    assert not net and not errors,(net,errors)
    ctx.close()

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for width in (412,1440):
            check_run(browser,width)
            print(f'Image classification prep {width}px: 3 formats, rejected invalid file, duplicate gate, separate ZIP and no requests PASS',flush=True)
