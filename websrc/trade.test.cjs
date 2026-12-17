"use strict";
const q=require("node:assert/strict"),T=require("./trade.js");
// Exercise the actual fixture without Array.prototype.at, as on the compute node.
const fs=require("node:fs"),vm=require("node:vm");
const source=name=>fs.readFileSync(require.resolve("./"+name),"utf8");
for(const file of ["trade.js","studio.js"])q.doesNotMatch(source(file),/\.at\s*\(/);
const sandbox=vm.createContext({});
vm.runInContext("delete Array.prototype.at;\n"+source("trade.js"),sandbox);
const legacy=vm.runInContext('Trade.fixture("903141",{focus:"KR",market:"flexible",window:5,X:{unit:"pp",start:2,amount:5},M:{unit:"pp",start:2,amount:3}})',sandbox);
q.equal(legacy.paths.J.length,5);
q.equal(legacy.paths.J[4].year,2029);
const result=[];
for(const product of Object.keys(T.products))for(const focus of ["KR","JP"])for(const market of ["flexible","fixed"])for(const window of [3,5,8]){
 const X={unit:"pp",start:2,amount:5},M={unit:"pp",start:2,amount:3};
 const a=T.fixture(product,{focus,market,window,X,M});
 const w=T.fixture(product,{focus,market,window,X:{...X,amount:0},M:{...M,amount:0}});
 const i=T.names.indexOf(focus);
 for(const key of "BXMJ")for(let h=0;h<5;h++){
  const s=a.paths[key][h],b=a.paths.B[h],k=w.paths[key][h];
  q.deepEqual(k.E,w.paths.B[h].E);q.deepEqual(k.m,w.paths.B[h].m);q.deepEqual(k.x,w.paths.B[h].x);
  q.deepEqual(a.past,w.past);q.deepEqual(b,w.paths.B[h]);
  q(Math.abs(T.sum(s.x)-T.sum(s.m))<.05);
  if(market==="fixed")q(Math.abs(T.sum(s.x)-T.sum(b.x))<.05);
  if(key==="M")q(Math.abs(s.x[i]-b.x[i])<.05);
  if(key==="X")q(Math.abs(s.m[i]-b.m[i])<.05);
  for(let j=0;j<T.names.length;j++){
    q(s.f[j][j]===0);q(Math.abs(T.sum(s.E.map(z=>z[j]))-s.G[j]/103)<1e-10);
    const d=T.edge(b,s,i,j);q(Math.abs(d.delta-d.role-d.mix-d.other)<1e-12);
  }
 }
 result.push({product,focus,market,window,passes:20});
}
q(!T.binary([.9,1.1,1]));q(T.binary([.9,1.1,1.2]));
q.throws(()=>T.margin(0,10,0,1,{amount:4,start:1,unit:"pp"}));
q.throws(()=>T.project([2,2,2],[2,2,2],1,4,3,"fixed"));
console.log(JSON.stringify({fixture:true,checks:result}));
