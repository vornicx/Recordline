"""Markdown import does not treat fenced snippets as training pairs."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['RECORDLINE_QA_URL']
SOURCE=('## ¿Dónde se devuelven los libros?\r\n\r\n'
 'En el buzón azul de la biblioteca.\r\n\r\n'
 '~~~text\r\n\r\nQ: Fake example from code?\r\nA: Do not keep this passage.\r\n\r\n~~~\r\n\r\n'
 '## Where are the lockers?\r\nLook beside the tram exhibit.\r\n\r\n'
 '# Note for editors\r\nCheck the fictional display labels.').encode()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000);page.goto(BASE+'/tools/prepare/#app')
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  panel=page.locator('#rl-panel')
  def upload(name,data):page.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/markdown','buffer':data})
  upload('incorrect.md',b'\xff\xfe\xff')
  expect(panel).to_contain_text('not valid UTF-8')
  panel.get_by_role('button',name='Remove incorrect.md').click()
  upload('library.markdown',b'\xef\xbb\xbf'+SOURCE)
  expect(panel).to_contain_text('4 records found')
  expect(panel.locator('tbody')).to_contain_text('Markdown')
  page.locator('[data-step="3"]').click();expect(panel.locator('[data-action="train"]')).to_be_disabled()
  expect(panel).to_contain_text('4 decisions pending')
  page.locator('[data-step="2"]').click()
  expect(panel).to_contain_text('¿Dónde se devuelven los libros?')
  panel.locator('[data-action="keep"]').click()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.get_by_text('Show original record',exact=True).click()
  expect(panel.locator('pre').first).to_contain_text('Fake example from code')
  panel.locator('[data-action="exclude"]').click()
  expect(panel).to_contain_text('Where are the lockers?')
  panel.locator('[data-action="keep"]').click()
  expect(panel.locator('[data-action="keep"]')).to_be_disabled()
  panel.locator('[data-action="exclude"]').click()
  page.locator('[data-step="3"]').click()
  with page.expect_download() as e:panel.locator('[data-action="train"]').click()
  data=Path(e.value.path()).read_text()
  assert 'Fake example' not in data and 'fictional display labels' not in data
  out=[[m['content'] for m in r['messages']] for r in map(json.loads,data.splitlines())]
  assert out==[['¿Dónde se devuelven los libros?','En el buzón azul de la biblioteca.'],['Where are the lockers?','Look beside the tram exhibit.']],out
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors
  page.close()
  print(width,'UTF-8 BOM/CRLF, Q/A candidates, fenced text excluded, exact export and bad encoding rejected')
