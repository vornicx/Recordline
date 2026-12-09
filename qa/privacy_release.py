"""Fictional defences; no ambiguous number leaves a review as-is."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
ACCOUNT='ES82 0000 0000 0000 0000 0000' # checksum-valid all-zero fictional BBAN
BAD='ES12 0000 0000 0000 0000 0000'
MOBILE='612000000' # test fixture, used only inside fictional local records
DNI='00000000T'
DATA=(f'question,answer\n'
 f'Can I find my bank details?,Check the account {ACCOUNT}.\n'
 f'How should I read this contact?,It says {MOBILE}.\n'
 f'Where is the serial on this device?,Look for SKU: {MOBILE}.\n'
 f'What did the form show?,It contains DNI: {DNI}.\n'
 f'What was on the old slip?,IBAN {BAD}.\n'
 f'Which account fragment is on the slip?,IBAN ES82 0000.\n').encode()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app');page.context.set_offline(True)
  panel=page.locator('#rl-panel')
  page.locator('#rl-files').set_input_files({'name':'fictional-privacy.csv','mimeType':'text/csv','buffer':DATA})
  expect(panel).to_contain_text('6 records found')
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  expect(panel.locator('[data-action="eval"]')).to_have_count(0)
  page.locator('[data-step="2"]').click()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.locator('[data-action="edit"]').click()
  page.locator('#rl-edit-assistant').fill('It says [CONTACT].')
  panel.locator('[data-action="save"]').click()
  expect(panel).to_contain_text('Look for SKU: '+MOBILE)
  panel.locator('[data-action="keep"]').click()
  for _ in range(3):
   expect(panel.locator('[data-action="keep"]')).to_be_disabled()
   panel.locator('[data-action="exclude"]').click()
  page.locator('[data-step="3"]').click()
  with page.expect_download() as e:panel.locator('[data-action="train"]').click()
  out=[json.loads(row)['messages'][1]['content'] for row in Path(e.value.path()).read_text().splitlines()]
  assert out==['Check the account [IBAN_1].','It says [CONTACT].','Look for SKU: '+MOBILE+'.'],out
  expect(page.get_by_role('link',name='Open Project Sources')).to_be_visible()
  page.once('dialog',lambda msg:msg.accept())
  with page.expect_download() as e:page.locator('#rl-save').click()
  backup=json.loads(Path(e.value.path()).read_bytes())
  # Previous Keep with the old ambiguous flag must not reopen as accepted.
  decision=next(d for d in backup['decisions'] if d['key']=='1:1')
  decision['decision']='keep';decision.pop('assistant',None);decision.pop('user',None)
  page.once('dialog',lambda msg:msg.accept())
  page.locator('#rl-restore').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':json.dumps(backup).encode()})
  page.locator('[data-step="3"]').click()
  expect(panel.locator('[data-action="train"]')).to_be_disabled()
  expect(panel).to_contain_text('1 decisions pending')
  page.close()
  print(width,'validated IBAN redaction; bare mobile, identity and bad/partial IBAN blocked; SKU unchanged; unsafe legacy Keep and eval duplicate unavailable')
