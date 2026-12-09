"""Audit decision timestamps reflect local decisions, never implicit records."""
import csv, io, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
CSV=b'question,answer\nIs the fictional gallery open?,\nWhere is the map?,At the visitor desk.\n'
BASE=os.environ['RECORDLINE_QA_URL']
def take(page,selector):
 with page.expect_download() as e:page.locator(selector).click()
 return Path(e.value.path()).read_bytes()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  page.on('dialog',lambda dialog:dialog.accept())
  requests=[];errors=[];page.on('request',lambda r:requests.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  page.locator('#rl-files').set_input_files({'name':'museum.csv','mimeType':'text/csv','buffer':CSV})
  page.locator('[data-step="2"]').click()
  page.clock.set_fixed_time('2026-12-09T16:10:08.250Z')
  page.locator('[data-action="exclude"]').click()
  page.locator('[data-step="3"]').click()
  def audit():
   page.get_by_text('More formats and technical options',exact=True).click()
   return json.loads(take(page,'#rl-panel [data-action="audit-json"]'))
  expected=audit()
  assert [r['decision_at_utc'] for r in expected]==['2026-12-09T16:10:08.250Z','']
  assert {r['audit_schema'] for r in expected}=={'recordline.audit.v2'}
  table=list(csv.DictReader(io.StringIO(take(page,'#rl-panel [data-action="audit-csv"]').decode())))
  assert [r['decision_at_utc'] for r in table]==[r['decision_at_utc'] for r in expected]
  train=take(page,'#rl-panel [data-action="train"]')
  assert len(train.splitlines())==1 and b'2026-12-09' not in train
  saved=json.loads(take(page,'#rl-save'))
  assert saved['decisions'][0]['decision_at_utc']=='2026-12-09T16:10:08.250Z'
  def reopen(project):
   page.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':json.dumps(project).encode()})
   expect(page.get_by_role('status').filter(has_text='Project restored.')).to_be_attached()
   page.locator('[data-step="3"]').click()
   return audit()
  page.clock.set_fixed_time('2026-12-09T16:15:08.250Z')
  assert reopen(saved)==expected
  del saved['decisions'][0]['decision_at_utc']
  assert all(not r['decision_at_utc'] for r in reopen(saved))
  saved['decisions'][0]['decision_at_utc']='=NOW()'
  assert all(not r['decision_at_utc'] for r in reopen(saved))
  assert take(page,'#rl-panel [data-action="train"]')==train
  assert not requests and not errors
  page.close()
  print(width,'timestamps match CSV/JSON; intact on restore; never invented for legacy or automatic decisions')
