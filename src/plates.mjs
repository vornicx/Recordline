const ink='#153fa6', paper='#e5ebf5', white='#f4f3e8';
const range=n=>Array.from({length:n},(_,i)=>i);
const path=(d,attrs='')=>`<path d="${d}" ${attrs}/>`;
const dot=(x,y,r,attrs='')=>`<circle cx="${x}" cy="${y}" r="${r}" ${attrs}/>`;
const line=(x,y,x2,y2,attrs='')=>path(`M${x} ${y}L${x2} ${y2}`,attrs);
const tri='stroke="#c0d0f9" stroke-width=".7"';
const stamp=(x,y)=>`<g transform="translate(${x} ${y})" aria-hidden="true">${path('M-10 0H10M0 -10V10','stroke="#acc3ff"')}${dot(0,0,5,'stroke="#acc3ff" fill="none"')}</g>`;
const decor=range(16).map(i=>`<path d="M56 ${72+i*20}h${i%4?4:9}" stroke="#c1d1ff" opacity=".7"/>`).join('');
const sheet=(y,i)=>{
 const layer=[126,-54,373,-54,465,11,214,11];
 const p=layer.map((v,k)=>(k%2?v+y:v)).join(',');
 const detail=range(13).map(j=>line(144+j*7,y-45,188+j*7,y-15,`opacity="${j%3?.53:.9}"`)).join('');
 const rows=range(5).map(j=>path(`M${282+j*7} ${y-40+j*7}h${82-j*3}`,`opacity="${j%2?.54:.77}"`)).join('');
 return `<g stroke="${i===0?ink:'#a7c0ff'}" stroke-width="1">
 <polygon points="${p}" fill="${i===0?white:i%2?'#2852bc':'#3865d0'}"/>
 ${detail}${rows}
 <path d="M${132} ${y-50}h235l80 57H219Z" fill="none" stroke-dasharray="2 4" opacity=".3"/>
 </g>`;
};
const chips=range(23).map(i=>{
 const x=74+(i*29)%139,y=118+(i*53)%213,rot=-45+(i*47)%92;
 return `<g transform="translate(${x} ${y}) rotate(${rot})"><rect width="${9+i%3*8}" height="${4+i%4*3}" fill="${i%5===0?white:i%2?'#a8c0ff':'#6188df'}" opacity="${.52+(i%4)*.12}"/>${i%3===0?line(-8,0,-12,14,tri):''}</g>`;
}).join('');
const drilling=range(15).map(i=>dot(396+i*4.7,342+(i%3)*6,1,'fill="#d0ddff"')).join('');
export function heroPlate(){
 return `<figure class="rl-plate">
 <figcaption class="rl-plate-cap"><span>RECORDLINE FIELD STUDIES</span><span>VOL. 01 / PLATE A</span></figcaption>
 <svg class="rl-plate-svg" viewBox="0 0 530 404" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="rl-figure-title">
 <title id="rl-figure-title">Scattered paper fragments converge into aligned layers of a record.</title>
 <defs><pattern id="plate-grid" width="13" height="13" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".65" fill="#acc3ff" opacity=".48"/></pattern>
 <pattern id="plate-screen" width="3" height="3" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".58" fill="#071f74" opacity=".33"/></pattern>
 </defs>
 <rect x="14" y="12" width="502" height="370" fill="none" stroke="#7199f5" stroke-dasharray="1 3"/>
 <rect x="26" y="24" width="478" height="345" fill="url(#plate-grid)" opacity=".74"/>
 <path d="M262 37v329M65 199h416" stroke="#a8c4ff" stroke-width=".65" stroke-dasharray="5 6" opacity=".8"/>
 <g fill="none" stroke="#94b4ff" stroke-width=".65" opacity=".8">
  <ellipse cx="273" cy="217" rx="184" ry="118" transform="rotate(-18 273 217)" stroke-dasharray="3 5"/>
  <ellipse cx="273" cy="217" rx="143" ry="101" transform="rotate(-18 273 217)"/>
  ${range(6).map(i=>path(`M${81+i*11} ${305+i*5} Q${188+i*5} ${275-i*8} ${274+i*16} ${137+i*5}`)).join('')}
 </g>
 ${decor}${chips}
 <g transform="translate(39 18) rotate(-13 277 199)">
  <polygon points="173,253 424,253 488,329 233,329" fill="#082779" opacity=".55"/>
  <polygon points="173,253 424,253 488,329 233,329" fill="url(#plate-screen)"/>
  ${[278,252,226,200,174].map((y,i)=>sheet(y,4-i)).join('')}
 </g>
 ${stamp(57,52)}${stamp(488,62)}${stamp(470,348)}
 ${drilling}
 <g fill="#e1e9ff" font-family="monospace" font-size="8">
 <text x="69" y="54">COLLECTION</text><text x="352" y="64">ALIGNED FIELDS</text>
 <text x="66" y="357">SOURCE / FRAGMENTARY</text><text x="362" y="364">FIG. A-01 · 018</text>
 </g>
 <path d="M21 25v-8h8m474 0h8v8M21 359v18h8m474 0h8v-18" fill="none" stroke="#d4e0ff"/>
 </svg>
 <div class="rl-plate-colophon"><span>A study in turning fragments into records.</span><code>01 — 018</code></div></figure>`;
}
const elements=[
' <path d="M22 30h47l17 15v52H22Z M69 30v17h17" fill="#e2ecfe"/><path d="M48 21h49l16 16v48H48Z M97 21v17h16" fill="#f3f5fc"/><path d="M55 49h47m-47 8h24m-24 8h38"/><path d="M29 73h12m-12 8h10"/> ',
' <path d="M19 30h90v53H19Z" fill="#e2ecfe"/><path d="M28 42h17m8 0h47M28 52h15m10 0h47M28 63h15m10 0h32"/><path d="M62 50l27 21" stroke-dasharray="2 2"/><circle cx="69" cy="52" r="13" fill="#f3f5fc"/><path d="m79 61 19 18 M64 51l4 4 7-7"/> ',
' <path d="M28 25h75v60H28Z" fill="#e2ecfe"/><path d="M19 35h75v60H19Z" fill="#f3f5fc"/><path d="M31 49h50m-50 13h50m-50 13h50 M42 43v38m24-38v38"/><path d="M101 61h17m-6-5 6 5-6 5"/> '
];
export function toolPlate(i){
 return `<svg class="rl-tool-plate" viewBox="0 0 130 112" aria-hidden="true">
 <g stroke="${ink}" stroke-width="1.25" fill="none"><path d="M9 10h10m-5-5v10M113 101h10m-5-5v10" opacity=".55"/>${elements[i]}</g><path d="M6 105h79" stroke="#5279bb" stroke-dasharray="2 3"/></svg>`;
}
