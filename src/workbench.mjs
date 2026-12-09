const number='609.711.206';
const choices={
  mask:{label:'Mask',note:'Replace the reference with [REF_1].',value:'[REF_1]'},
  remove:{label:'Remove',note:'Omit the reference from the example.',value:''},
  keep:{label:'Keep',note:'Preserve the reference as provided.',value:number}
};
const pick=(key)=>Object.hasOwn(choices,key)?choices[key]:null;
const escape=(s)=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
export function demoOutput(decision){
 const choice=pick(decision);if(!choice)return null;
 const tail=choice.value?' Referencia: '+choice.value+'.':'';
 return {messages:[{role:'user',content:'Can I change my shipping address?'+tail},{role:'assistant',content:'Contact us before the order ships.'}]};
}
export function workbench(decision){
 const chosen=pick(decision),out=demoOutput(decision);
 return `<figure class="rx-workbench" id="record">
 <figcaption class="rx-top"><span><i></i> RECORDLINE / LIVE SPECIMEN</span><span>DEMO · 018</span></figcaption>
 <div class="rx-map" aria-hidden="true">
   <svg viewBox="0 0 640 112" fill="none" preserveAspectRatio="xMidYMid slice">
    <g stroke="currentColor"><path d="M75 26H184L298 40H444L506 22H604M32 52H193L298 52H444L506 46H604M105 74H183L298 64H444L506 70H604M57 100H188L298 76H444L506 94H604"/><circle cx="298" cy="40" r="3"/><circle cx="298" cy="52" r="3"/><circle cx="298" cy="64" r="3"/><circle cx="298" cy="76" r="3"/></g>
    <g fill="currentColor"><rect x="34" y="21" width="31" height="9"/><rect x="14" y="48" width="11" height="9"/><rect x="53" y="70" width="40" height="7"/><rect x="22" y="96" width="27" height="7"/><rect x="603" y="18" width="12" height="8"/><rect x="603" y="42" width="12" height="8"/><rect x="603" y="66" width="12" height="8"/><rect x="603" y="90" width="12" height="8"/></g>
   </svg>
   <div><span>01 / SOURCE</span><span>02 / DECISION</span><span>03 / OUTPUT</span></div>
 </div>
 <div class="rx-columns">
  <article class="rx-source">
   <p class="rx-label">INPUT / SUPPORT.CSV</p>
   <h2>One messy ticket.</h2>
   <p class="rx-message" lang="en">Can I change my shipping address?</p>
   <div class="rx-question"><code>${number}?</code><small>Phone or reference?</small></div>
   <div class="rx-decisions" aria-label="Decide what to do with the reference">${Object.entries(choices).map(([k,v])=>`<a href="/?decision=${k}#record" data-decision="${k}" ${k===decision?'aria-current="true"':''}>${v.label}</a>`).join('')}</div>
  </article>
  <article class="rx-result" data-stage="${chosen?'resolved':'pending'}">
   <p class="rx-label">OUTPUT / TRAIN.JSONL</p>
   <h2>${chosen?chosen.label+' applied':'Waiting for review.'}</h2>
   ${chosen?`<pre><code>${escape(JSON.stringify(out,null,2))}</code></pre><p class="rx-audit"><b>AUDIT</b> ${chosen.note}</p><a class="rx-export" href="/demo/train.jsonl?decision=${decision}" data-export="${decision}" download="recordline-example.jsonl">Download JSONL ↘</a>`:
    '<p class="rx-hint">Make a choice on the left. The training example and audit note will change together.</p><div class="rx-placeholder" aria-hidden="true"><i></i><i></i><i></i></div><p class="rx-audit"><b>EXPORT</b> Blocked until you decide.</p>'}
  </article>
 </div>
 <div class="rx-foot"><span>Fictional data · no model is trained here</span>${chosen?'<a href="/#record" data-decision="">Reset ↺</a>':'<span>01 / 01</span>'}</div>
 </figure>`;
}
