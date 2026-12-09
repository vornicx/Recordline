"""Measure reachable actions, not user speed: import -> flags -> download -> notebook."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nIs the fictional gallery open?,\nWhere can I see the blue vase?,In the front hall.\n'
def take(p,loc):
 with p.expect_download() as e:loc.click()
 return e.value.suggested_filename,Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width,height in ((320,700),(412,780),(1440,900),(2048,1100)):
  page=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  network=[];errors=[];page.on('request',lambda r:network.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  next_step=page.get_by_role('region',name='Next step for imported files')
  expect(next_step).to_contain_text('Review 1 flagged example')
  expect(next_step.get_by_role('button',name='Check results')).to_be_visible()
  next_step.get_by_role('button',name='Review flagged',exact=True).click()
  expect(page.get_by_role('heading',name='Answer missing')).to_be_visible()
  page.locator('[data-step="3"]').click()
  expect(page.get_by_role('link',name='Continue to training',exact=False)).to_have_count(0)
  expect(page.locator('[data-action="train"]')).to_be_disabled()
  page.get_by_role('button',name='Return to review').click()
  page.locator('[data-action="exclude"]').click()
  page.locator('[data-action="to-3"]').click()
  link=page.get_by_role('link',name='Continue to training',exact=False)
  download=page.locator('[data-action="train"]')
  box=link.bounding_box()
  assert box and 0 <= box['y'] and box['y']+box['height'] <= height,(width,height,box)
  assert link.evaluate('el=>el.closest("section")===document.querySelector("#rl-handoff-download").closest("section")')
  assert download.evaluate("el=>el.classList.contains('primary')")
  name,blob=take(page,download)
  expect(link).to_be_focused()
  assert link.evaluate("el=>el.classList.contains('primary')")
  assert not download.evaluate("el=>el.classList.contains('primary')")
  assert name=='train.jsonl'
  assert json.loads(blob)['messages'][1]['content']=='In the front hall.'
  expect(page.locator('#rl-training-export-status')).to_contain_text('Download started')
  link=page.get_by_role('link',name='Continue to training',exact=False)
  assert link.bounding_box()['height']>=44
  expect(link).to_have_attribute('target','_blank')
  assert not network and not errors
  page.locator('[data-step="0"]').click()
  expect(next_step.get_by_role('button',name='Go to download')).to_be_visible()
  next_step.get_by_role('button',name='Go to download').click()
  expect(page.locator('[data-action="train"]')).to_be_enabled()
  with page.expect_popup() as pop:link.click()
  p=pop.value
  expect(p.get_by_role('heading',name='Train your first text model.')).to_be_visible()
  expect(p.get_by_text('evaluation.jsonl',exact=True)).to_be_visible()
  name,notebook=take(p,p.get_by_role('link',name='Download the notebook',exact=False))
  assert name=='Recordline-First-Training.ipynb'
  parsed=json.loads(notebook)
  assert parsed['nbformat']==4 and len([c for c in parsed['cells'] if c['cell_type']=='code'])==6
  assert any("USE_SAMPLE = True" in ''.join(c['source']) for c in parsed['cells'])
  assert b'upload your original project' not in notebook
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth') and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.close();p.close()
  print(width,'direct review, guard, exact JSONL, next action, downloadable six-cell notebook, no uploads')
