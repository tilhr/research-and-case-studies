"use strict";
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {runInNewContext}=require("node:vm");
const assert=require("node:assert/strict");
const html=readFileSync(join(__dirname,"same-bits.html"),"utf8");
const {distribution:d,measure,matches}=runInNewContext(html.match(/\/\/ MODEL START([\s\S]*?)\/\/ MODEL END/)[1]+";({distribution,measure,matches})");
const samples=[.125,.375,.625,.875];
for(const state of ["bell","mixture"]) for(const l of ["Z","X"]) for(const r of ["Z","X"]){
  const p=d(state,l,r),paired=l===r&&(l==="Z"||state==="bell");
  assert.deepEqual(Array.from(p),paired?[.5,0,0,.5]:[.25,.25,.25,.25]);
  assert.equal(p[0]+p[1],.5);
  assert.equal(p[0]+p[2],.5);
  let i=0;
  const counts=measure(p,256,()=>samples[i++%4]);
  assert.deepEqual(Array.from(counts),paired?[128,0,0,128]:[64,64,64,64]);
  assert.equal(matches(counts),paired?256:128);
}
console.log("Same Bits: all eight distributions, local marginals and deterministic batches passed.");
