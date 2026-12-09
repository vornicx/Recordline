"""Private Chromium walkthroughs, using invented records only."""
import os, json, tempfile, subprocess, zipfile, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
BASE=os.getenv('RECORDLINE_QA_URL','http://127.0.0.1:4389')
patched=os.getenv('RECORDLINE_BASELINE')!='1'

def download(page, selector):
    with page.expect_download() as e: page.locator(selector).click()
    return Path(e.value.path()).read_bytes()

def scenario(browser, name, size, route, flow, mobile=None):
    config=dict(mobile or {})
    config.update(viewport={'width':size,'height':900})
    ctx=browser.new_context(**config)
    ctx.set_default_timeout(3500)
    errors=[]; foreign=[]
    ctx.on('request',lambda r: foreign.append(r.url) if not r.url.startswith((BASE+'/', 'blob:', 'data:')) else None)
    ctx.on('page',lambda p:p.on('pageerror',lambda e: errors.append(str(e))))
    page=ctx.new_page()
    page.goto(BASE+route)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    flow(ctx,page)
    assert not errors and not foreign,(errors,foreign)
    ctx.close()
    print(name+' PASS',flush=True)

def beginner(ctx,p):
    p.get_by_role('button',name='Use fictional examples').click()
    p.get_by_role('button',name='Continue to model adaptation').click()
    p.get_by_role('button',name='Adapt model',exact=True).click()
    expect(p.locator('#result-panel')).to_be_visible()
    p.get_by_text('See what changed on each example',exact=True).click()
    cases=p.locator('#comparison-cases li').all()
    assert len(cases)==6
    n_before=n_after=fixed=regressed=0
    for case in cases:
        expected, before, after=[case.locator(f'[data-answer="{role}"]').inner_text().split(': ',1)[1] for role in ('expected','before','after')]
        was,now=before==expected,after==expected
        n_before+=was;n_after+=now;fixed+=not was and now;regressed+=was and not now
    expect(p.locator('#score')).to_contain_text(f'baseline {n_before} of 6; adapted {n_after} of 6')
    expect(p.locator('#comparison-counts')).to_have_text(f'{fixed} newly correct · {regressed} regressed')
    report=download(p,'#comparison-download')
    data=json.loads(report)
    assert data['evaluation_kind']=='built-in-fictional'
    assert data['evaluation_examples']==6 and data['training_examples']>0
    assert data['counts']=={'baseline_correct':n_before,'adapted_correct':n_after,'newly_correct':fixed,'regressed':regressed}
    assert data['metric']=='category_matches_only'
    assert set(data)=={'schema','task','model_kind','metric','training_examples','evaluation_examples','evaluation_kind','counts','limitations'}

    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    sample='Mi paquete sigue en tránsito y quiero saber dónde está.'
    p.locator('#trytext').fill(sample); p.locator('#infer').click()
    orig=json.loads(p.locator('#prediction').inner_text())
    model=download(p,'#download')
    link=p.get_by_role('link', name='Open the model in Local Lab',exact=False)
    if patched:
        with ctx.expect_page() as popup: link.click()
        lab=popup.value
        lab.wait_for_url('**/#open-model')
        expect(p.locator('#result-panel')).to_be_visible()
    else:
        assert link.count()==0
        print('Baseline friction: no reuse link from the guided project.',flush=True)
        lab=ctx.new_page(); lab.goto(BASE+'/tools/model-lab/')
    ctx.set_offline(True)
    lab.locator('#weights').set_input_files({'name':'test.json','mimeType':'application/json','buffer':model})
    expect(lab.locator('#file-status')).to_have_text('Model loaded offline.')
    lab.locator('#message').fill(sample);lab.locator('#run').click()
    assert json.loads(lab.locator('#result').inner_text())==orig
    assert lab.evaluate('document.documentElement.scrollWidth <= innerWidth')

def researcher(ctx,p):
    p.locator('#sample').click()
    duplicate=p.locator('#examples li').first.locator('label').first.inner_text()
    p.locator('#to-three').click()
    ctx.set_offline(True)
    p.get_by_text('Evaluate with my own examples',exact=True).click()
    p.locator('#evaluation-rights').check()
    for origin, message in [('Batch qa@example.test', 'Un lector se reinició.'), ('Separate batch', 'Teléfono: ６０４.５５５.０１３９.')]:
        p.locator('#evaluation-origin').fill(origin)
        p.locator('#evaluation-text').fill(message+'\n¿Por qué se reinició el lector?')
        p.locator('#evaluation-add').click()
        expect(p.locator('#evaluation-status')).to_contain_text('without contact details', timeout=1500)
        expect(p.locator('#evaluation-list li')).to_have_count(0)
    p.locator('#evaluation-origin').fill('Prueba ficticia reservada')
    p.locator('#evaluation-text').fill('El albarán nuevo se borró.\n¿Por qué se reinició el lector?')
    p.locator('#evaluation-add').click()
    expect(p.locator('#evaluation-list li')).to_have_count(0)
    p.locator('#evaluation-origin').fill('Held-out synthetic audit batch')
    p.locator('#evaluation-text').fill(duplicate+'\n¿Por qué se reinició el lector?')
    p.locator('#evaluation-rights').check();p.locator('#evaluation-add').click()
    expect(p.locator('#evaluation-status')).to_contain_text('overlaps with training')
    p.locator('#evaluation-text').fill('El albarán nuevo se borró.\n¿Por qué se reinició el lector?')
    p.locator('#evaluation-add').click()
    for sel in p.locator('#evaluation-list select').all():sel.select_option('technical')
    p.get_by_text('Train an LLM on my computer',exact=True).click()
    raw=download(p,'#job')
    with tempfile.NamedTemporaryFile(suffix='.json') as f:
        f.write(raw);f.flush()
        out=subprocess.run(['python',str(ROOT/'runner/run_project.py') ,f.name,'--preflight'],capture_output=True,text=True)
        assert not out.returncode,(out.stdout,out.stderr)

def resume(ctx,p):
    reopened=ctx.new_page()
    reopened.goto(BASE+'/crear/')
    ctx.set_offline(True)
    p.locator('#sample').click()
    p.locator('#to-three').click()
    p.get_by_text('Evaluate with my own examples',exact=True).click()
    p.locator('#evaluation-origin').fill('Independent synthetic batch')
    p.locator('#evaluation-text').fill('Un pedido de prueba cambió de almacén.\nEl lector ficticio se reinició.')
    p.locator('#evaluation-rights').check()
    p.locator('#evaluation-add').click()
    p.locator('#evaluation-list select').first.select_option('shipping')
    p.get_by_text('Save or resume a project',exact=True).click()
    data=download(p,'#backup-save')
    file={'name':'draft.json','mimeType':'application/json','buffer':data}
    p.locator('#backup-file').set_input_files(file)
    p.locator('#backup-open').click()
    expect(p.locator('#backup-status')).to_contain_text('already open')
    assert json.loads(data)['evaluation'][1]['l']==''
    reopened.get_by_text('Save or resume a project',exact=True).click()
    reopened.locator('#backup-file').set_input_files(file)
    reopened.locator('#backup-open').click()
    expect(reopened.locator('#three')).to_be_visible(timeout=1500)
    expect(reopened.locator('#eval-category-0')).to_have_value('shipping')
    expect(reopened.locator('#eval-category-1')).to_have_value('')
    expect(reopened.locator('#eval-category-1')).to_be_focused()
    reopened.locator('#fit').click()
    expect(reopened.locator('#run-status')).to_contain_text('Label the evaluation examples')
    reopened.locator('#eval-category-1').select_option('technical')
    reopened.get_by_text('Train an LLM on my computer',exact=True).click()
    exported=json.loads(download(reopened,'#job'))
    assert [r['l'] for r in exported['evaluation']]==['shipping','technical']
    assert len(exported['training'])==12

def source_tour(ctx,p):
    p.locator('#examples').click()
    with ctx.expect_page() as tab: p.get_by_role('link',name='open it in the guided project',exact=False).click()
    wizard=tab.value
    wizard.wait_for_url('**/#open-data-project')
    expect(wizard.locator('#data-project')).to_be_visible()
    ctx.set_offline(True)
    data=download(p,'#bundle')
    wizard.locator('#data-project').set_input_files({'name':'project.json','mimeType':'application/json','buffer':data})
    wizard.locator('#project-import').click()
    expect(wizard.locator('#project-import-status')).to_contain_text('Confirm permission')
    wizard.locator('#project-import-rights').check()
    wizard.locator('#project-import').click()
    expect(wizard.locator('#project-import-status')).to_have_text('2 training messages added. 2 messages reserved for evaluation.', timeout=1700)
    wizard.locator('#to-two').click()
    assert wizard.locator('#examples select').count()==2
    for i,category in enumerate(('billing','shipping')): wizard.locator('#examples select').nth(i).select_option(category)
    wizard.locator('#to-three').click()
    wizard.get_by_text('Evaluate with my own examples',exact=True).click()
    assert wizard.locator('#evaluation-list select').count()==2
    for i,category in enumerate(('billing','shipping')): wizard.locator('#evaluation-list select').nth(i).select_option(category)
    wizard.locator('#fit').click()
    expect(wizard.locator('#score')).to_contain_text('Evaluation includes fictional examples')
    wizard.get_by_text('See what changed on each example',exact=True).click()
    exported_report=json.loads(download(wizard,'#comparison-download'))
    assert exported_report['evaluation_kind']=='user-declared-includes-fictional'
    assert exported_report['training_examples']==exported_report['evaluation_examples']==2
    assert 'Fictional training tickets' not in json.dumps(exported_report)
    wizard.locator('#eval-category-1').select_option('account')
    expect(wizard.locator('#comparison-download')).to_be_hidden()
    wizard.locator('#eval-category-1').select_option('shipping')
    wizard.locator('#fit').click()
    expect(wizard.locator('#result-panel')).to_be_visible()

    wizard.get_by_text('Save or resume a project',exact=True).click()
    draft=download(wizard,'#backup-save')
    assert json.loads(draft)['evaluationSynthetic'] is True
    ctx.set_offline(False)
    restored=ctx.new_page()
    restored.goto(BASE+'/crear/')
    ctx.set_offline(True)
    restored.get_by_text('Save or resume a project',exact=True).click()
    restored.locator('#backup-file').set_input_files({'name':'draft.json','mimeType':'application/json','buffer':draft})
    restored.locator('#backup-open').click()
    restored.locator('#fit').click()
    expect(restored.locator('#score')).to_contain_text('Evaluation includes fictional examples')
    restored.get_by_text('Train an LLM on my computer',exact=True).click()
    raw=download(restored,'#job')
    assert json.loads(raw)['evaluationKind']=='held-out-includes-synthetic'
    with tempfile.NamedTemporaryFile(suffix='.json') as f:
        f.write(raw);f.flush()
        out=subprocess.run(['python',str(ROOT/'runner/run_project.py'),f.name,'--preflight','--summary-json'],capture_output=True,text=True)
        assert not out.returncode,(out.stdout,out.stderr)
        summary=json.loads(out.stdout)
        assert summary['training_examples']==summary['evaluation_examples']==2 and summary['evaluation_kind']=='held-out-includes-synthetic' and not summary['training_started']
        runner=['python',str(ROOT/'runner/run_project.py')]
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'splits.zip'
            cmd=runner+[f.name,'--export-dataset',str(target)]
            exported=subprocess.run(cmd,capture_output=True,text=True)
            assert not exported.returncode,(exported.stdout,exported.stderr)
            with zipfile.ZipFile(target) as z:
                assert set(z.namelist())=={'train.jsonl','evaluation.jsonl','manifest.json'}
                manifest=json.loads(z.read('manifest.json'))
                assert manifest=={'task':'support-routing-es',**summary}
                seen=[]
                for filename,key in [('train.jsonl','training_sha256'),('evaluation.jsonl','evaluation_sha256')]:
                    raw_data=z.read(filename)
                    assert hashlib.sha256(raw_data).hexdigest()==summary[key]
                    rows=[json.loads(line)['messages'] for line in raw_data.splitlines()]
                    assert len(rows)==2 and all([m['role'] for m in r]==['system','user','assistant'] for r in rows)
                    seen.append({r[1]['content'] for r in rows})
                assert not seen[0]&seen[1]
            checksum=hashlib.sha256(target.read_bytes()).digest()
            again=subprocess.run(cmd,capture_output=True,text=True)
            assert again.returncode and hashlib.sha256(target.read_bytes()).digest()==checksum
            bad=json.loads(raw);bad['evaluation'][0]['q']=bad['training'][0]['q']
            invalid=Path(d)/'invalid.json';invalid.write_text(json.dumps(bad))
            output=Path(d)/'invalid.zip'
            rejected=subprocess.run(runner+[str(invalid),'--export-dataset',str(output)],capture_output=True,text=True)
            assert rejected.returncode and not output.exists()

def raw_import(ctx,p):
    ctx.set_offline(True)
    p.get_by_text('Import a local file',exact=True).click()
    data=('user,assistant\n'
          '"¿Dónde está el paquete de prueba?","En el almacén."\n'
          '"Dónde está el paquete de prueba","En el almacén."\n'
          '"Mi recibo de ejemplo parece incorrecto.","Revísalo con soporte."\n'
          '"Mi número es ６０４.５５５.０１３９.","Gracias."\n')
    p.locator('#local-source').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':data.encode()})
    p.locator('#import-label').fill('qa@example.test')
    p.locator('#local-rights').check()
    p.locator('#import').click()
    expect(p.locator('#source-status')).to_contain_text('Use a source label without contact details',timeout=1700)
    expect(p.locator('#to-two')).to_be_disabled()
    p.locator('#import-label').fill('Fictional practice batch')
    p.locator('#import').click()
    expect(p.locator('#source-status')).to_contain_text('2 messages imported')
    expect(p.locator('#source-status')).to_contain_text('1 duplicates')
    expect(p.locator('#source-status')).to_contain_text('1 possible contact details')
    p.locator('#to-two').click()
    expect(p.locator('#examples li')).to_have_count(2)
    assert '６０４' not in p.locator('#examples').inner_text()

def source_collisions(ctx,p):
    ctx.set_offline(True)
    def add(label,group,purpose,*questions):
        p.locator('#label').fill(label)
        p.locator('#group').fill(group)
        p.locator('#purpose').select_option(purpose)
        rows=[{'messages':[{'role':'user','content':question},{'role':'assistant','content':'Check the fictional support desk.'}]} for question in questions]
        p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':('\n'.join(map(json.dumps,rows))+'\n').encode()})
        p.locator('#allow').check()
        p.locator('#add').click()
    add('Training file','April—Tickets','train','Where is the fictional lamp?','¿Se puede abrir la factura?')
    expect(p.locator('#status')).to_have_text('Source added.')
    add('Same group','APRIL TICKETS','eval','¿Se ha enviado el paquete?')
    expect(p.locator('#status')).to_contain_text('group is already assigned',timeout=1700)
    expect(p.locator('#rows li')).to_have_count(1)
    add('Same question','Separate synthetic batch','eval','SE PUEDE ABRIR LA FACTURA')
    expect(p.locator('#warning')).to_contain_text('across training and evaluation')
    expect(p.locator('#bundle')).to_be_disabled()
    details=p.locator('#conflict-details')
    expect(details).to_contain_text('Training file (April—Tickets), example 2')
    expect(details).to_contain_text('Same question (Separate synthetic batch), example 1')
    expect(details).not_to_contain_text('SE PUEDE ABRIR LA FACTURA')
    p.get_by_text('Save or resume your draft',exact=True).click()
    saved=download(p,'#save-draft')
    p.once('dialog',lambda dialog:dialog.accept())
    p.locator('#open-draft').set_input_files({'name':'draft.json','mimeType':'application/json','buffer':saved})
    expect(p.locator('#draft-status')).to_have_text('Draft reopened: 2 sources.')
    expect(details).to_contain_text('Training file (April—Tickets), example 2')
    expect(p.locator('#bundle')).to_be_disabled()
    p.get_by_role('button',name='Remove Same question').click()
    add('Clean evaluation','Separate synthetic batch','eval','¿Se ha enviado el paquete?')
    data=json.loads(download(p,'#bundle'))
    assert len(data['train'])==2 and len(data['evaluation'])==1
    expect(details).to_be_hidden()

def source_structured_guard(ctx,p):
    ctx.set_offline(True)
    p.locator('#examples').click()
    expect(p.locator('#counts')).to_contain_text('2 training · 2 evaluation')
    p.locator('#label').fill('Fictional imported batch')
    p.locator('#group').fill('Independent July')
    p.locator('#purpose').select_option('train')
    normal={'messages':[{'role':'user','content':'Where is the blue card?'},{'role':'assistant','content':'In drawer C.'}]}
    structured={'messages':[{'role':'user','content':'Check the test package.'},{'role':'assistant','content':'Checking.','tool_calls':[{'id':'fictional-lookup'}]}]}
    def submit(*rows):
        p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':('\n'.join(map(json.dumps,rows))+'\n').encode()})
        p.locator('#allow').check()
        p.locator('#add').click()
    submit(normal,structured)
    expect(p.locator('#status')).to_contain_text('Line 2: tool calls or structured messages are not supported')
    expect(p.locator('#rows li')).to_have_count(2)
    expect(p.locator('#counts')).to_contain_text('2 training · 2 evaluation')
    submit(normal)
    expect(p.locator('#status')).to_have_text('Source added.')
    expect(p.locator('#counts')).to_contain_text('3 training · 2 evaluation')
    saved=json.loads(download(p,'#bundle'))
    assert saved['train'][-1]['messages']==normal['messages']
    assert len(saved['sources'])==3


def source_encoding_guard(ctx,p):
    ctx.set_offline(True)
    p.locator('#examples').click()
    p.locator('#label').fill('Fictional imported batch')
    p.locator('#group').fill('Independent August')
    p.locator('#purpose').select_option('train')
    normal={'messages':[{'role':'user','content':'¿Dónde está el café de muestra?'},{'role':'assistant','content':'En el cajón número tres.'}]}
    row=json.dumps(normal,ensure_ascii=False)+'\n'
    def submit(content):
        p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':content})
        p.locator('#allow').check()
        p.locator('#add').click()
    submit(row.encode('cp1252'))
    expect(p.locator('#status')).to_contain_text('This JSONL file is not valid UTF-8.')
    expect(p.locator('#counts')).to_contain_text('2 training · 2 evaluation')
    submit(row.encode('utf-8-sig'))
    expect(p.locator('#status')).to_have_text('Source added.')
    assert json.loads(download(p,'#bundle'))['train'][-1]['messages']==normal['messages']


def sources_draft(ctx,p):
    reopened=ctx.new_page()
    reopened.goto(BASE+'/tools/sources/')
    ctx.set_offline(True)
    def import_source(page,label,group,purpose,question):
        page.locator('#label').fill(label)
        page.locator('#group').fill(group)
        page.locator('#purpose').select_option(purpose)
        page.locator('#reference').fill('Fictional export 01')
        row={'messages':[{'role':'user','content':question},{'role':'assistant','content':'Check the fictional support desk.'}]}
        page.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':json.dumps(row).encode()+b'\n'})
        page.locator('#allow').check()
        page.locator('#add').click()
        expect(page.locator('#status')).to_have_text('Source added.')
    import_source(p,'Fictional training','June practice','train','¿Se puede abrir mi factura?')
    expect(p.locator('#bundle')).to_be_disabled()
    p.get_by_text('Save or resume your draft',exact=True).click()
    saved=download(p,'#save-draft')
    stored=json.loads(saved)
    assert stored['schema']=='recordline.sources-draft.v1' and len(stored['sources'])==1
    reopened.get_by_text('Save or resume your draft',exact=True).click()
    def restore(body):reopened.locator('#open-draft').set_input_files({'name':'draft.json','mimeType':'application/json','buffer':body})
    restore(saved)
    expect(reopened.locator('#draft-status')).to_have_text('Draft reopened: 1 source.')
    expect(reopened.locator('#counts')).to_have_text('1 training · 0 evaluation')
    stored['sources'][0]['permission_declared']=False
    restore(json.dumps(stored).encode())
    expect(reopened.locator('#draft-status')).to_contain_text('missing valid details or permission')
    expect(reopened.locator('#counts')).to_have_text('1 training · 0 evaluation')
    reopened.once('dialog',lambda dialog:dialog.dismiss())
    restore(saved)
    expect(reopened.locator('#draft-status')).to_have_text('Current sources kept.')
    import_source(reopened,'Fictional evaluation','July practice','eval','¿Ha salido el paquete?')
    data=json.loads(download(reopened,'#bundle'))
    assert [s['group'] for s in data['sources']]==['June practice','July practice']
    assert [s['id'] for s in data['sources']]==['s1','s2']
    assert data['sources'][0]['reference']=='Fictional export 01' and data['sources'][0]['permission_declared']
    assert len(data['train'])==len(data['evaluation'])==1


def company(ctx,p):
    p.get_by_role('link',name='Import files',exact=False).first.click()
    ctx.set_offline(True)
    src='user,assistant\n"Please verify phone or reference 604.555.0139.","I can verify the item."\n"Where is the red item?","In cabinet A."\n'
    p.locator('#rl-files').set_input_files({'name':'contact-qa@example.test.csv','mimeType':'text/csv','buffer':src.encode()})
    panel=p.locator('#rl-panel')
    panel.locator('[data-action="to-1"]').click()
    panel.locator('[data-action="to-2"]').click()
    p.locator('[data-step="3"]').click()
    expect(panel.locator('[data-action="train"]')).to_be_disabled()
    panel.get_by_role('button',name='Return to review').click()
    p.get_by_text('Add a note (optional)',exact=True).click()
    p.locator('#rl-note').fill('Fictional callback: qa@example.test')
    panel.locator('[data-action="edit"]').click()
    p.locator('#rl-edit-user').fill('The sticker says 609.711.206.')
    panel.locator('[data-action="save"]').click()
    expect(panel.get_by_role('alert')).to_contain_text('number is still ambiguous',timeout=1700)
    expect(p.locator('#rl-edit-user')).to_have_value('The sticker says 609.711.206.')
    panel.locator('[data-action="cancel"]').click()
    panel.locator('[data-action="exclude"]').click()
    panel.locator('[data-action="to-3"]').click()
    assert b'604.555.0139' not in download(p,'[data-action="train"]')
    if panel.locator('[data-action="audit-json"]').is_hidden():
        panel.get_by_text('More formats and technical options',exact=True).click()
    audit=download(p,'[data-action="audit-json"]')
    assert b'qa@example.test' not in audit and b'604.555.0139' not in audit
    assert b'Fictional callback' in audit and b'exclude' in audit
    csv_audit=download(p,'[data-action="audit-csv"]')
    for log in (audit,csv_audit):
        assert b'qa@example.test' not in log and b'[EMAIL_' in log
    expect(panel.locator('[data-action="eval"]')).to_have_count(0)
    rows=json.loads(audit)
    assert rows[0]['record']==1 and rows[1]['record']==2
    assert '[EMAIL_' in rows[0]['source'] and '[EMAIL_' in rows[1]['source']


def review_checkpoint(ctx,p):
    reopened=ctx.new_page()
    reopened.goto(BASE+'/tools/prepare/#app')
    p.goto(BASE+'/tools/prepare/#app')
    ctx.set_offline(True)
    rows='user,assistant\n"Phone or reference 604.555.0139?","I can verify the item."\n"Was the fictional receipt sent?",""\n"Where is the red item?","In cabinet A."\n'
    p.locator('#rl-files').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':rows.encode()})
    panel=p.locator('#rl-panel')
    panel.locator('[data-action="to-1"]').click()
    panel.locator('[data-action="to-2"]').click()
    p.get_by_text('Add a note (optional)',exact=True).click()
    p.locator('#rl-note').fill('First example excluded after review.')
    panel.locator('[data-action="exclude"]').click()
    try:
        p.once('dialog',lambda d:d.accept())
        project=download(p,'#rl-save')
    except Exception as e:
        raise AssertionError('No save action available during review') from e
    assert len(json.loads(project)['decisions'])==1
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    expect(p.locator('#rl-workspace-title')).to_be_visible()
    reopened.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':project})
    expect(reopened.locator('#rl-announce')).to_contain_text('1 decisions pending')
    reopened.locator('#workbench [data-step="3"]').click()
    expect(reopened.locator('[data-action="train"]')).to_be_disabled()
    reopened.get_by_role('button',name='Return to review').click()
    reopened.locator('[data-action="exclude"]').click()
    reopened.locator('#rl-panel [data-action="to-3"]').click()
    assert len(download(reopened,'[data-action="train"]').splitlines())==1
    reopened.get_by_text('More formats and technical options',exact=True).click()
    audit=download(reopened,'[data-action="audit-json"]')
    assert b'First example excluded after review.' in audit
    legacy=json.loads(project)
    legacy['decisions'][0].update(decision='edit',user='The sticker says 609.711.206.',assistant='I can check the label.')
    reopened.once('dialog',lambda dialog:dialog.accept())
    reopened.locator('#rl-restore').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':json.dumps(legacy).encode()})
    expect(reopened.locator('#rl-announce')).to_contain_text('2 decisions pending')
    reopened.locator('#workbench [data-step="2"]').click()
    expect(reopened.locator('#rl-panel')).to_contain_text('Previous edit needs another look')
    reopened.locator('#rl-panel [data-action="edit"]').click()
    reopened.locator('#rl-edit-user').fill('Can you check this sticker for me?')
    reopened.locator('#rl-panel [data-action="save"]').click()
    expect(reopened.locator('#rl-announce')).to_contain_text('1 decision remaining')

def protect_review_edit(ctx,p):
    p.goto(BASE+'/tools/prepare/#app')
    ctx.set_offline(True)
    rows='user,assistant\n"Was the red item sent?",""\n"Was the blue item sent?",""\n"Where is the green item?","In cabinet A."\n'
    p.locator('#rl-files').set_input_files({'name':'test.csv','mimeType':'text/csv','buffer':rows.encode()})
    panel=p.locator('#rl-panel')
    panel.locator('[data-action="to-1"]').click()
    panel.locator('[data-action="to-2"]').click()
    panel.locator('[data-action="edit"]').click()
    p.locator('#rl-edit-assistant').fill('It was not sent in this fictional case.')
    p.get_by_text('Add a note (optional)',exact=True).click()
    p.locator('#rl-note').fill('Fictional answer confirmed.')
    seen=[]
    def dismiss(d):seen.append(d.message);d.dismiss()
    p.once('dialog',dismiss)
    panel.locator('[data-action="next-review"]').click()
    assert seen[-1]=='Leave this example without applying your changes?'
    expect(p.locator('#rl-edit-assistant')).to_have_value('It was not sent in this fictional case.')
    p.once('dialog',dismiss)
    p.locator('#workbench [data-step="3"]').click()
    assert len(seen)==2 and seen[-1].startswith('Leave this example')
    expect(p.locator('#rl-note')).to_have_value('Fictional answer confirmed.')
    p.once('dialog',lambda d:(seen.append(d.message),d.accept()))
    draft=json.loads(download(p,'#rl-save'))
    assert seen[-1].startswith('This backup includes completed decisions only.')
    assert not draft['decisions']
    expect(p.locator('#rl-note')).to_have_value('Fictional answer confirmed.')
    panel.locator('[data-action="save"]').click()
    expect(p.locator('#rl-announce')).to_contain_text('1 decision remaining')
    expect(panel).to_contain_text('Was the blue item sent?')
    panel.locator('[data-action="exclude"]').click()
    panel.locator('[data-action="to-3"]').click()
    output=download(p,'[data-action="train"]')
    assert b'It was not sent in this fictional case.' in output
    assert b'Was the blue item sent?' not in output


def compare_source_excerpt(ctx,p):
    reopened=ctx.new_page()
    reopened.goto(BASE+'/tools/prepare/#app')
    p.goto(BASE+'/tools/prepare/#app')
    ctx.set_offline(True)
    p.get_by_role('button',name='Add examples',exact=True).first.click()
    p.locator('#rl-source-kind').select_option('authorized')
    p.locator('#rl-source-ref').fill('Fictional support policy, section A')
    excerpt='Training proof excerpt: orange labels must stay visible.'
    p.locator('#rl-collect-evidence').fill(excerpt)
    p.locator('#rl-collect-user').fill('How should I pack the sample box?')
    p.locator('#rl-collect-assistant').fill('Pack it with the label facing up.')
    p.locator('#rl-collect-submit').click()
    expect(p.locator('#rl-collect-alert')).to_contain_text('Confirm that you can use these examples')
    p.locator('#rl-source-rights').check()
    p.locator('#rl-collect-submit').click()
    panel=p.locator('#rl-panel')
    panel.get_by_text('Show original record',exact=True).click()
    expect(panel.get_by_text(excerpt,exact=False)).to_be_visible()
    p.once('dialog',lambda d:d.accept())
    saved=download(p,'#rl-save')
    assert excerpt.encode() in saved
    reopened.locator('#rl-restore').set_input_files({'name':'project.json','mimeType':'application/json','buffer':saved})
    reopened.get_by_text('Show original record',exact=True).click()
    expect(reopened.locator('#rl-panel')).to_contain_text(excerpt)
    p.locator('#workbench [data-step="3"]').click()
    training=download(p,'[data-action="train"]')
    assert excerpt.encode() not in training and b'Pack it with the label facing up.' in training
    p.get_by_text('More formats and technical options',exact=True).click()
    audit=download(p,'[data-action="audit-json"]')
    assert excerpt.encode() not in audit and b'Fictional support policy' in audit
    expect(p.locator('[data-action="eval"]')).to_have_count(0)


def jsonl_bytes():
    row={'messages':[{'role':'user','content':'¿Dónde está el café de muestra?'},{'role':'assistant','content':'En el cajón número tres.'}]}
    return row,(json.dumps(row,ensure_ascii=False)+'\n')

def prep_jsonl_encoding(ctx,p):
    p.get_by_role('link',name='Import files',exact=False).first.click()
    ctx.set_offline(True)
    row,text=jsonl_bytes()
    target=p.locator('#rl-files')
    def upload(encoding):
        target.set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':text.encode(encoding)})
    for encoding in ('cp1252','utf-16'):
        upload(encoding)
    expect(p.get_by_text('This JSONL file is not valid UTF-8.',exact=False)).to_have_count(2)
    for _ in range(2): p.get_by_role('button',name='Remove test.jsonl',exact=True).first.click()
    upload('utf-8-sig')
    p.locator('#workbench [data-step="3"]').click()
    actual=download(p,'[data-action="train"]').decode().splitlines()
    assert len(actual)==1
    assert json.loads(actual[0])['messages']==row['messages']

def guided_jsonl_encoding(ctx,p):
    ctx.set_offline(True)
    p.get_by_text('Import a local file',exact=True).click()
    _,text=jsonl_bytes()
    other={'user':'¿Cuándo saldrá el paquete?','assistant':'El martes.'}
    text+=json.dumps(other,ensure_ascii=False)+'\n'
    p.locator('#import-label').fill('Fictional practice batch')
    def upload(encoding):
        p.locator('#local-source').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':text.encode(encoding)})
        p.locator('#local-rights').check()
        p.locator('#import').click()
    upload('cp1252')
    expect(p.locator('#source-status')).to_contain_text('This JSONL file is not valid UTF-8.')
    expect(p.locator('#to-two')).to_be_disabled()
    upload('utf-8-sig')
    expect(p.locator('#source-status')).to_contain_text('2 messages imported')
    p.locator('#to-two').click()
    expect(p.locator('#examples li')).to_have_count(2)
    expect(p.locator('#examples')).to_contain_text('¿Dónde está el café de muestra?')

def email_transfer_encoding(ctx,p):
    p.get_by_role('link',name='Import files',exact=False).first.click()
    ctx.set_offline(True)
    def eml(body):
        return ("From: sample-agent@example.test\nContent-Type: text/plain; charset=UTF-8\n"
                "Content-Transfer-Encoding: quoted-printable\nSubject: Fictional reply\n\n"+body)
    valid=eml("Recoge el caf=C3=A9 en el =\nmostrador.\n\nOn Monday, sample customer wrote:\n> Where is the sample coffee?\n")
    bad_escape=eml("This corrupted reply =ZZ must not be trainable.\n\nOn Monday, sample customer wrote:\n> Is the red package ready?\n")
    bad_charset=eml("This incomplete byte =C3 must not be trainable.\n\nOn Monday, sample customer wrote:\n> Is the blue package ready?\n")
    mbox=("From sample-agent@example.test Tue Dec 8 10:00:00 2026\n"+bad_escape+
          "From sample-agent@example.test Tue Dec 8 11:00:00 2026\n"+bad_charset)
    p.locator('#rl-files').set_input_files([
        {'name':'corrupted.mbox','mimeType':'application/mbox','buffer':mbox.encode()},
        {'name':'valid.eml','mimeType':'message/rfc822','buffer':valid.encode()}])
    panel=p.locator('#rl-panel')
    panel.locator('[data-action="to-1"]').click()
    panel.locator('[data-action="to-2"]').click()
    for _ in range(2):
        expect(panel).to_contain_text('Email could not be read')
        expect(panel.locator('[data-action="keep"]')).to_be_disabled()
        panel.locator('[data-action="exclude"]').click()
    expect(panel).to_contain_text('Recoge el café en el mostrador.')
    panel.locator('[data-action="keep"]').click()
    panel.locator('[data-action="to-3"]').click()
    actual=download(p,'[data-action="train"]').decode().splitlines()
    assert len(actual)==1
    assert [m['content'] for m in json.loads(actual[0])['messages']]==['Where is the sample coffee?','Recoge el café en el mostrador.']


def fictional_faq_first_visit(ctx,p):
    p.goto(BASE+'/tools/prepare/#app')
    ctx.set_offline(True)
    p.get_by_role('button',name='Add examples',exact=True).first.click()
    chooser=p.get_by_role('button',name='Try a fictional FAQ example',exact=True)
    p.locator('#rl-collect-user').fill('My first unsaved idea.')
    p.once('dialog',lambda dialog:dialog.dismiss())
    chooser.click()
    expect(p.locator('#rl-collect-user')).to_have_value('My first unsaved idea.')
    p.once('dialog',lambda dialog:dialog.accept())
    chooser.click()
    source=p.locator('#rl-collect-evidence').input_value()
    assert 'Fictional policy' in source
    expect(p.locator('#rl-source-kind')).to_have_value('synthetic')
    expect(p.locator('#rl-source-rights')).not_to_be_checked()
    p.locator('#rl-collect-submit').click()
    expect(p.locator('#rl-collect-alert')).to_contain_text('Confirm that you can use these examples')
    p.locator('#rl-source-rights').check()
    p.locator('#rl-collect-submit').click()
    p.get_by_text('Show original record',exact=True).click()
    expect(p.locator('#rl-panel')).to_contain_text('Fictional policy')
    p.locator('#workbench [data-step="3"]').click()
    actual=download(p,'[data-action="train"]').decode().splitlines()
    assert len(actual)==1 and 'Fictional policy' not in actual[0]
    assert [m['content'] for m in json.loads(actual[0])['messages']]==['Where can I download the receipt for my poster?','Open your order history, select the poster order, and choose Download receipt.']


def dataset_prep_to_sources(ctx,p):
    evaluation=ctx.new_page()
    evaluation.goto(BASE+'/tools/prepare/#app')
    p.goto(BASE+'/tools/prepare/#app')
    def prepare(tab,name,text,exclude=False):
        tab.locator('#rl-files').set_input_files({'name':name,'mimeType':'text/csv','buffer':text.encode()})
        tab.locator('#rl-panel [data-action="to-1"]').click()
        tab.locator('#rl-panel [data-action="to-3"], #workbench [data-step="3"]').first.click()
        if exclude:
            expect(tab.locator('[data-action="train"]')).to_be_disabled()
            expect(tab.get_by_role('link',name='Open Project Sources',exact=True)).to_have_count(0)
            tab.get_by_role('button',name='Return to review').click()
            tab.locator('[data-action="exclude"]').click()
            tab.locator('#workbench [data-step="3"]').click()
        return download(tab,'[data-action="train"]')
    train=prepare(p,'fictional-training.csv',
                  'user,assistant\nWhere is the blue paper?,In cabinet A.\nHow do I download an invoice?,Open order history.\nFictional reference 609.711.206?,Check the label.\n',True)
    test=prepare(evaluation,'fictional-eval.csv',
                 'user,assistant\nIs the green card still in stock?,Check catalog A.\nHow can I shift delivery?,Open the shipment details.\n')
    assert b'609.711.206' not in train and len(train.splitlines())==2 and len(test.splitlines())==2
    with ctx.expect_page() as tab: p.get_by_role('link',name='Open Project Sources',exact=True).click()
    sources=tab.value
    sources.wait_for_url('**/tools/sources/')
    expect(p.get_by_role('heading',name='Your training file is ready.')).to_be_visible()
    ctx.set_offline(True)
    for label,group,purpose,buffer in [('Blue training set','Blue batch','train',train),('Green evaluation set','Green batch','eval',test)]:
        sources.locator('#kind').select_option('synthetic')
        sources.locator('#label').fill(label)
        sources.locator('#group').fill(group)
        sources.locator('#purpose').select_option(purpose)
        sources.locator('#file').set_input_files({'name':group+'.jsonl','mimeType':'application/x-ndjson','buffer':buffer})
        sources.locator('#allow').check()
        sources.locator('#add').click()
        expect(sources.locator('#status')).to_have_text('Source added.')
    final=json.loads(download(sources,'#bundle'))
    for split,data in [('train',train),('evaluation',test)]:
        assert [x['messages'] for x in final[split]]==[json.loads(row)['messages'] for row in data.splitlines()]
    assert [x['group'] for x in final['sources']]==['Blue batch','Green batch']


def license_text_in_audit(ctx,p):
    p.goto(BASE+'/tools/prepare/#app')
    ctx.set_offline(True)
    p.get_by_role('button',name='Add examples',exact=True).first.click()
    p.locator('#rl-source-kind').select_option('licensed')
    p.locator('#rl-source-ref').fill('Fictional own test, chapter B')
    original='Attribution required. Fictional contact license-editor@example.test.'
    p.locator('#rl-license').fill(original)
    p.locator('#rl-collect-user').fill('Where is the fictional poster?')
    p.locator('#rl-collect-assistant').fill('On the upper shelf.')
    p.locator('#rl-source-rights').check()
    p.locator('#rl-collect-submit').click()
    p.once('dialog',lambda d:d.accept())
    backup=download(p,'#rl-save')
    assert original.encode() in backup
    p.locator('#workbench [data-step="3"]').click()
    train=download(p,'[data-action="train"]')
    assert b'license-editor@example.test' not in train and b'On the upper shelf.' in train
    p.get_by_text('More formats and technical options',exact=True).click()
    audit=download(p,'[data-action="audit-json"]')
    csv_audit=download(p,'[data-action="audit-csv"]')
    for exported in (audit,csv_audit):
        assert b'license-editor@example.test' not in exported
    license_value=json.loads(audit)[0]['license']
    assert license_value.startswith('Attribution required.') and '[EMAIL_' in license_value and license_value in csv_audit.decode()


def move_source_group(ctx,p):
    ctx.set_offline(True)
    def add(label,group,purpose,question):
        p.locator('#label').fill(label)
        p.locator('#group').fill(group)
        p.locator('#purpose').select_option(purpose)
        p.locator('#kind').select_option('public')
        p.locator('#license').fill('Fictional research license')
        p.locator('#reference').fill('Fictional release 03')
        row={'messages':[{'role':'user','content':question},{'role':'assistant','content':'Check the fictional guide.'}]}
        p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':(json.dumps(row)+'\n').encode()})
        p.locator('#allow').check()
        p.locator('#add').click()
        expect(p.locator('#status')).to_have_text('Source added.')
    add('Lamp batch A','May—Lamps','train','How do I return a lamp?')
    add('Lamp batch B','MAY LAMPS','train','How do I repair a socket?')
    add('Independent training batch','Control group','train','How do I return a lamp?')
    add('Held-out glasses','Held out','eval','How can I adjust the glasses?')
    forward=p.get_by_role('button',name='Move group May—Lamps to evaluation',exact=True)
    p.once('dialog',lambda dialog:dialog.dismiss())
    forward.click()
    expect(p.locator('#counts')).to_have_text('2 training · 1 evaluation · 1 identical copies skipped')
    prompts=[]
    def approve(dialog):
        prompts.append(dialog.message)
        dialog.accept()
    p.once('dialog',approve)
    forward.click()
    assert 'all 2 source(s)' in prompts[0] and 'permission' in prompts[0]
    expect(p.locator('#split-status')).to_have_text('Moved 2 source(s) to evaluation.')
    expect(p.locator('#rows li').filter(has_text='Lamp batch B')).to_contain_text('Evaluation')
    expect(p.locator('#warning')).to_contain_text('across training and evaluation')
    expect(p.locator('#bundle')).to_be_disabled()
    back=p.get_by_role('button',name='Move group May—Lamps to training',exact=True)
    expect(back).to_be_focused()
    p.once('dialog',lambda dialog:dialog.accept())
    back.click()
    data=json.loads(download(p,'#bundle'))
    for src in data['sources'][:2]:
        assert src['purpose']=='train' and src['license']=='Fictional research license' and src['reference']=='Fictional release 03'
    assert len(data['train'])==2 and len(data['evaluation'])==1
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')


def distinct_answers(ctx,p):
    ctx.set_offline(True)
    def add(label,purpose,pairs):
        p.locator('#label').fill(label)
        p.locator('#group').fill(label)
        p.locator('#purpose').select_option(purpose)
        rows=[{'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]} for q,a in pairs]
        p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':('\n'.join(map(json.dumps,rows))+'\n').encode()})
        p.locator('#allow').check();p.locator('#add').click()
        expect(p.locator('#status')).to_have_text('Source added.')
    original=[('What is the fictional identifier?', 'Use code AbC-123.'),('What is the fictional label?', '  Print LEFT  RIGHT.\n')]
    add('Original training export','train',original)
    add('Exact duplicates','train',original)
    add('Held-out synthetic export','eval',[('Where is the fictional ticket?','In the inbox.')])
    expect(p.locator('#counts')).to_have_text('2 training · 1 evaluation · 2 identical copies skipped')
    expect(p.locator('#bundle')).to_be_enabled()
    add('Disagreeing training export','train',[(original[0][0],'Use code ABC-123.'),(original[1][0],'  Print LEFT RIGHT.\n')])
    expect(p.locator('#bundle')).to_be_disabled()
    expect(p.locator('#train')).to_be_disabled()
    expect(p.locator('#eval')).to_be_disabled()
    for n,item in enumerate(p.locator('#conflict-list li').all(),start=1):
        assert f'example {n}' in item.inner_text() and 'Conflicting answers' in item.inner_text()
        assert 'AbC-123' not in item.inner_text() and 'LEFT' not in item.inner_text()
    expect(p.locator('#conflict-list li')).to_have_count(2)
    p.get_by_role('button',name='Remove Disagreeing training export',exact=True).click()
    exported=[json.loads(line)['messages'][1]['content'] for line in download(p,'#train').decode().splitlines()]
    assert exported==[a for _,a in original]


def verified_sid(ctx,p):
    ctx.set_offline(True)
    p.get_by_role('button',name='Find a sample source',exact=True).click()
    expect(p.locator('#sid-source > summary')).to_be_focused()
    expect(p.locator('#sid-source a').first).to_have_attribute('href','https://huggingface.co/datasets/luigicfilho/sid')
    p.locator('#sid-file').set_input_files({'name':'train.csv','mimeType':'text/csv','buffer':b'"text","label","language"\n"Necesito arreglar un cargo de prueba","dispute_charge","es"\n"Mi pedido de ejemplo sigue pendiente","track_order","es"\n'})
    p.locator('#sid-add').click()
    expect(p.locator('#sid-status')).to_contain_text('Confirm that you are allowed')
    p.locator('#sid-rights').check();p.locator('#sid-add').click()
    expect(p.locator('#sid-status')).to_contain_text('does not match the linked SID revision')
    expect(p.locator('#to-two')).to_be_disabled()
    p.get_by_role('button',name='Import my files',exact=True).click()
    expect(p.locator('#local-import > summary')).to_be_focused()
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if not os.getenv('RECORDLINE_QA_SID_FILE'): return
    p.locator('#sid-file').set_input_files(os.environ['RECORDLINE_QA_SID_FILE'])
    p.locator('#sid-add').click()
    expect(p.locator('#sid-status')).to_contain_text('messages added',timeout=8000)
    p.locator('#to-two').click()
    expect(p.locator('#organize-status')).to_contain_text('still need a category')
    records=p.locator('#examples li').all()
    assert 2<=len(records)<=12
    for row in records:
        expect(row).to_contain_text('Spanish · rev. 43fad0f · declared MIT')
        expect(row.locator('select')).to_have_value('')


def per_category_evaluation(ctx,p):
    ctx.set_offline(True)
    p.locator('#sample').click()
    p.locator('#to-three').click()
    p.get_by_text('Evaluate with my own examples',exact=True).click()
    p.locator('#evaluation-origin').fill('Independent fictional theatre desk')
    p.locator('#evaluation-text').fill('El conserje no ha recibido el paquete del teatro.\nEl lector de códigos del vestíbulo se apaga.\nLa pantalla del quiosco se queda congelada.')
    p.locator('#evaluation-rights').check()
    p.locator('#evaluation-synthetic').check()
    p.locator('#evaluation-add').click()
    for i,category in enumerate(('shipping','technical','technical')):
        p.locator(f'#eval-category-{i}').select_option(category)
    p.locator('#fit').click()
    expect(p.get_by_role('table',name='Correct predictions by category')).to_be_visible()
    p.locator('#comparison-details summary').click()
    detail=p.locator('#comparison-cases li').all()
    table=p.locator('#comparison-by-category')
    expect(table.locator('tr')).to_have_count(6)
    for name in ('Billing','Returns','Account','Unclear'):
        expect(table.get_by_role('row',name=name+' Not tested',exact=True)).to_be_visible()
    for label,count in [('Shipping',1),('Technical support',2)]:
        entries=[row for row in detail if row.locator('[data-answer="expected"]').inner_text()=='Expected: '+label]
        before=sum(row.locator('[data-answer="before"]').inner_text()=='Before: '+label for row in entries)
        after=sum(row.locator('[data-answer="after"]').inner_text()=='After: '+label for row in entries)
        row=table.get_by_role('row').filter(has=p.get_by_role('rowheader',name=label,exact=True))
        assert row.locator('td').all_text_contents()==[f'{before} / {count}',f'{after} / {count}']
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    p.locator('#eval-category-0').select_option('billing')
    expect(p.get_by_role('table',name='Correct predictions by category')).to_be_hidden()
    p.locator('#fit').click()
    expect(table.get_by_role('row',name='Shipping Not tested',exact=True)).to_be_visible()


def first_time_practice(ctx,p):
    expect(p.locator('#practice')).to_be_visible()
    p.get_by_role('link',name='Open the practice batch',exact=False).click()
    p.wait_for_url('**/tools/prepare/#example')
    ctx.set_offline(True)
    expect(p.locator('#rl-workspace-title')).to_be_visible()
    p.locator('#workbench [data-step="3"]').click()
    expect(p.locator('[data-action="train"]')).to_be_disabled()
    p.get_by_role('button',name='Return to review').click()
    actions=p.locator('#rl-panel [data-action="exclude"]')
    n=0
    while actions.count():
        actions.click()
        n+=1
        assert n<=8
    assert n>=3
    p.locator('#workbench [data-step="3"]').click()
    raw=download(p,'[data-action="train"]')
    recovered=[json.loads(line)['messages'] for line in raw.splitlines()]
    assert len(recovered)+n==8
    assert b'[EMAIL_' in raw and b'sam@example.test' not in raw and b'609.711.206' not in raw
    p.get_by_text('More formats and technical options',exact=True).click()
    audit=json.loads(download(p,'[data-action="audit-json"]'))
    assert len(audit)==8 and sum(row['decision']=='exclude' for row in audit)==n
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')


def training_handoff(ctx,p):
    p.locator('#workbench [data-step="2"]').click()
    actions=p.locator('#rl-panel [data-action="exclude"]')
    n=0
    while actions.count():
        actions.click();n+=1
        assert n<=8
    p.locator('#workbench [data-step="3"]').click()
    p.get_by_text('More formats and technical options',exact=True).click()
    expect(p.get_by_role('button',name='Axolotl config fragment',exact=False)).to_be_visible()
    train=download(p,'[data-action="train"]')
    config=download(p,'[data-action="axolotl"]')
    rows=[json.loads(line) for line in train.splitlines()]
    assert len(rows)==8-n and len(rows)>0
    for row in rows:
        assert set(row)=={'messages'}
        assert [msg['role'] for msg in row['messages']]==['user','assistant']
        assert all(set(msg)=={'role','content'} and isinstance(msg['content'],str) and msg['content'].strip() for msg in row['messages'])
    assert b'path: ./train.jsonl' in config and b'type: chat_template' in config
    if os.getenv('RECORDLINE_QA_HANDOFF'):
        folder=Path(os.environ['RECORDLINE_QA_HANDOFF'])
        (folder/'train.jsonl').write_bytes(train)
        (folder/'axolotl.yml').write_bytes(config)
    p.get_by_text('Using this dataset',exact=True).click()
    p.get_by_role('link',name='Compare training and local runtime options').click()
    p.wait_for_url('**/guides/#after-export')
    handoff=p.locator('#after-export')
    expect(handoff).to_contain_text('not import the training JSONL')
    expect(handoff).to_contain_text('Not a route for new users')
    expect(handoff.get_by_role('link',name='Compare Colab, Kaggle and Runpod in Model Planner')).to_have_attribute('href','/tools/model-planner/')
    assert handoff.locator('dl a').count()==4
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')


def frozen_snapshot(ctx,p):
    from io import BytesIO
    ctx.set_offline(True)
    p.locator('#examples').click()
    original={key+'.jsonl':download(p,'#'+key) for key in ('train','eval')}
    first=download(p,'#snapshot')
    assert first==download(p,'#snapshot')
    def inspect(zipped,expected):
        with zipfile.ZipFile(BytesIO(zipped)) as f:
            assert f.testzip() is None
            assert set(f.namelist())=={'train.jsonl','eval.jsonl','manifest.json'}
            m=json.loads(f.read('manifest.json'))
            assert set(m)=={'schema','snapshot_id','algorithm','files'} and m['algorithm']=='sha256'
            for name in ('train.jsonl','eval.jsonl'):
                b=f.read(name)
                assert b==expected[name]
                assert m['files'][name]=={'rows':len(b.splitlines()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
            preimage=m['schema']+'\ntrain.jsonl:'+m['files']['train.jsonl']['sha256']+'\neval.jsonl:'+m['files']['eval.jsonl']['sha256']+'\n'
            assert m['snapshot_id']==hashlib.sha256(preimage.encode()).hexdigest()
            assert 'Fictional training tickets' not in f.read('manifest.json').decode()
            return m
    old=inspect(first,original)
    p.get_by_role('button',name='Remove Fictional evaluation tickets',exact=True).click()
    expect(p.locator('#snapshot')).to_be_disabled()
    p.locator('#label').fill('Alternate fictional eval')
    p.locator('#group').fill('Independent synthetic')
    p.locator('#purpose').select_option('eval')
    row={'messages':[{'role':'user','content':'¿Dónde está el mostrador del auditorio?'},{'role':'assistant','content':'En la planta baja.'}]}
    p.locator('#file').set_input_files({'name':'test.jsonl','mimeType':'application/x-ndjson','buffer':(json.dumps(row,ensure_ascii=False)+'\n').encode()})
    p.locator('#allow').check();p.locator('#add').click()
    expect(p.locator('#snapshot')).to_be_enabled()
    second=inspect(download(p,'#snapshot'),{'train.jsonl':original['train.jsonl'],'eval.jsonl':download(p,'#eval')})
    assert second['snapshot_id']!=old['snapshot_id']
    assert second['files']['train.jsonl']==old['files']['train.jsonl']
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')

def inspect_disagreement(ctx,p):
    ctx.set_offline(True)
    p.locator('#sample').click()
    p.locator('#to-three').click()
    p.get_by_text('Evaluate with my own examples',exact=True).click()
    p.locator('#evaluation-origin').fill('Independent fictional library')
    p.locator('#evaluation-text').fill('No encuentro la pantalla de la biblioteca de prueba.\nEl repartidor del teatro no trajo la caja.')
    p.locator('#evaluation-rights').check();p.locator('#evaluation-synthetic').check()
    p.locator('#evaluation-add').click()
    for sel in p.locator('#evaluation-list select').all():sel.select_option('shipping')
    p.locator('#fit').click()
    p.locator('#comparison-details summary').click()
    first=p.locator('#comparison-cases li').first
    initial=first.locator('[data-answer="after"]').inner_text().split(': ',1)[1]
    fixture='billing' if initial!='Billing' else 'account'
    p.locator('#eval-category-0').select_option(fixture)
    p.locator('#fit').click()
    p.locator('#comparison-details summary').click()
    p.locator('#comparison-filter-category').select_option(fixture)
    p.locator('#comparison-filter-outcome').select_option('incorrect')
    expect(p.locator('#comparison-filter-status')).to_have_text('Showing 1 of 2 cases.')
    expect(first).to_be_visible()
    expect(p.locator('#comparison-cases li').nth(1)).to_be_hidden()
    first.get_by_role('button',name='Review reference label').click()
    expect(p.locator('#eval-category-0')).to_be_focused()
    p.locator('#eval-category-0').select_option('shipping')
    expect(p.locator('#result-panel')).to_be_hidden()
    p.locator('#fit').click()
    p.locator('#comparison-details summary').click()
    expect(p.locator('#comparison-filter-status')).to_have_text('Showing 2 of 2 cases.')
    p.locator('#comparison-filter-category').select_option('technical')
    expect(p.locator('#comparison-filter-status')).to_have_text('No cases match these filters.')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')


def dataset_discovery(browser,mobile):
    from urllib.parse import urlparse,parse_qs
    cfg=dict(mobile);cfg['viewport']={'width':412,'height':900}
    ctx=browser.new_context(**cfg)
    ctx.set_default_timeout(5000)
    requested=[]
    def intercept(route):
        u=urlparse(route.request.url);requested.append(parse_qs(u.query))
        if requested[-1].get('search')==['offline']:
            route.abort();return
        route.fulfill(json=[
            {'id':'examples/synthetic-support','private':False,'gated':False,'sha':'1'*40,'tags':['language:es','task_categories:text-classification','license:mit']},
            {'id':'examples/unknown-terms','private':False,'gated':False,'tags':['language:es','task_categories:text-classification']},
            {'id':'examples/english-only','private':False,'gated':False,'tags':['language:en','task_categories:text-classification']},
            {'id':'examples/private','private':True,'gated':False,'tags':['language:es','task_categories:text-classification']},
            {'id':'examples/gated','private':False,'gated':'manual','tags':['language:es','task_categories:text-classification']}
        ],headers={'Access-Control-Allow-Origin':BASE})
    ctx.route('https://huggingface.co/api/datasets?*',intercept)
    p=ctx.new_page()
    p.goto(BASE+'/tools/find-data/')
    assert not requested
    p.locator('#keyword').fill('qa@example.test')
    p.locator('#submit').click()
    expect(p.locator('#status')).to_contain_text('Do not enter')
    assert not requested
    p.locator('#support-example').click()
    expect(p.locator('#status')).to_contain_text('2 public candidates')
    assert requested==[{'full':['true'],'limit':['16'],'search':['support'],'filter':['language:es','task_categories:text-classification']}]
    expect(p.locator('#results li')).to_have_count(2)
    expect(p.locator('#results li').nth(1)).to_contain_text('not listed')
    first=p.locator('#results li').first
    expect(first.get_by_role('link',name='Browse files at this revision')).to_have_attribute('href','https://huggingface.co/datasets/examples/synthetic-support/tree/'+'1'*40)
    p.locator('#keyword').fill('offline')
    p.locator('#submit').click()
    expect(p.locator('#status')).to_contain_text('Could not reach')
    expect(p.locator('#results li')).to_have_count(0)
    p.locator('#support-example').click()
    expect(first).to_be_visible()
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    first.get_by_role('link',name='Record this source').click()
    expect(p.locator('#reference')).to_have_value('https://huggingface.co/datasets/examples/synthetic-support/tree/'+'1'*40)
    expect(p.locator('#license')).to_have_value('')
    expect(p.locator('#allow')).not_to_be_checked()
    expect(p.locator('#file')).to_have_value('')
    expect(p.locator('#rows li')).to_have_count(0)
    assert len(requested)==3
    ctx.close()
    print('Mobile user finds a dataset and records the source without importing PASS',flush=True)


def starter_needs_verified_files(browser,mobile):
    cfg=dict(mobile);cfg['viewport']={'width':412,'height':900}
    ctx=browser.new_context(**cfg);ctx.set_default_timeout(5000)
    p=ctx.new_page();calls=[]
    def intercept(route):
        calls.append(route.request.url)
        route.fulfill(body='{"synthetic":true}\n',content_type='text/plain',headers={'Access-Control-Allow-Origin':BASE})
    ctx.route('https://huggingface.co/datasets/neurocheckout-ai/**',intercept)
    p.goto(BASE+'/tools/find-data/#routing-starter')
    p.locator('#starter-load').click()
    expect(p.locator('#starter-status')).to_contain_text('Confirm')
    assert not calls
    p.locator('#starter-rights').check()
    p.locator('#starter-load').click()
    expect(p.locator('#starter-status')).to_contain_text('did not match the pinned source')
    expect(p.locator('#starter-downloads')).to_be_hidden()
    assert len(calls)==2 and all('/raw/9348de8280f3dc75537cdd1e9fb61e23a6efec0a/' in x for x in calls)
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    ctx.close()
    print('Mobile starter requires permission and rejects an unverified source PASS',flush=True)


def add_reviewed_batch(ctx,p):
    source=ctx.new_page()
    source.goto(BASE+'/tools/sources/#add-batch')
    ctx.set_offline(True)
    expect(p.locator('#project')).to_be_disabled()
    p.locator('#sample').click()
    expect(p.locator('#project')).to_be_disabled()
    for i in range(1,7):p.get_by_role('button',name=f'Mark reviewed example {i}',exact=True).click()
    batch=download(p,'#project')
    data=json.loads(batch)
    assert data['schema']=='recordline.source-handoff.v1'
    assert len(data['sources'])==6 and {x['kind'] for x in data['sources']}=={'synthetic'}
    assert sum(x['purpose']=='train' for x in data['sources'])==3
    source.locator('#examples').click()
    expect(source.locator('#counts')).to_have_text('2 training · 2 evaluation')
    assert source.locator('#add-batch').evaluate('el=>el.open')
    def inspect(contents):
        source.locator('#handoff-file').set_input_files({'name':'test.json','mimeType':'application/json','buffer':contents})
        source.locator('#handoff-inspect').click()
    inspect(batch)
    expect(source.locator('#handoff-status')).to_have_text('6 sources checked: 3 training and 3 evaluation examples. Nothing added yet.')
    source.locator('#handoff-add').click()
    expect(source.locator('#handoff-status')).to_contain_text('Confirm permission first')
    expect(source.locator('#counts')).to_have_text('2 training · 2 evaluation')
    source.locator('#handoff-rights').check()
    source.locator('#handoff-add').click()
    expect(source.locator('#counts')).to_have_text('5 training · 5 evaluation')
    out=json.loads(download(source,'#bundle'))
    assert len(out['sources'])==8
    assert {x['group'] for x in data['sources']}<= {x['group'] for x in out['sources']}
    assert all(x['permission_declared'] is True for x in out['sources'])
    inspect(batch)
    source.locator('#handoff-rights').check()
    source.locator('#handoff-add').click()
    expect(source.locator('#handoff-status')).to_contain_text('already has a group')
    expect(source.locator('#counts')).to_have_text('5 training · 5 evaluation')
    data['sources'][1]['purpose']='eval';data['sources'][1]['group']=data['sources'][0]['group']
    inspect(json.dumps(data).encode())
    expect(source.locator('#handoff-status')).to_contain_text('appears in both sets')
    expect(source.locator('#counts')).to_have_text('5 training · 5 evaluation')
    assert source.evaluate('document.documentElement.scrollWidth <= innerWidth')


with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox'])
    mobile=dict(pw.devices['iPhone 13']);mobile.pop('default_browser_type',None)
    scenario(browser,'First-time mobile visitor',412,'/crear/',beginner,mobile)
    scenario(browser,'Researcher checking held-out separation',1440,'/crear/',researcher)
    scenario(browser,'Mobile user resuming a partial draft',412,'/crear/',resume,mobile)
    scenario(browser,'Researcher trying the fictional data project',1440,'/tools/sources/',source_tour)
    scenario(browser,'Company assembling separate source batches',1440,'/tools/sources/',source_collisions)
    scenario(browser,'Mobile researcher locating split overlaps',412,'/tools/sources/',source_collisions,mobile)
    scenario(browser,'First-time mobile visitor importing a CSV',412,'/crear/',raw_import,mobile)
    scenario(browser,'Company checkpointing a partial review',412,'/tools/prepare/',review_checkpoint,mobile)
    scenario(browser,'Researcher importing a mixed text and tool-call dataset',1440,'/tools/sources/',source_structured_guard)
    scenario(browser,'Mobile source import preserving accents',412,'/tools/sources/',source_encoding_guard,mobile)
    scenario(browser,'Mobile user resuming a partial source draft',412,'/tools/sources/',sources_draft,mobile)
    scenario(browser,'Mobile review protecting an unfinished edit',412,'/tools/prepare/',protect_review_edit,mobile)
    scenario(browser,'Mobile novice reviewing an answer against its source',412,'/tools/prepare/',compare_source_excerpt,mobile)
    scenario(browser,'Company protecting contact details',1440,'/tools/prepare/',company)
    scenario(browser,"Researcher recovering from non-UTF-8 JSONL in Dataset Prep",1440,"/tools/prepare/",prep_jsonl_encoding)
    scenario(browser,"Mobile novice recovering from non-UTF-8 JSONL",412,"/crear/",guided_jsonl_encoding,mobile)
    scenario(browser,"Company checking corrupted EML and MBOX transfer bodies",1440,"/tools/prepare/",email_transfer_encoding)
    scenario(browser,"Mobile novice preparing one grounded fictional example",412,"/tools/prepare/",fictional_faq_first_visit,mobile)
    scenario(browser,"Researcher moving two reviewed batches from Prep to Sources",1440,"/tools/prepare/",dataset_prep_to_sources)
    scenario(browser,"Company checking license conditions in both audit exports",1440,"/tools/prepare/",license_text_in_audit)
    scenario(browser,"Mobile researcher correcting an entire source split",412,"/tools/sources/",move_source_group,mobile)
    scenario(browser,"Researcher spotting conflicting codes and spacing",1440,"/tools/sources/",distinct_answers)
    scenario(browser,"Mobile novice finding a sample and checking its provenance",412,"/crear/",verified_sid,mobile)
    scenario(browser,"Mobile researcher identifying untested evaluation categories",412,"/crear/",per_category_evaluation,mobile)
    scenario(browser,"First-time mobile pilot completing the practice batch",412,"/guides/",first_time_practice,mobile)
    scenario(browser,"Researcher handing off exported chat examples",1440,"/tools/prepare/#example",training_handoff)
    scenario(browser,"Researcher freezing reproducible datasets offline",1440,"/tools/sources/",frozen_snapshot)
    scenario(browser,"Mobile researcher filtering errors and reviewing reference labels",412,"/crear/",inspect_disagreement,mobile)
    dataset_discovery(browser,mobile)
    starter_needs_verified_files(browser,mobile)
    scenario(browser,"Mobile user combines reviewed new examples with an existing dataset",412,"/tools/create-data/",add_reviewed_batch,mobile)
