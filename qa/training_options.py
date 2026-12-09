"""Remote options are recommendations only, and Devin is not a GPU provider."""
import os, json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ['RECORDLINE_QA_URL']
OPTIONS={
 'Colab':('Google Colab','https://colab.research.google.com/','Free GPU access'),
 'Kaggle':('Kaggle','https://www.kaggle.com/docs/notebooks','visibility'),
 'Runpod':('Runpod','https://docs.runpod.io/pods/pricing','storage charges'),
}
def download(p):
 with p.expect_download() as e: p.get_by_role('button',name='Download JSON plan').click()
 return json.loads(Path(e.value.path()).read_bytes())
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
 for width in (320,412,1440):
  page=br.new_page(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
  page.set_default_timeout(5000)
  page.goto(BASE+'/guides/#after-export')
  page.get_by_role('link',name='Compare Colab, Kaggle and Runpod in Model Planner').click()
  expect(page.get_by_role('heading',name='Plan your training run.')).to_be_visible()
  net=[];errors=[];page.on('request',lambda r:net.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
  page.context.set_offline(True)
  page.locator('#task').select_option('finetune');page.locator('#device').select_option('remote')
  page.locator('#dataset').fill('fictional.jsonl')
  provider=page.locator('#provider');expect(provider).to_be_visible()
  assert provider.locator('option').all_text_contents()==['Not selected','Google Colab','Kaggle','Runpod','Another provider']
  expect(page.get_by_role('link',name='Read about Devin',exact=False)).to_be_visible()
  expect(page.get_by_role("link",name="Read about Devin",exact=False)).to_have_attribute("href","https://cognition.com/blog/introducing-devin")
  expect(page.locator('.coding-help')).to_contain_text('not a GPU provider')
  for value,(name,href,note) in OPTIONS.items():
   provider.select_option(value)
   expect(page.locator('#providerNote')).to_contain_text(note)
   link=page.get_by_role('link',name=f'Open {name}',exact=False)
   expect(link).to_have_attribute('href',href)
   expect(link).to_have_attribute('rel','noopener noreferrer')
   doc=download(page);job=doc['execution']
   assert job['provider']==value and job['path']=='remote_gpu'
   assert all(job[k] is False for k in ('training_started','upload_authorized','payment_authorized'))
   assert doc['dataset']=={'filename':'fictional.jsonl','contains_records':False}
  provider.select_option('Otro')
  expect(page.locator('#providerHelp')).to_be_hidden()
  assert page.locator('#providerLink').get_attribute('href') is None
  page.get_by_role('radio',name='Local',exact=True).check()
  expect(provider).to_be_hidden()
  assert download(page)['execution']['provider'] is None
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not net and not errors,(net,errors)
  page.close()
  print(width,'three URL/metadata choices, separate Devin guidance, local clears provider, zero requests')
