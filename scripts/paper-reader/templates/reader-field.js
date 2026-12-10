'use strict';
(()=>{
 const $=id=>document.getElementById(id), root=document.documentElement, paper=$('article'), parts=[...paper.querySelectorAll('.part')], focus=$('focus'), contents=$('contents'), drawer=$('reading-tools'), openTools=$('open-tools'), audio=$('audio');
 const sections=parts.map(el=>el.querySelector('h2')||$('before-the-alarm'));
 let focused=false, i=0;
 const hashTarget=()=>{try{return $(decodeURIComponent(location.hash.slice(1)));}catch{return null;}};
 const sectionIndex=t=>Math.max(0,parts.indexOf(t?.closest('.part')));
 const visibleIndex=()=>Math.max(0,sections.findLastIndex(e=>e.getBoundingClientRect().top<=155));
 function sync(){
   parts.forEach((p,j)=>p.hidden=focused && i!==j);
   focus.setAttribute('aria-pressed',String(focused));
   focus.textContent=focused?'Full paper':'Focus section';
   $('position').hidden=!focused;$('pager').hidden=!focused;$('lede-label').hidden=focused;
   $('position').textContent='Section '+(i+1)+' of '+parts.length;
   $('prev').disabled=i===0;$('next').disabled=i===parts.length-1;
   for(const a of contents.querySelectorAll('a[href^="#"]')) {
     if(focused&&a.hash==='#'+sections[i].id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
   }
 }
 function go(t,push=true){
   i=sectionIndex(t);sync();
   if(push && t?.id && location.hash!=='#'+t.id)location.hash=t.id;
   if(t){t.tabIndex=-1;t.focus({preventScroll:true});(focused ? $('position') : t).scrollIntoView({block:'start'});}
 }
 focus.addEventListener('click',()=>{
    if(!focused)i=visibleIndex();
    const target=sections[i]; focused=!focused;sync();
    if(i>0)target.scrollIntoView({block:'start'});
 });
 for(const [id,step] of [['prev',-1],['next',1]])$(id).addEventListener('click',()=>{const destination=i+step;if(parts[destination])go(sections[destination]);});
 function inlineAnchor(e){const a=e.target.closest('a[href^="#"]');if(!a||e.ctrlKey||e.altKey||e.shiftKey||e.metaKey)return; const t=$(decodeURIComponent(a.hash.slice(1)));if(!t)return;e.preventDefault();contents.open=false;go(t);}
 contents.addEventListener('click',inlineAnchor);paper.addEventListener('click',inlineAnchor);
 window.addEventListener('hashchange',()=>{const t=hashTarget();if(t&&paper.contains(t)){i=sectionIndex(t);sync();if(focused)$('position').scrollIntoView({block:'start'});}});
 document.addEventListener('pointerdown',e=>{if(!contents.contains(e.target))contents.open=false;});
 document.addEventListener('keydown',e=>{
   if(e.key==='Escape'&&contents.open&&!drawer.open){contents.open=false;contents.querySelector('summary').focus();}
 });
 openTools.addEventListener('click',()=>{
   contents.open=false;
   if(!audio.getAttribute('src')){audio.preload='metadata';audio.src=audio.dataset.source;}
   drawer.showModal();root.dataset.toolsOpen='true';$('close-tools').focus({preventScroll:true});
 });
 $('close-tools').addEventListener('click',()=>drawer.close());
 drawer.addEventListener('click',e=>{if(e.target===drawer)drawer.close();});
 drawer.addEventListener('close',()=>{delete root.dataset.toolsOpen;openTools.focus({preventScroll:true});});
 const play=$('play'), seek=$('seek'), speed=$('speed');
 const format=n=>Number.isFinite(n)?Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0'):'—';
 function updateAudio(){
   play.textContent=audio.paused?'Play':'Pause';
   openTools.querySelector('span').textContent=audio.paused?'✦':'♫';
   openTools.setAttribute('aria-label',audio.paused?'Reading tools':'Reading tools, audio playing');
   seek.disabled=!(Number.isFinite(audio.duration)&&audio.duration>0);
   if(!seek.disabled)seek.max=String(audio.duration);
   seek.value=String(audio.currentTime||0);
   seek.setAttribute('aria-valuetext',format(audio.currentTime)+' of '+format(audio.duration));
   $('audio-time').textContent=format(audio.currentTime)+' / '+format(audio.duration);
 }
 for(const e of ['loadedmetadata','timeupdate','durationchange','play','pause','ended','seeked'])audio.addEventListener(e,updateAudio);
 audio.addEventListener('error',()=>{$('audio-status').textContent='The recording could not load. The paper is still available to read.';});
 play.addEventListener('click',async()=>{
   if(!audio.paused){audio.pause();return;}
   try{await audio.play();$('audio-status').textContent='';}
   catch{$('audio-status').textContent='Playback could not start. Check the connection and try again.';}
 });
 seek.addEventListener('input',()=>{if(!seek.disabled)audio.currentTime=Number(seek.value);});
 speed.addEventListener('change',()=>{audio.playbackRate=Number(speed.value);});
 window.addEventListener('pagehide',()=>audio.pause());
 audio.controls=false;audio.hidden=true;$('listen-controls').hidden=false;openTools.hidden=false;updateAudio();
 const edition=$('provenloom-reader');
 window.addEventListener('pageshow',()=>{edition.value=Array.from(edition.options).find(o=>o.defaultSelected).value;});
 edition.addEventListener('change',()=>{
   const target=hashTarget();
   const anchor=focused ? (target&&sectionIndex(target)===i?target:sections[i]) : (target||sections[visibleIndex()]);
   location.assign(edition.value + (anchor?.id && anchor!==sections[0]?'#'+encodeURIComponent(anchor.id):''));
 });
 for(const [key,values] of Object.entries({theme:['dark','light','system'],size:['standard','large','extra']})){
   const c=$(key), storage='provenloom-reader-v1-'+key;let value;
   try{value=localStorage.getItem(storage);}catch{}
   if(values.includes(value))c.value=value;root.dataset[key]=c.value;
   c.addEventListener('change',()=>{root.dataset[key]=c.value;try{localStorage.setItem(storage,c.value);}catch{}});
 }
 let serial=0;
 $('copy-link').addEventListener('click',async()=>{
  const url=new URL(document.querySelector('link[rel=canonical]').href), fragment=hashTarget(), target=focused ? (fragment&&sectionIndex(fragment)===i?fragment:sections[i]) : (fragment||sections[visibleIndex()]);
  if(target&&target.id!==sections[0].id)url.hash=target.id;
  try{$('copy-fallback').hidden=true;await navigator.clipboard.writeText(url.href);const n=++serial;$('copy-status').textContent=url.hash?'Section link copied.':'Paper link copied.';setTimeout(()=>{if(n===serial)$('copy-status').textContent='';},3000);}
  catch{$('copy-fallback').hidden=false;$('copy-value').value=url.href;$('copy-value').focus();$('copy-value').select();}
 });
 $('print').addEventListener('click',()=>{drawer.close();window.print();});
 focus.hidden=false;sync();
})();
