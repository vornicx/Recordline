"""Novice journey: legacy TXT pairs and unlabeled notes in one import."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
ROUGH=('¿Dónde está el mapa de la galería ficticia?\r\n\r\n'
       'En el mostrador, junto a la maqueta.\r\n\r\n'
       'Nota interna: revisar el horario impreso.\r\n\r\n'
       'What colour is the model boat?\r\nIt is blue.\r\n').encode('cp1252')
LABELED=b'User: When does the fictional library open?\nAssistant: At ten.\n\nUser: Where is the sample policy?\nAssistant: In the blue folder.\n'
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':820},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/')
  page.get_by_role('link',name='I have files',exact=False).click()
  expect(page.get_by_role('heading',name='Add your records.')).to_be_visible()
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  with page.expect_file_chooser() as picker:page.get_by_role('button',name='Choose files',exact=True).click()
  picker.value.set_files([{'name':name,'mimeType':'text/plain','buffer':data} for name,data in [('rough-notes.TXT',ROUGH),('labeled.txt',LABELED)]])
  panel=page.locator('#rl-panel')
  expect(panel.get_by_role('row').filter(has_text='rough-notes.TXT')).to_contain_text('Windows-1252')
  expect(panel).to_contain_text('5 records found')
  panel.get_by_role('button',name='Review flagged',exact=True).click()
  expect(panel).to_contain_text('¿Dónde está el mapa de la galería ficticia?')
  expect(panel).to_contain_text('En el mostrador, junto a la maqueta.')
  panel.get_by_role('button',name='Keep',exact=True).click()
  expect(panel.get_by_role('button',name='Keep',exact=True)).to_be_disabled()
  panel.get_by_text('Show original record',exact=True).click()
  expect(panel).to_contain_text('Nota interna: revisar el horario impreso.')
  panel.locator('[data-action="exclude"]').click()
  expect(panel).to_contain_text('What colour is the model boat?')
  panel.get_by_role('button',name='Keep',exact=True).click()
  panel.get_by_role('button',name='Prepare files',exact=False).last.click()
  panel.get_by_text('Download data files and decision log',exact=True).click()
  with page.expect_download() as e:panel.get_by_role('button',name='Download train.jsonl').click()
  rows=[[m['content'] for m in r['messages']] for r in map(json.loads,Path(e.value.path()).read_bytes().splitlines())]
  assert rows==[['¿Dónde está el mapa de la galería ficticia?','En el mostrador, junto a la maqueta.'],['What colour is the model boat?','It is blue.'],['When does the fictional library open?','At ten.'],['Where is the sample policy?','In the blue folder.']],rows
  assert not net and not errors and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.close()
  print(width,'rough Windows-1252 TXT requires review; labeled TXT stays compatible; exact JSONL and no requests',flush=True)
