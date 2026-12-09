"""Private mail grouping test using entirely fictional EML and MBOX."""
import base64, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).parent
base=os.environ['URL']
def b64(s):
 enc=base64.b64encode(s.encode()).decode()
 return '\n'.join(enc[i:i+76] for i in range(0,len(enc),76))
def eml(sender,msg,body,in_reply=None,subject='Fictional help',encoded=False):
 headers=[f'From: {sender}@example.test','To: inbox@example.test',f'Message-ID: <{msg}@example.test>',f'Subject: {subject}','Content-Type: text/plain; charset=UTF-8']
 if in_reply:headers.append(f'In-Reply-To: <{in_reply}@example.test>')
 if encoded:headers.append('Content-Transfer-Encoding: base64');body=b64(body)
 return '\n'.join(headers)+'\n\n'+body+'\n'
def mbox(*messages):
 return ''.join(f'From trap@example.test Tue Dec 8 10:{i:02}:00 2026\n'+mail+'\n' for i,mail in enumerate(messages))
plain_q='¿Dónde se recoge el café ficticio?'
plain_a='En el mostrador azul, junto a la lámpara.'
simple=eml('staff','p',plain_a+'\n\nEl martes, cliente escribió:\n> '+plain_q,encoded=True)
nested=eml('staff','mixed','El pedido verde está listo.\n\nOn Monday, customer wrote:\n> ¿Dónde está mi pedido verde?\n>> Quiero devolver el pedido rojo de otro día.\n> Tengo prisa.')
red='¿Puedo cambiar el vestido rojo?'
red_a='Sí, presenta el resguardo en la entrada.'
blue='¿Dónde recojo el globo azul?'
blue_a='Pregunta en el puesto junto al quiosco.'
good=mbox(eml('staff','rr',red_a,'r'),eml('visitor','b',blue),eml('visitor','r',red),eml('staff','bb',blue_a,'b'))
chain=mbox(eml('visitor','x','¿A qué hora abre la tienda?'),eml('staff','y','A las ocho.','x'),eml('visitor','z','¿Y el domingo también?','y'))
def upload(p,items):
 p.locator('#rl-files').set_input_files([{'name':n,'mimeType':'application/octet-stream','buffer':s.encode()} for n,s in items])
def start(p,items,n):
 p.bring_to_front();p.set_default_timeout(5000)
 upload(p,items)
 expect(p.locator('#rl-panel')).to_contain_text(f'{n} records found')
 loc=p.locator('[data-step="2"]')
 loc.click()
def copy(p):
 panel=p.locator('#rl-panel')
 p.locator('[data-step="3"]').click()
 with p.expect_download() as e:panel.locator('[data-action="train"]').click()
 return [tuple(m['content'] for m in json.loads(x)['messages']) for x in Path(e.value.path()).read_bytes().splitlines()]
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width in (320,412,1440):
  with br.new_context(viewport={'width':width,'height':920},is_mobile=width<500,has_touch=width<500,accept_downloads=True) as ctx:
   if os.environ.get('HTML'):ctx.route(base+'/tools/prepare/**',lambda r:r.fulfill(body=Path(os.environ['HTML']).read_bytes(),content_type='text/html'))
   p,neg,thread,branch=(ctx.new_page() for i in range(4))
   for pg in (p,neg,thread,branch):pg.goto(base+'/tools/prepare/#app')
   net=[];ctx.on('request',lambda r:net.append(r.url));ctx.set_offline(True)
   start(p,[('valid.eml',simple),('two-threads.mbox',good)],3)
   a=p.locator('#rl-panel')
   p.locator('[data-step="3"]').click();expect(a.locator('[data-action="train"]')).to_be_disabled()
   a.page.locator('[data-step="2"]').click()
   for _ in range(3):a.locator('[data-action="keep"]').click()
   assert set(copy(p))=={(plain_q,plain_a),(red,red_a),(blue,blue_a)}
   start(neg,[('nested.eml',nested)],1)
   a=neg.locator('#rl-panel')
   expect(a).to_contain_text('Email replies could not be paired')
   a.get_by_text('Show original record',exact=True).click()
   expect(a.locator('pre').filter(has_text='Quiero devolver el pedido rojo')).to_be_visible()
   expect(a.locator('[data-action="keep"]')).to_be_disabled()
   neg.locator('[data-step="3"]').click()
   expect(a.locator('[data-action="train"]')).to_be_disabled()
   a.page.locator('[data-step="2"]').click()
   a.locator('[data-action="edit"]').click()
   expect(a.locator('#rl-edit-user')).to_have_value('')
   expect(a.locator('#rl-edit-assistant')).to_have_value('')
   a.locator('#rl-edit-assistant').fill('El pedido verde está listo.')
   a.locator('[data-action="save"]').click()
   expect(a.locator('#rl-edit-user')).to_be_visible()
   a.locator('#rl-edit-user').fill('¿Dónde está mi pedido verde?')
   a.locator('[data-action="save"]').click()
   assert copy(neg)==[('¿Dónde está mi pedido verde?','El pedido verde está listo.')]
   start(thread,[('chain.mbox',chain)],2)
   a=thread.locator('#rl-panel')
   a.locator('[data-action="keep"]').click()
   expect(a.locator('[data-action="keep"]')).to_be_disabled()
   a.locator('[data-action="exclude"]').click()
   assert copy(thread)==[('¿A qué hora abre la tienda?','A las ocho.')]
   first='The gallery opens at eight.'
   second='The gallery opens at nine.'
   branch_mail=mbox(eml('visitor','request','When does the gallery open?'),eml('staff','first',first,'request'),eml('staff','second',second,'request'))
   start(branch,[('branch.mbox',branch_mail)],1)
   a=branch.locator('#rl-panel')
   expect(a).to_contain_text('More than one reply matches this message.')
   expect(a.locator('[data-action="keep"]')).to_be_disabled()
   a.get_by_text('Show original record',exact=True).click()
   expect(a.locator('pre').filter(has_text=first).filter(has_text=second)).to_be_visible()
   a.locator('[data-action="edit"]').click()
   a.locator('#rl-edit-user').fill('When does the gallery open?')
   a.locator('#rl-edit-assistant').fill(second)
   a.locator('[data-action="save"]').click()
   assert copy(branch)==[('When does the gallery open?',second)]
   assert not net and p.evaluate('document.documentElement.scrollWidth <= innerWidth')
   print('Mail:',width,'3 independent expected pairs preserved; nested EML blocked until both messages rewritten, later MBOX reply blocked until exclusion',flush=True)
