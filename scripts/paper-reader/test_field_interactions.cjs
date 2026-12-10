'use strict';
// Purposefully no DOM dependency: guard focus and the mobile toolbar across generated papers.
// Full browser checks cover geometry, clipboard, native dialog and media separately.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const script = ['reader-field.js','reader-mobile-menu.js'].map(f=>fs.readFileSync(path.join(__dirname,'templates',f),'utf8')).join('\n');
function node(id, top=0) {
  return {id, hidden:false, textContent:'',attrs:{},handlers:{},dataset:{},options:[],
    querySelector:()=>null,querySelectorAll:()=>[],getBoundingClientRect:()=>({top}),
    focus(){},scrollIntoView(){},contains(){return false;},addEventListener(type, fn){
      const previous=this.handlers[type];this.handlers[type]=previous?(...args)=>{previous(...args);fn(...args);}:fn;
    },
    setAttribute(key,value){this.attrs[key]=value;},removeAttribute(key){delete this.attrs[key];}};
}
async function run(){
for(const [title, section] of JSON.parse(process.argv[2])) {
  assert.ok(title && section);
  const nodes = new Map();
  const get = id=>{if(!nodes.has(id))nodes.set(id,node(id));return nodes.get(id);};
  const heading = get(title), nextHeading = node(section,620);
  const first = node('first'), second = node('second');
  second.querySelector = selector=>selector==='h2'?nextHeading:null;
  heading.closest = ()=>null; nextHeading.closest = ()=>second;
  nodes.set(section,nextHeading);
  get('article').querySelectorAll = ()=>[first,second];
  get('audio').paused=true;
  const icon=node('icon'); get('open-tools').querySelector=()=>icon;
  const win=node('window'), doc=node('document'), loc={hash:''};
  doc.documentElement=node('root');
  const toolbar=node('toolbar',0), compact=node('query');
  compact.matches=true; win.matchMedia=()=>compact;win.scrollY=200;
  doc.querySelector=selector=>selector==='.paperhead h1'?heading:selector==='[data-reader-menu]'?toolbar:null;
  // Unlike all known controls, absent paper titles must resolve to null.
  doc.getElementById=id=>id==='before-the-alarm' && title!==id ? null : get(id);
  const history={pushState(state,unused,hash){loc.hash=hash;}};
  let clock=0, callback;
  const performance={now:()=>clock};
  const requestAnimationFrame=fn=>{callback=fn;return 1;};
  vm.runInNewContext(script,{document:doc,window:win,location:loc,history,performance,requestAnimationFrame});
  const move=(y,dt)=>{clock+=dt;win.scrollY=y;win.handlers.scroll();callback();};
  const touch={pointerId:7,isPrimary:true,button:0,clientX:20,clientY:120};
  move(250,40);
  assert.equal(toolbar.dataset.folded,'true');
  doc.handlers.pointerdown(touch);
  doc.handlers.pointermove({...touch,clientY:180});
  doc.handlers.pointerup({...touch,clientY:180});
  assert.equal(toolbar.dataset.folded,'true','a swipe must not count as a tap');
  move(218,24);
  assert.equal(toolbar.dataset.folded,undefined,'fast up restores the toolbar');
  move(260,900);
  assert.equal(toolbar.dataset.folded,'true');
  doc.handlers.pointerdown(touch);
  doc.handlers.pointerup(touch);
  assert.equal(toolbar.dataset.folded,undefined,'a tap restores the toolbar');
  move(340,20);
  assert.equal(toolbar.dataset.folded,undefined,'ignore residual scroll briefly after a tap');
  move(420,900);
  assert.equal(toolbar.dataset.folded,'true');
  toolbar.handlers.focusin();
  assert.equal(toolbar.dataset.folded,undefined,'keyboard focus restores the toolbar');
  compact.matches=false;
  move(555,900);
  assert.equal(toolbar.dataset.folded,undefined,'desktop toolbar stays visible');
  const audio=get('audio'), play=get('play'), speed=get('speed'), status=get('audio-status');
  let resolvePlay, starts=0;
  speed.value='1';
  audio.play=()=>{starts++;audio.paused=false;audio.handlers.waiting();return new Promise(resolve=>{resolvePlay=resolve;});};
  audio.pause=()=>{audio.paused=true;audio.handlers.pause();};
  const pending=play.handlers.click();
  assert.equal(play.dataset.state,'pending');
  assert.equal(play.attrs['aria-disabled'],'true');
  assert.notEqual(play.disabled,true,'pending must keep keyboard focus');
  assert.match(status.textContent,/Buffering/);
  assert.equal(get('audio-error').hidden,true,'transient playback never replaces the narrator note');
  await play.handlers.click();
  assert.equal(starts,1,'pending blocks double activation');
  audio.handlers.playing();resolvePlay();await pending;
  assert.equal(status.textContent,'');
  assert.equal(play.dataset.state,'pause');
  assert.equal(play.attrs['aria-label'],'Pause narration');
  assert.equal(play.attrs['aria-disabled'],undefined);
  assert.equal(audio.playbackRate,1);
  await play.handlers.click();
  assert.equal(play.dataset.state,'play');
  audio.error={code:2};
  audio.handlers.error();
  assert.equal(play.dataset.state,'retry');
  assert.equal(play.attrs['aria-label'],'Retry narration');
  assert.match(status.textContent,/unavailable/);
  assert.equal(get('audio-error').hidden,false,'playback failures get separate feedback');
  get('focus').handlers.click();
  assert.equal(get('focus').attrs['aria-pressed'],'true',title);
  assert.equal(get('position').textContent,'Section 1 of 2',title);
  assert.equal(second.hidden,true,title);
  get('next').handlers.click();
  assert.equal(get('position').textContent,'Section 2 of 2',title);
  assert.equal(first.hidden,true,title);
  assert.equal(loc.hash,'#'+encodeURIComponent(section),title);
}
}
run().catch(error=>{console.error(error);process.exitCode=1;});
