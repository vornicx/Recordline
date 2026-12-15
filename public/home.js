(()=>{
'use strict';
const one=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const text=(id,value)=>{one('#'+id).textContent=value};
function select(buttons,chosen){buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===chosen)))}
function menu(open){
  one('header').classList.toggle('open',open);
  one('#toggle').setAttribute('aria-expanded',String(open));
}
document.addEventListener('click',e=>menu(!!e.target.closest('#toggle')&&!one('header').classList.contains('open')));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&one('header').classList.contains('open')){menu(false);one('#toggle').focus()}});
const stages=all('.steps article'),links=all('aside a');
function highlight(){
 const active=stages.filter(s=>s.getBoundingClientRect().top<=innerHeight*.38).pop()||stages[0];
 for(const a of links)if(a.hash==='#'+active.id)a.setAttribute('aria-current','step');else a.removeAttribute('aria-current');
}
window.addEventListener('scroll',highlight,{passive:true});highlight();

const question='Can I change my shipping address?',answer='Contact us before the order ships.';
const original=question+' Contact: alex@example.test. Reference: 609.711.206.';
const formatViews=[
 ['message,reply\n"'+original+'","'+answer+'"','message','reply'],
 [JSON.stringify({question:original,answer},null,2),'question','answer'],
 ['From: help@example.test\nSubject: Re: Shipping address\n\n'+answer+'\n\n> '+original,'Quoted text','Reply body']
];
const inputButtons=all('.source button');
inputButtons.forEach((b,i)=>b.onclick=()=>{
 select(inputButtons,b);text('filename','support.'+b.textContent.toLowerCase());
 ['raw','question','answer'].forEach((id,j)=>text(id,formatViews[i][j]));
});
inputButtons[0].click();
const choices={mask:[' Reference: [REF_1].','Replaced with [REF_1].'],remove:['','Number removed.'],keep:[' Reference: 609.711.206.','Original number kept.']};
const buttons=all('[data-decision]'),dl=one('#download');
function file(link,name,data,type='text/plain'){
 if(link.protocol==='blob:')URL.revokeObjectURL(link.href);
 link.href=URL.createObjectURL(new Blob([data+'\n'],{type:type+';charset=utf-8'}));link.download=name;
}
function decide(key){
 const choice=Object.hasOwn(choices,key)?choices[key]:null;
 select(buttons,buttons.find(b=>b.dataset.decision===key));
 one('#reset').disabled=!choice;
 one('#inspect').hidden=!choice;
 if(!choice){one('#inspect').open=false;one('#inspect pre').textContent=''}
 text('pending',choice?'Reviewed':'1 to review');
 one('#pending').classList.toggle('green',!!choice);
 text('decision',choice?choice[1]:'Choose a treatment for the number.');
 text('state',choice?'Ready to export':'Waiting for review');
 text('download',choice?'Download JSONL':'Review number');
 if(!choice){
  text('snippet','Resolve the flagged number to see the final example.');
  if(dl.protocol==='blob:')URL.revokeObjectURL(dl.href);
  dl.href='#review';dl.removeAttribute('download');return;
 }
 const content=question+' Contact: [EMAIL_1].'+choice[0];
 text('snippet',content+' — '+answer);
 const line=JSON.stringify({messages:[{role:'user',content},{role:'assistant',content:answer}]});
 one('#inspect pre').textContent=line;
 file(dl,'train.jsonl',line,'application/x-ndjson');
}
buttons.forEach(b=>b.onclick=()=>decide(b.dataset.decision));
one('#reset').onclick=()=>decide(null);
decide(new URLSearchParams(location.search).get('decision'));

const q='How do I renew a book?',a='Open your library account and choose Renew.';
const chat={messages:[{role:'user',content:q},{role:'assistant',content:a}]};
const mail='From: desk@example.test\nTo: reader@example.test\nSubject: Re: Renewal\nDate: Fri, 10 Apr 2026 10:00:00 +0000\n\n'+a+'\n\nOn Fri, 10 Apr 2026, reader@example.test wrote:\n> '+q;
const examples=[
 ['CSV','Spreadsheets','A row for each reply','Map the two columns to the user message and the assistant response.','question,answer\n"'+q+'","'+a+'"'],
 ['TSV','Tabular exports','Tab-separated records','Use tabs between fields when individual answers contain commas.','question\tanswer\n'+q+'\t'+a],
 ['JSON','Structured records','An array of examples','Keep each question together with its approved answer.',JSON.stringify([{question:q,answer:a}],null,2)],
 ['JSONL','Chat datasets','A conversation per line','Each line is a separate JSON object with a list of messages.',JSON.stringify(chat)],
 ['TXT','Plain text','Plain questions and answers','Keep the question and its response on separate labeled lines.','Q: '+q+'\nA: '+a],
 ['MD','Markdown notes','Start from documentation','Turn a short FAQ into a pair of labeled lines. Check the split before export.','Question: '+q+'\nAnswer: '+a],
 ['EML','Single emails','A reply with quoted text','Review the split between the latest reply and the original question.',mail],
 ['MBOX','Mail archives','A mailbox of conversations','Separate messages with a mailbox header. Check quoted history and signatures.','From desk@example.test Fri Apr 10 10:00:00 2026\n'+mail]
];
const grid=one('.formats');
examples.forEach(([ext,category,title,description,data],i)=>{
 const b=document.createElement('button');
 b.innerHTML='<svg aria-hidden="true"><use href="#'+['layers','layers','braces','braces','file','file','file','layers'][i]+'"/></svg><strong>'+ext+'</strong>'+category;
 grid.appendChild(b);
 b.onclick=(event)=>{
  
  select(all('.formats button'),b);
  const name='library.'+ext.toLowerCase();text('exampleFile',name);text('formatName',title);text('formatDesc',description);text('formatCode',data);
  file(one('#sample'),name,data);
  if(event?.isTrusted)one('.format-demo').scrollIntoView({block:'nearest'});
 };
});
grid.firstElementChild.click();
const codeTabs=all('.terminal .tabs button');
const python='import json\n\nwith open("train.jsonl", encoding="utf-8") as data:\n    for line in data:\n        row = json.loads(line)\n        for message in row["messages"]:\n            print(message["role"], message["content"])';
let source;
codeTabs.forEach((b,i)=>b.onclick=()=>{
 select(codeTabs,b);text('codeTitle',i?'Read the examples · Python 3':'train.jsonl · formatted preview');
 source=i?python:JSON.stringify(chat);
 const display=i?python:JSON.stringify(chat,null,2);
 one('#code').innerHTML=display.replace(/"[^"]*"/g,(v,idx)=>display[idx+v.length]===':'?'<b>'+v+'</b>':'<i>'+v+'</i>');
});
codeTabs[0].click();
const copy=one('#copy'),icon=copy.innerHTML;
let timer;
copy.onclick=async()=>{
 try{await navigator.clipboard.writeText(source);copy.textContent='Copied'}
 catch{const range=document.createRange();range.selectNodeContents(one('#code'));const s=getSelection();s.removeAllRanges();s.addRange(range);copy.textContent='Selected'}
 clearTimeout(timer);timer=setTimeout(()=>copy.innerHTML=icon,1900);
};
})();
