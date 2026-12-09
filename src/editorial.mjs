import {workbench} from './workbench.mjs';
const stages=[
 {key:'source',name:'Original record',title:'One line from a support export.',text:'Start with the record you actually have, not the format your model expects.',body:'<span class="ed-key">source</span>  support_export.csv\n<span class="ed-key">user</span>    Can I change my shipping address?\n<span class="ed-key">reply</span>   Contact us before the order ships.\n<span class="ed-key">ref</span>     <mark>609.711.206?</mark>'},
 {key:'review',name:'Human review',title:'You decide what the number means.',text:'Recordline can flag something that looks like a phone number or reference. It doesn’t quietly guess or export it while it’s pending.',body:'<span class="ed-key">flag</span>   <mark>Phone or ID?</mark>\n<span class="ed-key">input</span>  609.711.206\n<span class="ed-key">action</span> Leave out the reference\n<span class="ed-key">note</span>   Reference not needed to answer.'},
 {key:'output',name:'Export',title:'The example, without the noise.',text:'Export a chat pair for fine-tuning. The decision goes into a separate log, not into the training record.',body:'{ <span class="ed-key">"messages"</span>: [\n  { "role": "user",\n    "content": "Can I change my shipping address?" },\n  { "role": "assistant",\n    "content": "Contact us before the order ships." }\n] }'}
];
const arrow='<span aria-hidden="true">→</span>';
const cta=(href,label)=>'<a class="r-button" href="'+href+'">'+label+' '+arrow+'</a>';
const p=(n,label)=>'<p class="r-m co-label">'+n+' / '+label+'</p>';

export function examplePage(selection){
 const current=stages.find(s=>s.key===selection)||stages[0];
 return '<section class="co-intro ed-example-head"><div class="r-wrap">'+p('01','Worked example')+'<h1>Follow one record.</h1><p class="co-deck">See what changes between a row in a support export and an example a model can learn from. This record is fictional.</p></div></section><section class="r-section ed-example-stage"><div class="r-wrap"><nav class="ed-stages" aria-label="Example stage">'+stages.map((s,i)=>'<a href="/example/?view='+s.key+'"'+(s===current?' aria-current="step"':'')+'><span class="r-m">0'+(i+1)+'</span>'+s.name+'</a>').join('')+'</nav><div class="ed-example-grid"><div><h2>'+current.title+'</h2><p>'+current.text+'</p></div><pre class="ed-terminal"><code>'+current.body+'</code></pre></div><p class="ed-example-next">'+cta('/tools/prepare/#example','Try the interactive demo')+'</p></div></section>';
}

const intake=[
 ['01','I have files','Import files or paste rough notes.','/tools/prepare/#guided-files'],
 ['02','I need data','Find datasets and inspect their sources.','/tools/find-data/'],
 ['03','I need examples','Create and review fictional text examples.','/tools/create-data/']
];
export function editorialHome(selection){
 return `<div class="home-line">
 <section class="hl-first" aria-labelledby="hl-title">
  <div class="r-wrap hl-first-grid">
   <div class="hl-intro">
    <p class="hl-index"><span aria-hidden="true"></span> A WORKSPACE FOR TRAINING DATA</p>
    <h1 id="hl-title">Real records.<br><em>Ready to train.</em></h1>
    <p class="hl-description">Find examples, clean the ones you have, and test a small model. Your files stay on your device while you prepare them.</p>
    <div class="hl-actions"><a class="hl-button" href="/tools/prepare/#guided">Prepare a dataset ${arrow}</a><a href="#record" class="hl-link">Try the demo <span aria-hidden="true">↓</span></a></div>
    <p class="hl-local"><span aria-hidden="true"></span> No account · No file uploads during preparation</p>
   </div>
   ${workbench(selection)}
  </div>
 </section>
 <nav class="hl-entry" aria-label="Ways to get started"><div class="r-wrap hl-entryrow">
  <p class="hl-entrylabel">Start here <span aria-hidden="true">↘</span></p>
  ${intake.map(([n,title,copy,href])=>`<a href="${href}" class="hl-door"><span class="hl-doorno">${n}</span><span><strong>${title}</strong><small>${copy}</small></span><i aria-hidden="true">→</i></a>`).join('')}
 </div></nav>
 <section class="hl-team" aria-labelledby="hl-team-title"><div class="r-wrap hl-teamrow">
  <div><p class="hl-index">02 / Free team pilot</p><h2 id="hl-team-title">One batch. Your usual process, side by side.</h2><p>For the people preparing data and the team leads deciding how to spend less time on cleanup.</p></div>
  <div><p class="hl-teamprice"><strong>€0</strong><span>NO ACCOUNT · NO CARD</span></p><a class="hl-button" href="/pilot/">See the free pilot ${arrow}</a></div>
 </div></section>
 <section class="hl-exit"><div class="r-wrap hl-exitrow">
  <div><p class="hl-index">03 / Local by design</p><h2>Files stay with you.</h2><p>Dataset Prep processes files in your browser. Training is a separate step, run in a notebook you choose.</p></div><nav aria-label="Explore Recordline"><a href="/tools/">See all tools ${arrow}</a><a href="/privacy/">How privacy works ${arrow}</a><a href="/example/">Read the worked example ${arrow}</a></nav>
 </div></section>
 </div>`;
}


export function directoryEditorial(toolCard){
 return '<div class="co-shelf ed-shelf">'+toolCard+'<aside class="ed-shelf-guide">'+p('02','Not sure where to start?')+'<h2>Follow one record.</h2><p>See a sample move from its original file to a reviewed training example.</p><a class="ed-text-link" href="/example/">See how it works '+arrow+'</a></aside></div>';
}
