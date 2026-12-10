"""Start from homepage with a file or rough notes, then use guided export."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nIs the fictional garden open?,It opens on Friday.\nWhere is the garden map?,At the visitor desk.\n'
def launch(page):
    page.goto(BASE+'/')
    page.get_by_role('link',name='I have files',exact=False).click()
    expect(page.get_by_role('heading',name='Add your records.')).to_be_visible()
    expect(page.get_by_role('navigation',name='Guided project steps')).to_be_visible()
    assert page.url.endswith('#guided-files')
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':820},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);launch(page)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  with page.expect_file_chooser() as picker:
    page.get_by_role('button',name='Choose files',exact=True).click()
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  picker.value.set_files({'name':'garden.csv','mimeType':'text/csv','buffer':CSV})
  expect(page.get_by_role('heading',name='Your examples are ready to check')).to_be_visible()
  page.get_by_role('region',name='Next step for imported files').get_by_role('button',name='Prepare files',exact=True).click()
  expect(page.get_by_role('heading',name='Get your files ready.')).to_be_visible()
  expect(page.get_by_role('button',name='Continue with these files')).to_be_disabled()
  primary=page.locator('#rl-panel .primary')
  expect(primary).to_have_text('Download train.jsonl')
  expect(primary).to_be_in_viewport()
  expect(page.get_by_role('button',name='Download decision log')).to_be_hidden()
  with page.expect_download() as e:primary.click()
  assert e.value.suggested_filename=='train.jsonl'
  assert Path(e.value.path()).read_bytes()==b'{"messages":[{"role":"user","content":"Is the fictional garden open?"},{"role":"assistant","content":"It opens on Friday."}]}\n{"messages":[{"role":"user","content":"Where is the garden map?"},{"role":"assistant","content":"At the visitor desk."}]}\n'
  rows=list(map(json.loads,Path(e.value.path()).read_bytes().splitlines()))
  assert [r['messages'][0]['content'] for r in rows]==['Is the fictional garden open?','Where is the garden map?']
  assert not net and not errors
  page.close()
  page=br.new_page(viewport={'width':width,'height':820},is_mobile=width<500,has_touch=width<500)
  launch(page)
  page.get_by_role('button',name='Paste text',exact=True).click()
  expect(page.get_by_label('Source text')).to_be_visible()
  page.get_by_label('Source text').fill('Question: Where is the fictional aviary?\nAnswer: Follow the blue path.')
  expect(page.get_by_label('Source text')).to_have_value('Question: Where is the fictional aviary?\nAnswer: Follow the blue path.')
  page.locator('#rl-source-kind').select_option('synthetic')
  page.get_by_label('Source reference').fill('Fictional aviary notes')
  page.locator('#rl-source-rights').check()
  page.get_by_role('button',name='Add to workspace').click()
  expect(page.get_by_role('button',name='Review items that need you',exact=True)).to_be_visible()
  page.get_by_role('button',name='Review items that need you',exact=True).click()
  expect(page.get_by_text('Where is the fictional aviary?',exact=True)).to_be_visible()
  page.get_by_role('button',name='Keep',exact=True).click()
  expect(page.get_by_role('button',name='Prepare files →',exact=True)).to_be_visible()
  page.close()
  print(width,'home into guided own files, local exact JSONL, holdout gate, paste dialog')
