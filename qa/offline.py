"""Run directly against the extracted browser-only ZIP with the network disabled."""
import json, os, sys, tempfile, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
    with zipfile.ZipFile(sys.argv[1]) as z:
        assert set(z.namelist())=={'START.html','OPEN-ME.txt','guided.html','sources.html','prepare.html','lab.html','planner.html','images.html','create-data.html'}
        z.extractall(d)
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox'])
    ctx=browser.new_context(offline=True,viewport={'width':1366,'height':900})
    attempts=[];ctx.on('request',lambda r:attempts.append(r.url) if r.url.startswith(('http://','https://')) else None)
    page=ctx.new_page()
    page.goto((Path(d)/'START.html').as_uri())
    page.get_by_role('link',name='Start with the guided project').click()
    page.locator('#sample').click()
    page.locator('#to-three').click()
    page.locator('#fit').click()
    expect(page.locator('#result-panel')).to_be_visible()
    example='Mi paquete sigue en tránsito y quiero saber dónde está.'
    page.locator('#trytext').fill(example);page.locator('#infer').click()
    original=json.loads(page.locator('#prediction').inner_text())
    with page.expect_download() as downloaded: page.locator('#download').click()
    model=downloaded.value.path()
    with ctx.expect_page() as popup: page.get_by_role('link',name='Open the model in Local Lab',exact=False).click()
    lab=popup.value;lab.wait_for_url('**/lab.html#open-model')
    lab.locator('#weights').set_input_files(model)
    expect(lab.locator('#file-status')).to_have_text('Model loaded offline.')
    lab.locator('#message').fill(example);lab.locator('#run').click()
    assert json.loads(lab.locator('#result').inner_text())==original
    expect(page.locator('#result-panel')).to_be_visible()
    for filename,heading in [('prepare.html#app','Your training examples'),('sources.html','Collect your examples.'),('planner.html','Pick a model'),('images.html','Prepare images'),('create-data.html','Create datasets')]:
        path,_,fragment=filename.partition('#')
        p=ctx.new_page(); resp=p.goto((Path(d)/path).as_uri()+('#'+fragment if fragment else ''))
        assert resp.ok,filename
        assert p.locator('h1:visible').count()==1,filename
        p.close()
    prep=ctx.new_page()
    prep.goto((Path(d)/'prepare.html').as_uri()+'#app')
    prep.locator('#rl-files').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':b'user,assistant\nWhere is the blue card?,In drawer A.\n'})
    prep.locator('#rl-panel [data-action="to-1"]').click()
    prep.locator('#workbench [data-step="3"]').click()
    with ctx.expect_page() as popup: prep.get_by_role('link',name='Open Project Sources',exact=True).click()
    popup.value.wait_for_url('**/sources.html')
    expect(popup.value.locator('h1')).to_have_text('Collect your examples.')
    assert not attempts,attempts
    print('Offline browser ZIP: starts from file, adapts, downloads and reopens the classifier, related tools load, no HTTP requests.')
