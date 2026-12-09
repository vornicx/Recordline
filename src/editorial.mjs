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
 ['01','I have files','Clean and review your records.','/tools/prepare/#app'],
 ['02','I need data','Find datasets and inspect their sources.','/tools/find-data/'],
 ['03','I need examples','Create and review fictional text examples.','/tools/create-data/']
];
const platen=()=>{ 
 const routes=Array.from({length:15},(_,i)=>{
 const y=95+i*15, out=173+i*4.5;
 const pulse=i%4===0;
 const start=i%3===0?36:i%3===1?52:65;
 return '<path d="M'+start+' '+y+'H'+(115+i*2)+'C'+(159+i*2)+' '+y+' '+(161-i)+' '+out+' '+(221+i*1.65)+' '+out+'H520" stroke="'+(pulse?'#a1cbff':'#8eb6ff')+'" stroke-opacity="'+(pulse?'.83':'.38')+'" stroke-width="'+(pulse?'1.45':'.8')+'"/>';
 }).join('');
 const scales=Array.from({length:45},(_,i)=>'<path d="M'+(29+i*12)+' 32v'+(i%5===0?8:4)+'m0 323v'+(i%5===0?-8:-4)+'" />').join('');
 const slots=[['row 017',79,81,-9],['name@sample.test',18,143,-12],['shipment_id',79,213,5],['609.711.206?',41,282,-7]].map(([v,x,y,ang],i)=>'<g transform="translate('+x+' '+y+') rotate('+ang+')"><rect x="0" y="0" width="'+(v.length*6+19)+'" height="24" fill="'+(i===3?'#FFE9AA':'#D8E9FF')+'"/><text x="9" y="15.7" fill="#162844" font-size="9">'+v+'</text></g>').join('');
 return `<figure class="hl-print" aria-label="Illustration of raw records being checked and organized into one training pair">
  <div class="hl-plateframe"><svg aria-hidden="true" viewBox="0 0 584 388" xmlns="http://www.w3.org/2000/svg">
  <defs><pattern id="hl-grid" width="13" height="13" patternUnits="userSpaceOnUse"><path d="M0 13V0h13" stroke="#96b9f4" stroke-opacity=".16" fill="none"/></pattern>
  <pattern id="hl-hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0v4" stroke="#e4f0ff" stroke-opacity=".2"/></pattern>
  <linearGradient id="hl-back" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#133991"/><stop offset="1" stop-color="#072055"/></linearGradient>
  </defs>
  <rect x="0" y="0" width="584" height="388" fill="url(#hl-back)"/>
  <rect x="18" y="20" width="548" height="347" fill="url(#hl-grid)" stroke="#5181dd" stroke-width=".6"/>
  <g stroke="#86abef" stroke-opacity=".74" stroke-width=".8">${scales}</g>
  <g stroke="#bcd4ff" stroke-width=".9" fill="none"><path d="M8 20h20m-10-10v20m538-10h20m-10-10v20M8 366h20m-10-10v20m538-10h20m-10-10v20"/></g>
  <g fill="none">${routes}<path d="M120 293C170 286 164 218 251 212S318 198 515 197" stroke="#FFD26E" stroke-width="1.25" stroke-dasharray="4 5"/></g>
  <g opacity=".95"><path d="M286 85Q354 114 354 192Q354 267 286 298Q219 267 219 192Q219 114 286 85Z" fill="#15377c" stroke="#9ebdf3" stroke-width=".9"/>
  <path d="M286 96Q342 123 342 192Q342 260 286 286Q230 260 230 192Q230 123 286 96Z" fill="url(#hl-hatch)" stroke="#87adfb" stroke-width=".8"/>
  <path d="M286 108Q331 133 331 192Q331 250 286 275Q241 250 241 192Q241 133 286 108Z" fill="#15387e" stroke="#a2c2ff" stroke-width="1"/>
  <path d="M286 121Q322 143 322 192Q322 241 286 262Q250 241 250 192Q250 143 286 121Z M286 134Q312 152 312 192Q312 230 286 249Q260 230 260 192Q260 152 286 134Z M286 148Q303 162 303 192Q303 222 286 235Q269 222 269 192Q269 162 286 148Z" fill="none" stroke="#96bafa" stroke-width=".85"/>
  <path d="M286 62V320M200 192H372" stroke="#c4dcff" stroke-opacity=".4" stroke-width=".8" stroke-dasharray="3 5"/>
  <path d="M286 180l12 12-12 12-12-12z" fill="#b3d0ff"/><circle cx="286" cy="192" r="2" fill="#123d92"/>
  </g>
  ${slots}
  <g transform="translate(396 133)">
    <path d="M-8 9V-8H10M144-8h14V9M-8 112v17h18m134 0h14v-17" stroke="#D8EAFF" fill="none"/>
    <rect width="150" height="121" fill="#D9E7FF"/>
    <path d="M0 31h150M0 72h150" stroke="#8baee3"/>
    <text x="12" y="19" font-size="10" font-weight="700" fill="#123E87">train.jsonl</text>
    <text x="12" y="55" font-size="9.5" font-weight="700" fill="#162844">01  USER</text>
    <text x="12" y="94" font-size="9.5" font-weight="700" fill="#162844">02  ASSISTANT</text>
    <path d="M85 50h53m-37 12h37m-30 28h30m-21 12h21" stroke="#608aca" stroke-width="2"/>
  </g>
  <g fill="#AFCBFF" font-size="8"><text x="30" y="54">SOURCE / 01</text><text x="263" y="54">REVIEW</text><text x="474" y="54">OUTPUT / 02</text><text x="30" y="346">RECORDLINE</text><text x="508" y="346">PLATE 01</text></g>
  </svg></div>
  <figcaption class="hl-caption"><span><b>Fig. 01</b> Review pass</span><span>Fictional data</span></figcaption>
 </figure>`;
};
export function editorialHome(selection){
 return `<div class="home-line">
 <section class="press-cover hl-cover" aria-labelledby="hl-title">
  <div class="r-wrap hl-covergrid">
   <div class="hl-copy">
    <p class="hl-index"><span aria-hidden="true"></span> DATASET PREP FOR APPLIED AI TEAMS</p>
    <h1 id="hl-title">Make training<br> <em>data yours.</em></h1>
    <p class="hl-description">Turn messy Q&A files into reviewed training data, without uploading them.</p>
    <div class="hl-actions"><a class="hl-button" href="/tools/prepare/#guided">Prepare a dataset ${arrow}</a><a href="#record" class="hl-link">Try the demo <span aria-hidden="true">↓</span></a></div>
   </div>
   ${platen()}
  </div>
 </section>
 <nav class="hl-entry" aria-label="Ways to get started"><div class="r-wrap hl-entryrow">
  <p class="hl-entrylabel">Start here <span aria-hidden="true">↘</span></p>
  ${intake.map(([n,title,copy,href])=>`<a href="${href}" class="hl-door"><span class="hl-doorno">${n}</span><span><strong>${title}</strong><small>${copy}</small></span><i aria-hidden="true">→</i></a>`).join('')}
 </div></nav>
 <section class="hl-proof" aria-labelledby="hl-proof-title"><div class="r-wrap">
  <header class="hl-sectionhead"><div><p class="hl-index">01 / Try a record</p><h2 id="hl-proof-title">You make the call.</h2></div><p>Mask, remove or keep the reference. See what changes before you export.</p></header>
  ${workbench(selection)}
 </div></section>
 <section class="hl-team" aria-labelledby="hl-team-title"><div class="r-wrap hl-teamrow">
  <div><p class="hl-index">02 / Free team pilot</p><h2 id="hl-team-title">One batch. Your usual process, side by side.</h2><p>For the people preparing data and the team leads deciding how to spend less time on cleanup.</p></div>
  <div><p class="hl-teamprice"><strong>€0</strong><span>NO ACCOUNT · NO CARD</span></p><a class="hl-button" href="/pilot/">See the free pilot ${arrow}</a></div>
 </div></section>
 <section class="hl-exit"><div class="r-wrap hl-exitrow">
  <div><p class="hl-index">03 / Local by design</p><h2>Files stay with you.</h2><p>Dataset Prep processes files in your browser. The demo doesn’t train a model.</p></div><nav aria-label="Explore Recordline"><a href="/tools/">See all tools ${arrow}</a><a href="/privacy/">How privacy works ${arrow}</a><a href="/example/">Read the worked example ${arrow}</a></nav>
 </div></section>
 </div>`;
}


export function directoryEditorial(toolCard){
 return '<div class="co-shelf ed-shelf">'+toolCard+'<aside class="ed-shelf-guide">'+p('02','Not sure where to start?')+'<h2>Follow one record.</h2><p>See a sample move from its original file to a reviewed training example.</p><a class="ed-text-link" href="/example/">See how it works '+arrow+'</a></aside></div>';
}
