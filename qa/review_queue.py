"""A review queue can locate a pending item without deciding anything."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
RAW='\n\n'.join([*(f'Question: Where is fictional exhibit {i:02d}?\nAnswer: Find sign {i:02d}.' for i in range(1,14)),
 'A standalone fictional note about the lighting.',
 'When does the blue gallery open?'])
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  panel=page.locator('#rl-panel');panel.get_by_role('button',name='Paste raw text').click()
  page.locator('#rl-collect-raw').fill(RAW)
  page.locator('#rl-source-kind').select_option('synthetic')
  page.locator('#rl-source-ref').fill('Invented museum guide')
  page.locator('#rl-source-rights').check();page.locator('#rl-collect-submit').click()
  page.locator('[data-step="2"]').click()
  queue=panel.get_by_role('button',name='Browse pending records')
  page.locator('#rl-note').fill('Unsaved fictional note')
  queue.click()
  d=page.get_by_role('dialog',name='Review queue');rows=d.locator('#rl-index-list button')
  expect(d.locator('#rl-index-total')).to_have_text('1–12 of 15')
  d.locator('#rl-index-next').click();expect(rows).to_have_count(3)
  d.get_by_label('Reason').select_option('missing');expect(rows).to_have_count(2)
  expect(rows.first).to_contain_text('No prepared question')
  d.locator('#rl-index-query').fill('blue gallery');expect(rows).to_have_count(1)
  page.once('dialog',lambda msg:msg.dismiss());rows.first.click()
  expect(d).to_be_visible()
  page.once('dialog',lambda msg:msg.accept());rows.first.click()
  expect(d).not_to_be_visible();expect(queue).to_be_focused()
  expect(panel).to_contain_text('When does the blue gallery open?')
  expect(panel).to_contain_text('15 PENDING')
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.locator('[data-action="exclude"]').click()
  queue.click();d.get_by_label('Reason').select_option('pasted')
  expect(d.locator('#rl-index-total')).to_have_text('1–12 of 13')
  d.locator('#rl-index-query').fill('exhibit 09');expect(rows).to_have_count(1)
  rows.first.click();expect(panel).to_contain_text('Where is fictional exhibit 09?')
  panel.locator('[data-action="keep"]').click()
  queue.click();d.locator('#rl-index-query').fill('exhibit 09');expect(rows).to_have_count(0)
  d.get_by_role('button',name='Close record list').click()
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  page.once('dialog',lambda msg:msg.accept())
  with page.expect_download() as e:page.locator('#rl-save').click()
  raw=json.loads(Path(e.value.path()).read_bytes())
  assert sorted((r['key'],r['decision']) for r in raw['decisions'])==[('1:14','exclude'),('1:8','keep')]
  page.locator('[data-step="1"]').click()
  panel.get_by_role('button',name='Browse records').click()
  d=page.get_by_role('dialog',name='Record library')
  expect(d.get_by_label('Status')).to_be_visible()
  expect(d.get_by_label('Reason')).not_to_be_visible()
  expect(d.get_by_role('button',name='Select records')).to_be_visible()
  assert d.evaluate('e=>e.scrollWidth<=e.clientWidth') and not net and not errors
  page.close()
  print(width,'search, filter, pagination, cancel edit navigation, exact decisions and export gate')
