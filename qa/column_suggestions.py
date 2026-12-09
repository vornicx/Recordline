"""First-time import: clear repair CTA, conservative suggestions and no auto-application."""
import os, json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
CSV=b'customer_question,approved_reply,topic\nWhere is the red notebook?,On shelf three.,Inventory\nIs the exhibit open?,The west wing is open.,Hours\n'
AMBIGUOUS=b'customer_question,user_message,approved_reply\nWhich book is red?,Where is the red book?,On shelf three.\n'
COMMON=b'customer_message,agent_reply,topic\nWhich key is missing?,The bronze key.,Inventory\n'
BASE=os.environ['RECORDLINE_QA_URL']
def upload(p,name,data):
 p.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/csv','buffer':data})
def save(p,loc):
 with p.expect_download() as e:loc.click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  network=[];errors=[];page.on('request',lambda r:network.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  panel=page.locator('#rl-panel'); d=page.get_by_role('dialog',name='Map columns')
  question=d.get_by_label('Question column');answer=d.get_by_label('Answer column')
  upload(page,'fictional.csv',CSV)
  next_step=page.get_by_role('region',name='Next step for imported files')
  expect(next_step).to_contain_text('fictional.csv')
  expect(page.locator('[data-step="3"]')).to_be_disabled()
  choose=next_step.get_by_role('button',name='Choose columns')
  assert choose.bounding_box()['height']>=44
  assert choose.bounding_box()['y'] < page.get_by_role('button',name='Choose files',exact=True).bounding_box()['y']
  choose.click()
  expect(question).to_have_value('0');expect(answer).to_have_value('1')
  expect(d).to_contain_text('Suggested from the column names.')
  expect(d.locator('#rl-map-samples li').first).to_contain_text('On shelf three.')
  d.get_by_role('button',name='Cancel').click()
  expect(page.locator('[data-step="3"]')).to_be_disabled()
  choose.click();d.get_by_role('button',name='Apply mapping').click()
  expect(next_step.get_by_role("button",name="Choose columns")).not_to_be_visible()
  page.locator('[data-step="3"]').click()
  result=[json.loads(line)['messages'] for line in save(page,panel.locator('[data-action="train"]')).splitlines()]
  assert [(r[0]['content'],r[1]['content']) for r in result]==[('Where is the red notebook?','On shelf three.'),('Is the exhibit open?','The west wing is open.')]
  page.locator('[data-step="0"]').click()
  page.get_by_role('button',name='Map columns for fictional.csv').click()
  answer.select_option('2')
  d.get_by_role('button',name='Apply mapping').click()
  page.get_by_role('button',name='Map columns for fictional.csv').click()
  expect(answer).to_have_value('2');expect(d).to_contain_text('Check the current pairing.')
  d.get_by_role('button',name='Cancel').click()
  upload(page,'ambiguous.csv',AMBIGUOUS);expect(panel).to_contain_text('ambiguous.csv')
  page.get_by_role('button',name='Map columns for ambiguous.csv').click()
  expect(question).to_have_value('');expect(answer).to_have_value('')
  expect(d.get_by_role('button',name='Apply mapping')).to_be_disabled()
  d.get_by_role('button',name='Cancel').click()
  upload(page,'ordinary.csv',COMMON);expect(panel).to_contain_text('ordinary.csv')
  page.get_by_role('button',name='Map columns for ordinary.csv').click()
  expect(question).to_have_value('0');expect(answer).to_have_value('1')
  assert d.evaluate('e=>e.scrollWidth<=e.clientWidth') and not network and not errors,(network,errors)
  page.close()
  print(width,'clear next action, suggested pair preview, cancel, exact export, preserved override, refused ambiguity, zero requests')
