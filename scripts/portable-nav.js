(()=>{
 const dialog=document.querySelector('#workspace'),frame=dialog.querySelector('iframe');
 let active;
 function clear(){if(active){URL.revokeObjectURL(active);active=null}}
 dialog.onclose=()=>{frame.removeAttribute('src');clear()};
 document.querySelector('#leave').onclick=()=>dialog.close();
 function navigate(e){
  const anchor=e.target.closest('a[href]');
  if(!anchor||e.defaultPrevented)return;
  const href=anchor.getAttribute('href');
  if(!href.startsWith('/')){
    if(anchor.ownerDocument!==document&&/^https?:/.test(href)){anchor.target='_blank';anchor.rel='noopener noreferrer'}
    return;
  }
  const [route,fragment]=href.split('#');
  if(route==='/'){e.preventDefault();dialog.close();document.querySelector('#top').scrollIntoView();return}
  const page=bundle.pages[route]||bundle.pages[route.split('?')[0]];
  if(!page)return;
  e.preventDefault();
  if(route.includes('.ipynb')||route.endsWith('.csv')||route==='/recordline-offline.html'){
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([page],{type:'application/octet-stream'}));
   a.download=route.includes('input=files')?'Recordline-Train-Your-Files.ipynb':route.split('/').pop();
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);return;
  }
  clear();
  const html=page.replace('/* LIB_STYLES */',()=>bundle.styles);
  active=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));
  frame.onload=()=>frame.contentDocument?.addEventListener('click',navigate,true);
  frame.src=active+(fragment?'#'+fragment:'');
  if(!dialog.open)dialog.showModal();
 }
 document.addEventListener('click',navigate,true);
})();
