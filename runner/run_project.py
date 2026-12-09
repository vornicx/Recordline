"""Consume a project downloaded by Recordline. Nothing is sent to any service."""
import argparse, io, json, os, re, subprocess, sys, unicodedata, zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from train import prepare, sha
KEYS={'schema','task','evaluationKind','training','evaluation'}
LETTERS=dict(zip(('billing','shipping','returns','technical','account','unknown'),'ABCDEF'))
BRIEF=('Clasifica un ticket de soporte. Responde solo con una letra. '
       'A = cobro y reembolso; B = envío y seguimiento; C = devolución; '
       'D = problema técnico; E = seguridad de cuenta; F = otro o insuficiente.')
CONTACT=re.compile(r'@|(?:\d[ .()+\s-]*){8}')
SYNTHETIC_ORIGINS={'Prueba ficticia reservada','Fictional held-out evaluation'}
SYNTHETIC_SOURCE_TAGS={'Ficticio','Fictional'}
ZERO_WIDTH=dict.fromkeys(map(ord,'\u200b\u200c\u200d\u2060\ufeff'))
def contact_shaped(s):
    folded=unicodedata.normalize('NFKC',s).translate(ZERO_WIDTH)
    return CONTACT.search(folded) is not None

def validate(obj):
    if (not isinstance(obj,dict) or set(obj)!=KEYS or obj['schema']!='recordline.training-job.v2'
            or obj['task']!='support-routing-es' or obj['evaluationKind'] not in ('synthetic-smoke-only','user-held-out','held-out-includes-synthetic')):
        raise ValueError('Proyecto de entrenamiento no compatible.')
    train,held=obj['training'],obj['evaluation']
    if not isinstance(train,list) or not 2<=len(train)<=48 or not isinstance(held,list) or not 2<=len(held)<=24:
        raise ValueError('Número de ejemplos fuera de los límites de esta prueba.')
    for split,rows in [('entrenamiento',train),('evaluación',held)]:
        for i,r in enumerate(rows,1):
            if (not isinstance(r,dict) or set(r)!={'q','l','origin'} or not all(isinstance(v,str) and v.strip() for v in r.values())
                or len(r['q'])>360 or len(r['origin'])>240 or r['l'] not in LETTERS or '<|' in r['q'] or contact_shaped(r['q']) or contact_shaped(r['origin'])):
                raise ValueError(f'Fila {i} de {split}: falta un dato, incluye contacto o no cumple el formato.')
    if len({r['l'] for r in train})<2:
        raise ValueError('Faltan categorías de entrenamiento.')
    if obj['evaluationKind']=='synthetic-smoke-only':
        if len(held)!=6 or {r['l'] for r in held}!=set(LETTERS) or not any(all(r['origin']==origin for r in held) for origin in SYNTHETIC_ORIGINS):
            raise ValueError('El proyecto no distingue la prueba ficticia.')
    else:
        def normalized(s): return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
        origins={normalized(r['origin']) for r in train}
        reserved={normalized(r['origin']) for r in held}
        if not all(origins|reserved) or origins & reserved or reserved.intersection(map(normalized,SYNTHETIC_ORIGINS)):
            raise ValueError('Usa un origen de evaluación distinto de los usados en entrenamiento.')
    return train,held
def convert(rows,file):
    with file.open('x',encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps({'messages':[dict(role='system',content=BRIEF),dict(role='user',content=r['q']),
                                            dict(role='assistant',content=LETTERS[r['l']])]},ensure_ascii=False)+'\n')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('--base',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--epochs',type=int,choices=range(1,21),default=2)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--preflight',action='store_true',help="Validate project without starting training")
    modes.add_argument('--export-dataset',type=Path,metavar='FILE.zip',help="Validate and save separate JSONL files without training")
    p.add_argument('--summary-json',action='store_true',help='Print a text-free JSON report in preflight mode')
    a=p.parse_args()
    if a.summary_json and not a.preflight:
        p.error('--summary-json requires --preflight.')
    if a.export_dataset is not None and (a.base is not None or a.output is not None):
        p.error('--export-dataset does not accept a model or training output.')
    if a.export_dataset is not None and a.export_dataset.suffix.lower()!='.zip':
        p.error('--export-dataset requires a .zip filename.')
    if not a.preflight and a.export_dataset is None and (a.base is None or a.output is None):
        p.error('--base and --output are required to train.')
    if not a.project.is_file() or a.project.stat().st_size>150_000:
        p.error('Choose an existing project file of at most 150 KB.')
    try:
        obj=json.loads(a.project.read_text(encoding='utf-8'))
        train,held=validate(obj)
        with TemporaryDirectory(prefix='recordline-job-') as d:
            train_file,held_file=Path(d)/'train.jsonl',Path(d)/'evaluation.jsonl'
            convert(train,train_file);convert(held,held_file)
            prepare(train_file,held_file)
            kind=obj['evaluationKind']
            tag={'synthetic-smoke-only':'ficticios', 'user-held-out':'reservados por el usuario', 'held-out-includes-synthetic':'reservados, incluyen casos ficticios'}[kind]
            if a.preflight or a.export_dataset is not None:
                summary={'status':'ready_for_local_trial','evaluation_kind':kind,'training_examples':len(train),
                         'evaluation_examples':len(held),'training_sha256':sha(train_file),
                         'evaluation_sha256':sha(held_file),'training_started':False,'ready_for_clients':False}
                if a.export_dataset is not None:
                    bundle=io.BytesIO()
                    with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED) as z:
                        z.writestr('train.jsonl',train_file.read_bytes())
                        z.writestr('evaluation.jsonl',held_file.read_bytes())
                        z.writestr('manifest.json',json.dumps({'task':obj['task'],**summary},indent=2)+'\n')
                    try:
                        with a.export_dataset.open('xb') as f:
                            f.write(bundle.getbuffer())
                    except FileExistsError:
                        p.error('Choose a new ZIP filename; the existing file was not changed.')
                    except OSError as e:
                        p.error(f'Could not write the ZIP: {e.strerror or "file error"}')
                    print(f'Dataset exported: {len(train)} training and {len(held)} evaluation examples. No model was loaded or trained.',flush=True)
                elif a.summary_json:
                    print(json.dumps(summary,indent=2))
                else:
                    print(f'{len(train)} training and {len(held)} evaluation examples validated. No model was loaded or trained.',flush=True)
                return
            print(f'{len(train)} ejemplos de entrenamiento; {len(held)} casos {tag}. Sin envíos de datos.',flush=True)
            subprocess.run([sys.executable,str(Path(__file__).with_name('train.py')),'--base',str(a.base),
                            '--train',str(train_file),'--test',str(held_file),'--output',str(a.output),
                            '--epochs',str(a.epochs),'--new-tokens','2'],
                           env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'},check=True)
            metadata={'evaluation_kind':kind,'ready_for_clients':False,
                      'training_source_counts':{}}
            for r in train:
                # A local project file retains names; the model folder need not include them.
                k='fictitious' if r['origin'] in SYNTHETIC_SOURCE_TAGS else 'user_declared'
                metadata['training_source_counts'][k]=metadata['training_source_counts'].get(k,0)+1
            (a.output/'recordline-project.json').write_text(json.dumps(metadata,indent=2)+'\n')
    except ValueError as e:
        p.error(str(e))
if __name__=='__main__': main()
