/* Shared opt-in section view for Original and Reader v2. */
(()=>{
  const get=id=>document.getElementById(id), mode=get('section-mode');
  const paper=document.querySelector('main article'), controls=get('section-navigation');
  const toggle=get('section-toggle'), previous=get('section-prev'), next=get('section-next'), count=get('section-count');
  const heading=document.querySelector('main h1'), blocks=[...paper.children];
  const primary=blocks.filter(n=>n.matches('h2[id]:not([data-reader-subtitle],[data-reader-opening])'));
  const starts=primary.length?primary:blocks.filter(n=>n.matches('h3[id]'));
  if(!heading||!starts.length)return;
  const anchors=[heading,...starts], sections=[[]];
  for(const block of blocks){
    if(starts.includes(block))sections.push([]);
    sections.at(-1).push(block);
  }
  const find=fragment=>{
    try{return fragment?.startsWith('#')?get(decodeURIComponent(fragment.slice(1))):null;}
    catch{return null;}
  };
  const indexOf=target=>sections.findIndex(group=>group.some(node=>node===target||node.contains(target)));
  const visible=()=>Math.max(0,anchors.findLastIndex(a=>a.getBoundingClientRect().top<=145));
  let enabled=false,index=0;
  const sync=()=>{
    sections.forEach((group,i)=>group.forEach(el=>el.toggleAttribute('data-reader-section-hidden',enabled&&i!==index)));
    toggle.setAttribute('aria-pressed',String(enabled));
    toggle.textContent=enabled?'Full paper':'Focus section';
    controls.hidden=!enabled;
    count.textContent='Section '+(index+1)+' of '+sections.length;
    previous.disabled=index===0;next.disabled=index===sections.length-1;
  };
  function move(i,target=anchors[i],record=true){
    index=i;sync();
    if(record&&target.id&&target!==find(location.hash))history.pushState(null,'','#'+encodeURIComponent(target.id));
    target.tabIndex=-1;
    target.focus({preventScroll:true});target.scrollIntoView({block:'start'});
  }
  toggle.addEventListener('click',()=>{
    if(!enabled)index=visible();
    enabled=!enabled;sync();
    anchors[index].scrollIntoView({block:'start'});
  });
  previous.addEventListener('click',()=>{if(index>0)move(index-1);});
  next.addEventListener('click',()=>{if(index+1<sections.length)move(index+1);});
  document.addEventListener('click',event=>{
    if(!enabled||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey)return;
    const anchor=event.target.closest('a[href^="#"]');
    if(!anchor||anchor.hash!==location.hash)return;
    const target=find(anchor.hash);
    const dest=target===heading?0:indexOf(target);
    if(dest>=0){event.preventDefault();move(dest,target,false);}
  });
  window.addEventListener('hashchange',()=>{
    if(!enabled)return;
    const target=find(location.hash);
    const dest=target===heading?0:indexOf(target);
    if(dest>=0)move(dest,target,false);
    else if(!location.hash)move(0,heading,false);
  });
  mode.hidden=false;sync();
})();
