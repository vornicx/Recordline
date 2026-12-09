const number='609.711.206';
const email='alex@example.test';
const choices={
  mask:{label:'Mask',note:'Replace the reference with [REF_1].',value:'[REF_1]'},
  remove:{label:'Remove',note:'Omit the reference from the example.',value:''},
  keep:{label:'Keep',note:'Preserve the reference as provided.',value:number}
};
const pick=(key)=>Object.hasOwn(choices,key)?choices[key]:null;
const escape=(s)=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
export function demoOutput(decision){
 const choice=pick(decision);if(!choice)return null;
 const tail=choice.value?' Reference: '+choice.value+'.':'';
 return {messages:[{role:'user',content:'Can I change my shipping address? Contact: [EMAIL_1].'+tail},{role:'assistant',content:'Contact us before the order ships.'}]};
}
export function workbench(decision){
 const chosen=pick(decision),out=demoOutput(decision);
 return `<figure class="rx-workbench rx-specimen" id="record">
 <figcaption class="rx-top"><span><i></i> SAMPLE / SUPPORT TICKET</span><span>RECORD 01</span></figcaption>
 <div class="rx-flow" aria-hidden="true"><span>01 / IN</span><svg viewBox="0 0 200 30" preserveAspectRatio="none" fill="none"><path d="M1 4h35l37 11h68l29-11h29M1 15h198M1 26h35l37-11h68l29 11h29" stroke="currentColor"/><circle cx="100" cy="15" r="4" fill="currentColor"/></svg><span>02 / OUT</span></div>
 <div class="rx-columns">
  <article class="rx-source">
   <p class="rx-label">BEFORE / SUPPORT.CSV</p>
   <h2>Original ticket</h2>
   <p class="rx-message" lang="en">Can I change my shipping address?</p>
   <div class="rx-contact"><span>Email</span> <code>${email}</code></div>
   <div class="rx-question"><code>${number}?</code><small>Phone or reference?</small></div>
   <div class="rx-decisions" aria-label="Decide what to do with the reference">${Object.entries(choices).map(([k,v])=>`<a href="/?decision=${k}#record" data-decision="${k}" ${k===decision?'aria-current="true"':''}>${v.label}</a>`).join('')}</div>
  </article>
  <article class="rx-result" data-stage="${chosen?'resolved':'pending'}">
   <p class="rx-label">AFTER / TRAIN.JSONL</p>
   <h2>${chosen?'Ready to export':'Waiting for review'}</h2>
   <div class="rx-contact rx-masked"><span>Masked</span> <code>[EMAIL_1]</code></div>
   ${chosen?`<details class="rx-json"><summary>See the training example</summary><pre><code>${escape(JSON.stringify(out,null,2))}</code></pre></details><p class="rx-audit"><b>AUDIT</b> ${chosen.note}</p><a class="rx-export" href="/demo/train.jsonl?decision=${decision}" data-export="${decision}" download="recordline-example.jsonl">Download JSONL ↘</a>`:
    '<p class="rx-hint">The email is masked. Decide what to do with the flagged number to unlock the export.</p><p class="rx-audit"><b>EXPORT</b> Blocked</p>'}
  </article>
 </div>
 <div class="rx-foot"><span>Fictional data · sample only</span><a href="/tools/prepare/#guided-example">Try the guided sample →</a>${chosen?'<a href="/#record" data-decision="">Reset ↺</a>':''}</div>
 </figure>`;
}
