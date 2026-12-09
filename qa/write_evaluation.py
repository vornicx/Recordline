"""Write, validate and download an independent evaluation set without leaving the wizard."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
CSV=b'question,answer\nWhere is the map?,At the visitor desk.\nWhere is the red vase?,In the front hall.\n'
def take(p,loc):
 with p.expect_download() as e:loc.click()
 return e.value.suggested_filename,Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width,height in ((320,700),(412,780),(1440,900)):
  p=br.new_page(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  p.set_default_timeout(5000);p.goto(BASE+'/tools/prepare/#guided')
  net=[];err=[];p.on('request',lambda r:net.append(r.url));p.on('pageerror',lambda e:err.append(str(e)))
  p.context.set_offline(True)
  p.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  p.get_by_role('region',name='Next step for imported files').get_by_role('button',name='Prepare files',exact=True).click()
  p.get_by_role('button',name='Write test examples',exact=True).click()
  dialog=p.get_by_role('dialog',name='Write two test examples')
  expect(dialog).to_be_visible()
  submit=dialog.get_by_role('button',name='Save test examples',exact=True)
  dialog.get_by_label('Question 1',exact=True).fill('WHERE is the map?')
  dialog.get_by_label('Expected answer 1',exact=True).fill('At the visitor desk.')
  dialog.get_by_label('Question 2',exact=True).fill('Where is the clay jar?')
  dialog.get_by_label('Expected answer 2',exact=True).fill('Behind the glass.')
  submit.click()
  expect(dialog.get_by_role('alert')).to_contain_text('A question appears in both sets.')
  dialog.get_by_label('Question 1',exact=True).fill('What color is the bird model?')
  dialog.get_by_label('Expected answer 1',exact=True).fill('Email records@example.test.')
  submit.click()
  expect(dialog.get_by_role('alert')).to_contain_text('Remove possible contact information')
  dialog.get_by_label('Expected answer 1',exact=True).fill('Green.')
  submit.click()
  p.get_by_text('Download data files and decision log',exact=True).click()
  name,data=take(p,p.get_by_role('button',name='Download evaluation.jsonl',exact=True))
  assert name=='evaluation.jsonl'
  assert [[m['content'] for m in r['messages']] for r in map(json.loads,data.splitlines())]==[['What color is the bird model?','Green.'],['Where is the clay jar?','Behind the glass.']]
  expect(dialog).to_be_hidden()
  cont=p.get_by_role('button',name='Continue with these files')
  p.get_by_role('button',name='Edit test examples',exact=True).click()
  expect(dialog.get_by_label('Expected answer 1',exact=True)).to_have_value('Green.')
  dialog.get_by_role('button',name='Cancel',exact=True).click()
  assert take(p,p.get_by_role('button',name='Download evaluation.jsonl',exact=True))[1]==data
  cont.click()
  expect(p.get_by_role('heading',name='Train and try your model.')).to_be_visible()
  assert len(p.context.pages)==1 and p.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not err,(net,err)
  p.on('dialog',lambda d:d.accept())
  _,saved=take(p,p.locator('#rl-save'))
  assert json.loads(saved)['evaluation']['written'] is True
  p.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':saved})
  expect(p.locator('#rl-announce')).to_contain_text('Project restored')
  p.get_by_role('button',name='Prepare files',exact=False).first.click()
  p.get_by_role('button',name='Edit test examples',exact=True).click()
  expect(dialog.get_by_label('Expected answer 1',exact=True)).to_have_value('Green.')
  dialog.get_by_role('button',name='Cancel',exact=True).click()
  assert not net and not err
  p.close()
  print(width,'two separate examples are authored, overlap and contact blocked, same-tab handoff, zero network')
