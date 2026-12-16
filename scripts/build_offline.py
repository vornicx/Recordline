"""Generate private offline browser files; no dependencies beyond Python."""
from pathlib import Path
import re, sys, zipfile
from build_theme import theme

ROOT=Path(__file__).resolve().parents[1]
PAGES={
 '/tools/images/':('tools/images/index.html','images.html'),
 '/tools/create-data/':('tools/create-data/index.html','create-data.html'),
 '/crear/':('crear/index.html','guided.html'),
 '/tools/sources/':('tools/sources/index.html','sources.html'),
 '/tools/prepare/':('tools/prepare/index.html','prepare.html'),
 '/tools/model-lab/':('tools/model-lab/index.html','lab.html'),
 '/tools/model-planner/':('tools/model-planner/index.html','planner.html')
}
paths={route:name for route,(_,name) in PAGES.items()}|{'/tools/':'START.html','/':'START.html'}
START='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recordline · Offline edition</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#101d35;background:#edf2f9;font:1rem/1.5 system-ui,sans-serif}
main{width:min(54rem,100%);margin:auto;padding:clamp(1.25rem,6vw,4rem)}h1{font-size:clamp(2.4rem,8vw,5rem);line-height:1;margin:.3rem 0 1rem;letter-spacing:-.06em}kbd,small{font-family:monospace}
.kicker{color:#0B3FA8;letter-spacing:.13em;text-transform:uppercase}ul{list-style:none;padding:0;border-top:1px solid #9faec7}li{border-bottom:1px solid #9faec7;padding:.75rem 0}li p{margin:0}a{color:#0B3FA8;text-underline-offset:.18em}a:focus-visible{outline:2px solid #0B3FA8;outline-offset:3px}
/* RL_TOOL_THEME */</style><body class="rl-studio page-start"><main><div class="studio-hero"><small class="studio-label">Recordline / Offline edition</small><h1>Prepare data <em>for training.</em></h1></div>
<p>Start with your own files or try a fictional example. Your browser processes the data on this device.</p>
<p><a href="prepare.html#app" style="display:inline-block;background:#0B3FA8;color:white;padding:.8rem 1.3rem;border-radius:8px;text-decoration:none">Prepare a dataset →</a></p>
<p>Import files, review question and answer pairs, then download JSONL or a training kit.</p>
<details><summary style="cursor:pointer">Other tools and examples</summary><ul>
<li><a href="sources.html">Combine multiple JSONL datasets</a><p>Assign entire sources to training or evaluation.</p></li>
<li><a href="images.html">Prepare an image dataset</a><p>Label fictional images and export separate class folders.</p></li>
<li><a href="create-data.html">Create a text dataset</a><p>Write examples or start with six editable fictional routing cases.</p></li>
<li><a href="guided.html">Try the ticket classification example</a><p>Practice assigning categories to fictional Spanish support tickets.</p></li>
<li><a href="lab.html">Open the Local Lab</a><p>Test or reload the classifier from the ticket example.</p></li>
<li><a href="planner.html">Check device requirements</a><p>Explore what your target device might run; no training jobs are started.</p></li>
</ul></details><p>Reference links may need internet. The tools do not send your data. Save a draft before closing the original tab.</p></main></html>'''

def build(target):
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        css=theme()
        prepare=(ROOT/'public/tools/prepare/index.html').read_text(encoding='utf-8')
        notebook=prepare.split('id="rl-notebook">',1)[1].split('</script>',1)[0]
        z.write(ROOT/'public/tools/sources/training-options.html','training-options.html')
        kit=(ROOT/'public/tools/sources/training-kit.js').read_text(encoding='utf-8')
        z.writestr('START.html',START.replace('/* RL_TOOL_THEME */',css))
        for src,filename in PAGES.values():
            html=(ROOT/'public'/src).read_text(encoding='utf-8')
            if filename in {'sources.html','prepare.html'}:
                html=html.replace('id="kit-notebook">null','id="kit-notebook">'+notebook).replace('/* RL_TRAINING_KIT */',kit)
            def replace(match):
                route=match[2]
                if route=='/tools/find-data/':
                    return match[1]+'https://recordline-preview.enthusiastic-mass.workers.dev'+route+(match[3] or '')+'"'
                # The guided web route and training links do not render on file://.
                if route in {'/training/','/training/resume/'} or route.startswith('/training/recordline-first-training.ipynb'):
                    return match[0]
                if route not in paths:
                    raise ValueError(f'Offline route missing: {route}')
                return match[1]+paths[route]+(match[3] or '')+'"'
            html=re.sub(r'((?:href|src)=")(/[^"#]*)(#[^"]*)?"',replace,html)
            z.writestr(filename,html.replace('/* RL_TOOL_THEME */',css))
        z.writestr('OPEN-ME.txt','Extract all the files together. Open START.html in a desktop browser. Use fictional data only. No account or internet required for the tools.\n')

if __name__=='__main__':
    build(Path(sys.argv[1]))
