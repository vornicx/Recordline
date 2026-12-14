import {heroPlate,toolPlate} from './plates.mjs';
import {workbench} from './workbench.mjs';
const a='<span aria-hidden="true">→</span>';
const steps=[
 ['Import','Bring a file or find a dataset.','CSV · EMAIL · TEXT'],
 ['Review','Check answers and resolve flags.','HUMAN REVIEW'],
 ['Export','Download chat JSONL.','TRAINING DATA'],
];
const shelf=[
 ['01','Dataset Prep','Clean and review raw records. Export chat JSONL and a separate audit log.','/tools/prepare/','PREPARE'],
 ['02','Source Project','Keep permissions and provenance with the data. Separate training from evaluation.','/tools/sources/','ORGANIZE'],
 ['03','Model Planner','Check whether your target device is a reasonable place to run or train a model.','/tools/model-planner/','PLAN'],
];
const label=(n,t)=>`<p class="press-label"><b>${n}</b> ${t}</p>`;
const cta=(dst,label)=>`<a class="press-button" href="${dst}">${label} ${a}</a>`;
const securityArt=`<svg viewBox="0 0 310 235" role="img" aria-labelledby="press-boundary-title">
<title id="press-boundary-title">An outlined local boundary encloses the input record, the proof and the result.</title>
<defs><pattern id="bound-grid" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#87a6ff"/></pattern></defs>
<path d="M37 18H273V213H37Z" fill="url(#bound-grid)" stroke="#98b3ff" stroke-dasharray="3 3"/>
<path d="M71 68H241V167H71Z" fill="#244ea9" stroke="#bfd3ff"/>
<path d="M87 80H224V133H87Z M120 154H191" fill="none" stroke="#d7e4ff"/>
<path d="M109 95h26v24h-26zM142 95h26v24h-26zM175 95h26v24h-26z" fill="#789dee" stroke="#d7e4ff"/>
<path d="m151 107 3 3 7-8" stroke="#172f6a" stroke-width="1.6" fill="none"/>
<g fill="#e1eaff" font-size="8" font-family="monospace"><text x="50" y="36">PROCESSING BOUNDARY</text><text x="50" y="204">01 / THIS DEVICE</text></g>
<path d="M25 18h24M37 7v24m225 182h23m-12-11v22" stroke="#dae6ff"/>
</svg>`;
export function printRoom(selection){
 return `<div class="press">
 <section class="press-cover">
  <div class="r-wrap">
   <div class="press-folio"><span>RECORDLINE / PRODUCT NOTES</span><span>VOL. 01 · LOCAL FIRST</span></div>
   <div class="press-cover-grid">
    <div class="press-lead">
     ${label('00','The training-data workshop')}
     <h1>Make AI<br><em>yours.</em></h1>
     <p>Prepare and review training data from raw records.</p>
     <div class="press-actions">${cta('/tools/prepare/#app','Prepare a dataset')}<a href="#record" class="press-link">Try the demo <span aria-hidden="true">↓</span></a></div>
    </div>
    ${heroPlate()}
   </div>
   <nav class="press-index" aria-label="On this page"><a href="#record"><b>01</b> Try it <span aria-hidden="true">↓</span></a><a href="#method"><b>02</b> Method <span aria-hidden="true">↓</span></a><a href="#tools"><b>03</b> Tools <span aria-hidden="true">↓</span></a></nav>
  </div>
 </section>
 <div class="press-formats"><div class="r-wrap"><span>FILE IN</span><p>CSV / TSV / JSON / JSONL / TXT / EML / MBOX</p><span>EXAMPLES OUT</span></div></div>
 <section class="press-proof"><div class="r-wrap">
  ${label('01','The proofing table')}
  <div class="press-proof-head"><h2>Before it learns,<br>you decide.</h2><p>Phone number or reference? Choose what to export.</p></div>
  ${workbench(selection)}
 </div></section>
 <section class="press-method" id="method"><div class="r-wrap">
  <div class="press-method-head">${label('02','The method')}<h2>From files<br>to examples.</h2></div>
  <ol class="press-contact">${steps.map(([name,copy,line],i)=>`<li><div class="press-tile"><span class="press-numeral">0${i+1}</span>${toolPlate(i)}<span class="press-crop" aria-hidden="true">+</span></div><div class="press-annotation"><h3>${name}.</h3><p>${copy}</p><small>${line}</small></div></li>`).join('')}</ol>
 </div></section>
 <section class="press-tools" id="tools"><div class="r-wrap press-tools-grid">
  <div>${label('03','The tools')}<h2>Use what<br>you need.</h2><a class="press-link" href="/tools/">Open the full index ${a}</a></div>
  <ol>${shelf.map(([n,d,copy,url,type])=>`<li><span class="press-tool-no">${n}</span><div><h3><a href="${url}">${d}</a></h3><p>${copy}</p></div><a class="press-tool-go" href="${url}" aria-label="Open ${d}">${type} ${a}</a></li>`).join('')}</ol>
 </div></section>
 <section class="press-boundary"><div class="r-wrap press-boundary-grid">
  ${securityArt}
  <div>${label('04','Privacy')}<h2>Your files<br>stay here.</h2><p>Dataset Prep runs in your browser. No uploads.</p><a href="/privacy/" class="press-link">Read how local processing works ${a}</a></div>
 </div></section>
 <section class="press-end"><div class="r-wrap">${label('05','Start a project')}<div><h2>Start with<br>one record.</h2>${cta('/tools/prepare/#app','Prepare a dataset')}</div></div></section>
 </div>`;
}
