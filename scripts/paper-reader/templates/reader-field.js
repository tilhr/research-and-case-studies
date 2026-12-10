'use strict';
(()=>{
 const $=id=>document.getElementById(id), root=document.documentElement, paper=$('article'), parts=[...paper.querySelectorAll('.part')], focus=$('focus'), contents=$('contents'), drawer=$('reading-tools'), openTools=$('open-tools'), audio=$('audio');
 const toolbar=document.querySelector('.toolbar');
 if(toolbar&&window.matchMedia){
   const compact=window.matchMedia('(max-width: 760px), (hover: none) and (pointer: coarse) and (max-width: 1000px)');
   let lastY=window.scrollY,lastAt=performance.now(),down=0,up=0,holdUntil=0,frame=0,tap;
   function show(){
     delete toolbar.dataset.folded;
     down=up=0;
     holdUntil=performance.now()+720;
   }
   function sample(){
     frame=0;
     const y=Math.max(0,window.scrollY),now=performance.now(),dy=y-lastY,dt=now-lastAt;
     lastY=y;lastAt=now;
     if(!compact.matches||y<32||drawer.open||contents.open||toolbar.querySelector(':focus-visible')||
        toolbar.getBoundingClientRect().top>3){
       show();
       return;
     }
     if(dy>0){down+=dy;up=0;}
     else if(dy<0){down=0;up=dt>170 ? -dy : up-dy;}
     if(dy<0&&((dt<160&&-dy>=14&&-dy/Math.max(dt,1)>.55)||up>=52))show();
     else if(now>=holdUntil&&down>=34)toolbar.dataset.folded='true';
   }
   window.addEventListener('scroll',()=>{if(!frame)frame=requestAnimationFrame(sample);},{passive:true});
   function reset(){lastY=Math.max(0,window.scrollY);lastAt=performance.now();show();}
   compact.addEventListener('change',reset);
   window.addEventListener('pageshow',reset);
   window.addEventListener('hashchange',show);
   toolbar.addEventListener('focusin',show);
   contents.addEventListener('toggle',show);
   drawer.addEventListener('close',show);
   document.addEventListener('pointerdown',e=>{
     if(!compact.matches||!e.isPrimary||e.button!==0)return;
     tap={id:e.pointerId,x:e.clientX,y:e.clientY,at:performance.now(),start:window.scrollY};
   },{passive:true});
   document.addEventListener('pointermove',e=>{
     if(tap?.id===e.pointerId&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)>10)tap=null;
   },{passive:true});
   document.addEventListener('pointercancel',()=>{tap=null;},{passive:true});
   document.addEventListener('pointerup',e=>{
     if(tap?.id!==e.pointerId)return;
     if(performance.now()-tap.at<500&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)<=10&&Math.abs(window.scrollY-tap.start)<10)show();
     tap=null;
   },{passive:true});
 }
 const sections=parts.map((el,j)=>j===0 ? document.querySelector('.paperhead h1') : el.querySelector('h2'));
 let focused=false, i=0;
 const fragmentTarget=hash=>{try{return $(decodeURIComponent(hash.slice(1)));}catch{return null;}};
 const hashTarget=()=>fragmentTarget(location.hash);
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
     if(focused&&fragmentTarget(a.hash)===sections[i])a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
   }
 }
 function go(t,push=true){
   i=sectionIndex(t);sync();
   if(push && t?.id && hashTarget()!==t)history.pushState(null,'','#'+encodeURIComponent(t.id));
   if(t){t.tabIndex=-1;t.focus({preventScroll:true});(focused ? $('position') : t).scrollIntoView({block:'start'});}
 }
 focus.addEventListener('click',()=>{
    if(!focused)i=visibleIndex();
    const target=sections[i]; focused=!focused;sync();
    if(i>0)target.scrollIntoView({block:'start'});
 });
 for(const [id,step] of [['prev',-1],['next',1]])$(id).addEventListener('click',()=>{const destination=i+step;if(parts[destination])go(sections[destination]);});
 function inlineAnchor(e){const a=e.target.closest('a[href^="#"]');if(!a||e.ctrlKey||e.altKey||e.shiftKey||e.metaKey)return; const t=fragmentTarget(a.hash);if(!t)return;e.preventDefault();contents.open=false;go(t);}
 contents.addEventListener('click',inlineAnchor);paper.addEventListener('click',inlineAnchor);
 window.addEventListener('hashchange',()=>{const t=hashTarget();if(!t||t===sections[0]||paper.contains(t)){i=sectionIndex(t);sync();if(focused)$('position').scrollIntoView({block:'start'});}});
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
 const play=$('play'), seek=$('seek'), speed=$('speed'), status=$('audio-status');
 let starting=false;
 const labels={play:'Play narration',pause:'Pause narration',pending:'Starting narration',retry:'Retry narration'};
 const errorNote=$('audio-error');
 const announce=(message,error=false)=>{
   if(status.textContent!==message)status.textContent=message;
   errorNote.hidden=!error;
   if(error)errorNote.textContent=message;
 };
 const format=n=>Number.isFinite(n)?Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0'):'—';
 function updateAudio(){
   const state=starting?'pending':audio.error?'retry':audio.paused?'play':'pause';
   if(play.dataset.state!==state){
     play.dataset.state=state;
     play.setAttribute('aria-label',labels[state]);
     // Keep keyboard focus on the same button while play() is pending.
     if(starting)play.setAttribute('aria-disabled','true');else play.removeAttribute('aria-disabled');
   }
   const indicator=openTools.querySelector('span'), glyph=audio.paused?'✦':'♫';
   if(indicator.textContent!==glyph){
     indicator.textContent=glyph;
     openTools.setAttribute('aria-label',audio.paused?'Reading tools':'Reading tools, audio playing');
   }
   seek.disabled=!(Number.isFinite(audio.duration)&&audio.duration>0);
   if(!seek.disabled)seek.max=String(audio.duration);
   seek.value=String(audio.currentTime||0);
   seek.setAttribute('aria-valuetext',format(audio.currentTime)+' of '+format(audio.duration));
   $('audio-time').textContent=format(audio.currentTime)+' / '+format(audio.duration);
 }
 for(const e of ['loadedmetadata','timeupdate','durationchange','play','pause','ended','seeked'])audio.addEventListener(e,updateAudio);
 audio.addEventListener('error',()=>{announce('Audio unavailable. Try again.',true);updateAudio();});
 audio.addEventListener('playing',()=>{announce('');});
 audio.addEventListener('waiting',()=>{if(!audio.paused)announce('Buffering audio…');});
 play.addEventListener('click',async()=>{
   if(starting)return;
   if(!audio.paused){audio.pause();announce('');return;}
   starting=true;
   announce('Starting audio…');
   if(audio.error)audio.load();
   audio.playbackRate=Number(speed.value);
   updateAudio();
   try{await audio.play();}
   catch{announce('Playback failed. Try again.',true);}
   finally{starting=false;updateAudio();}
 });
 seek.addEventListener('input',()=>{if(!seek.disabled)audio.currentTime=Number(seek.value);});
 speed.addEventListener('change',()=>{audio.playbackRate=Number(speed.value);});
 window.addEventListener('pagehide',()=>audio.pause());
 audio.defaultPlaybackRate=Number(speed.value);audio.playbackRate=Number(speed.value);
 audio.controls=false;audio.hidden=true;$('listen-controls').hidden=false;$('speed-control').hidden=false;openTools.hidden=false;updateAudio();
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
 let printDetails=[];
 window.addEventListener('beforeprint',()=>{printDetails=[...paper.querySelectorAll('details:not([open])')];for(const d of printDetails)d.open=true;});
 window.addEventListener('afterprint',()=>{for(const d of printDetails)d.open=false;printDetails=[];});
 $('print').addEventListener('click',()=>{drawer.close();delete root.dataset.toolsOpen;window.print();});
 focus.hidden=false;sync();
})();
