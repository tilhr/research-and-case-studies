const vm=require('node:vm'),fs=require('node:fs'),a=require('node:assert/strict');
const h=fs.readFileSync(process.argv[2]||require('node:path').join(__dirname,'index.html'),'utf8'),s=[...h.matchAll(/<script(?: [^>]*)?>([\s\S]*?)<\/script>/g)].map(x=>x[1]);s.forEach(x=>new vm.Script(x));
const gold=vm.runInNewContext(s[0]+`
const p={ambient:24,limit:34,idle:250,heat:1050,start:4,duration:5,speed:45,on:31,band:2,budget:12};
const r=CONTROLLERS.map(c=>simulate(p,c.kind)),g=configurations(p);
({r,g,warm:simulate({...p,ambient:28},'fixed'),warmGrid:configurations({...p,ambient:28}),zero:simulate({...p,speed:0},'fixed'),impossible:configurations({...p,limit:20})})`);
a.equal(gold.g.length,88);a.equal(gold.r[0].samples.length,1201);a(Math.abs(gold.r[0].metrics.energy-160*.45**3/3)<1e-10);a.equal(gold.zero.metrics.energy,0);a(gold.warm.metrics.peak>gold.r[0].metrics.peak);a(!gold.impossible.some(x=>x.metrics.ok));a.equal(gold.warmGrid.filter(x=>x.metrics.ok).length,0);
a(gold.g.every((x,i,arr)=>!i||x.metrics.energy>=arr[i-1].metrics.energy));a.equal(gold.g.filter(x=>x.metrics.ok).length,32);
for(const r of gold.r){a(r.samples.every(([t,f])=>Number.isFinite(t)&&f>=0&&f<=1));a(r.metrics.over>=0&&r.metrics.over<=1200)}
console.log(JSON.stringify({controllers:gold.r.map(x=>[x.kind,x.metrics]),passing:gold.g.filter(x=>x.metrics.ok).length,best:gold.g.find(x=>x.metrics.ok)},null,2));
