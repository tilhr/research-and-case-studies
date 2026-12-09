"use strict";
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {runInNewContext} = require("node:vm");
const assert = require("node:assert/strict");
const html = readFileSync(join(__dirname,"superposition.html"),"utf8");
const script = html.match(/\/\/ MODEL START([\s\S]*?)\/\/ MODEL END/)[1];
const {probability:p,mysteryReadout:r,sample} = runInNewContext(script+";({probability,mysteryReadout,sample})");
for(let phase=0;phase<=360;phase++){
  assert.equal(p("coherent","Z",phase),.5);
  assert.equal(p("mixed","X",phase),.5);
  assert.ok(Math.abs(p("coherent","X",phase)-Math.cos(phase*Math.PI/360)**2)<1e-14);
}
for(const box of ["A","B"]) for(const phase of [0,180]){
  const z=r(box,phase,"Z"),x=r(box,phase,"X");
  assert.deepEqual([z.A,z.B],[.5,.5]);
  assert.equal(x[box],phase===0?1:0);
  assert.equal(x[box==="A"?"B":"A"],.5);
}
assert.deepEqual(Array.from(sample(1,100,()=>.5)),[100,0]);
assert.deepEqual(Array.from(sample(0,100,()=>0)),[0,100]);
console.log("Superposition: 361 phases, four mystery cases and deterministic shot limits passed.");
