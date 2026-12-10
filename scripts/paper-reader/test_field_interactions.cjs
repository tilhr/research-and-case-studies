'use strict';
// Purposefully no DOM dependency: guard the focus transition for every generated paper.
// Full browser checks cover geometry, clipboard, native dialog and media separately.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const script = fs.readFileSync(path.join(__dirname,'templates','reader-field.js'),'utf8');
function node(id, top=0) {
  return {id, hidden:false, textContent:'',attrs:{},handlers:{},dataset:{},options:[],
    querySelector:()=>null,querySelectorAll:()=>[],getBoundingClientRect:()=>({top}),
    focus(){},scrollIntoView(){},addEventListener(type, fn){this.handlers[type]=fn;},
    setAttribute(key,value){this.attrs[key]=value;},removeAttribute(key){delete this.attrs[key];}};
}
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
  doc.querySelector=selector=>selector==='.paperhead h1'?heading:null;
  // Unlike all known controls, absent paper titles must resolve to null.
  doc.getElementById=id=>id==='before-the-alarm' && title!==id ? null : get(id);
  const history={pushState(state,unused,hash){loc.hash=hash;}};
  vm.runInNewContext(script,{document:doc,window:win,location:loc,history});
  get('focus').handlers.click();
  assert.equal(get('focus').attrs['aria-pressed'],'true',title);
  assert.equal(get('position').textContent,'Section 1 of 2',title);
  assert.equal(second.hidden,true,title);
  get('next').handlers.click();
  assert.equal(get('position').textContent,'Section 2 of 2',title);
  assert.equal(first.hidden,true,title);
  assert.equal(loc.hash,'#'+encodeURIComponent(section),title);
}
