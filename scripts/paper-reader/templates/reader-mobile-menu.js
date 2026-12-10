/* One scroll policy for all Reader editions. */
(()=>{
 const toolbar=document.querySelector('[data-reader-menu]');
 if(toolbar&&window.matchMedia){
   const compact=window.matchMedia('(max-width: 760px), (hover: none) and (pointer: coarse) and (max-width: 1000px)');
   // Reserve room when jumping to a heading beneath the sticky Classic controls.
   if(toolbar.matches?.('.rail,.reader-menu-stack')&&window.ResizeObserver){
     const size=new ResizeObserver(()=>{
       if(!toolbar.querySelector('details[open]')){
         document.documentElement.style.setProperty('--reader-menu-height',Math.ceil(toolbar.getBoundingClientRect().height)+'px');
       }
     });
     size.observe(toolbar);
   }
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
     if(!compact.matches||y<32||document.querySelector('dialog[open]')||toolbar.querySelector('details[open],select:focus,:focus-visible')||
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
   toolbar.addEventListener('toggle',show,true);
   document.addEventListener('close',show,true);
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
})();
