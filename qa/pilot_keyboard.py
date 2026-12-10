"""Guided pilot: the next action is focused after file selection and column mapping."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
def active(p):
 return p.evaluate("() => [document.activeElement.tagName,document.activeElement.id,document.activeElement.getAttribute('data-action')]")
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   ctx.set_default_timeout(5000);p=ctx.new_page();p.goto(BASE+'/pilot/')
   with p.expect_download() as e:p.get_by_role('link',name='Download the fictional CSV').press('Enter')
   sample=Path(e.value.path()).read_bytes()
   p.get_by_role('link',name='Open Dataset Prep',exact=True).press('Enter')
   req=[];err=[];ctx.on('request',lambda r:req.append(r.url));p.on('pageerror',lambda e:err.append(str(e)));ctx.set_offline(True)
   with p.expect_file_chooser() as picker:p.get_by_role('button',name='Choose files',exact=True).press('Enter')
   picker.value.set_files({'name':'test.csv','mimeType':'text/csv','buffer':sample})
   mapping=p.get_by_role('button',name='Choose columns',exact=True);expect(mapping).to_be_visible()
   if os.environ.get('REPORT_BASELINE')=='1':print(width,'import focus',active(p),flush=True);mapping.focus()
   else:expect(mapping).to_be_focused()
   p.keyboard.press('Enter')
   expect(p.get_by_role('dialog',name='Map columns')).to_be_visible()
   expect(p.locator('#rl-map-user')).to_have_value('0');expect(p.locator('#rl-map-assistant')).to_have_value('1')
   p.get_by_role('button',name='Apply mapping',exact=True).press('Enter')
   review=p.get_by_role('button',name='Review flagged',exact=True);expect(review).to_be_visible()
   if os.environ.get('REPORT_BASELINE')=='1':print(width,'after mapping',active(p),flush=True);review.focus()
   else:expect(review).to_be_focused()
   p.keyboard.press('Enter')
   panel=p.locator('#rl-panel')
   for _ in range(2):panel.get_by_role('button',name='Leave out',exact=True).press('Enter')
   panel.get_by_role('button',name='Prepare files →',exact=True).press('Enter')
   with p.expect_download() as e:panel.get_by_role('button',name='Download train.jsonl').press('Enter')
   assert e.value.suggested_filename=='train.jsonl' and len(Path(e.value.path()).read_bytes().splitlines())==4
   assert not req and not err
   print(width,'guide moves from import to mapping and review; same 4-row offline export',flush=True)
