import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['RECORDLINE_QA_URL']
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':750})
  for route,selector,phrase in [('/','.hl-local','Files are prepared on your device'),('/pilot/','.rl-pilot-lead','turn them into training examples on your device'),('/tools/prepare/#app','#rl-drop','processed on this device')]:
   page.goto(base+route)
   expect(page.locator(selector)).to_contain_text(phrase)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,route)
  page.close()
  print(width,'clear local-processing copy, no reflow')
