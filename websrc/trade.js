/* Standalone teaching data. Real records are read only from the private offline pack. */
(function(root){
"use strict";
const sum=a=>a.reduce((x,y)=>x+y,0);
const vec=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
const zero=n=>vec(n,()=>0);
const table=(n,fn)=>vec(n,i=>vec(n,j=>fn(i,j)));
const column=(a,j)=>a.map(r=>r[j]);
const names=["KR","US","JP","CN","DE","TW","SG","NL"];
const products={"903141":"Optical inspection of semiconductor wafers and photomasks","854232":"Electronic integrated circuits · memories","848620":"Equipment for semiconductor fabrication"};
const dims=names.length;
function margin(before,base,prior,h,control){
  if(h<control.start || !control.amount)return base;
  if(control.unit==="pp"&&(!before||!prior))throw Error("Use dollars when a previous value is zero.");
  const y=control.unit==="pp"?before*(base/prior+control.amount/100):base+control.amount*1e6;
  if(!Number.isFinite(y)||y<0)throw Error("Negative or invalid amount. Minimum dollar change is −"+(base/1e6).toFixed(3)+" million.");
  return y;
}
function project(x,m,k,a,b,market){
  const w=sum(x);
  if(market==="fixed"&&a+b>w+1e-5)throw Error("Infeasible. With fixed world trade, both targets together must fit within $"+(w/1e6).toFixed(2)+" million.");
  const vx=x.map(v=>(v+1e6)**2),vm=m.map(v=>(v+1e6)**2);
  const adjust=(v,s,target,locked)=>{
    let r=v.map((q,i)=>i===k?locked:q),free=vec(v.length,i=>i!==k);
    for(let iter=0;iter<=r.length;iter++){
      const d=target-sum(r),den=sum(s.map((z,i)=>free[i]?z:0));
      if(Math.abs(d)<.0001)break;
      if(!den)throw Error("No unpinned trading partners.");
      for(let i=0;i<r.length;i++)if(free[i]){
        r[i]+=d*s[i]/den;
        if(r[i]<0){free[i]=false;r[i]=0;}
      }
    }
    return r;
  };
  let target=w;
  if(market!=="fixed"){
    // The squared adjustment cost has a monotone derivative in the free world total.
    const price=(v,s,locked,total)=>{
      const z=adjust(v,s,total,locked),j=z.findIndex((q,i)=>i!==k&&q>0);
      return j<0?-Infinity:(z[j]-v[j])/s[j];
    };
    let lo=a+b,hi=Math.max(w+a+b+1,lo+1);
    for(let it=0;it<60;it++){
      const t=(lo+hi)/2;
      if(price(x,vx,a,t)+price(m,vm,b,t)<0)lo=t;else hi=t;
    }
    target=hi;
  }
  const u=adjust(x,vx,target,a),v=adjust(m,vm,target,b);
  if(u.some((z,i)=>z+v[i]>target+.001))throw Error("Partner capacity binds. Reduce the shock or choose a flexible world total.");
  return [u,v];
}
function ipf(x,m,prior){
  const n=x.length,total=sum(x);
  if(!total)return table(n,()=>0);
  const bound=x.findIndex((v,i)=>v+m[i]>=total-.0001);
  if(bound>=0)return table(n,(i,j)=>i===j?0:i===bound?m[j]:j===bound?x[i]:0);
  const f=table(n,(i,j)=>i===j?0:prior[i][j]+.035*x[i]*m[j]/total);
  for(let t=0;t<2500;t++){
    for(let i=0;i<n;i++){
      const s=sum(f[i]);f[i]=f[i].map(q=>s?q*x[i]/s:0);
    }
    for(let j=0;j<n;j++){
      const s=sum(column(f,j));
      for(let i=0;i<n;i++)f[i][j]=s?f[i][j]*m[j]/s:0;
    }
    if(f.every((r,i)=>Math.abs(sum(r)-x[i])<.005))return f;
  }
  throw Error("Bilateral scaling did not reach the five-cent tolerance.");
}
function binary(hist){return hist.slice(-3).filter(z=>z>1).length>=2;}
function fixture(code,settings){
  const n=dims,p=Object.keys(products).indexOf(code),focus=names.indexOf(settings.focus);
  const seed=(p+2)*31;
  const sample=t=>table(n,(i,j)=>i===j?0:
    1e6*(8+((i*17+j*11+seed)%23))*(1+.026*t)*(1+.19*Math.sin(i*3+j+t*.48))*
    (j===0?2.4:1)*(i===0?.69+.038*t:1)*(i===2&&j===0?2:1));
  const history=vec(10,i=>sample(i));
  const window=settings.window,prior=table(n,(i,j)=>sum(history.slice(-window).map((f,h)=>f[i][j]*2**((h-window+1)/2)))/sum(vec(window,h=>2**((h-window+1)/2))));
  // Collapse 102 fixed artificial goods to their count and directed contribution.
  const background=vec(n,j=>4+(j*7+seed)%12);
  const other=table(n,(i,j)=>i===j?0:background[j]*(1+(i*11+j*7)%13)/
    sum(vec(n,u=>u===j?0:1+(u*11+j*7)%13))/103);
  function state(f,t,prev){
    const x=f.map(sum),m=vec(n,j=>sum(column(f,j)));
    const totals=(v,mult)=>v.map((q,i)=>q+1e9*(4.8+((i*5+mult)%7))*(1+.013*t));
    let ax=totals(x,4),am=totals(m,1);am=am.map(q=>q*sum(ax)/sum(am));
    const rc=(a,v)=>a.map((q,i)=>q/v[i]/(sum(a)/sum(v)));
    const rx=rc(x,ax),rm=rc(m,am);
    const count=(key,z)=>z.map((v,j)=>binary(prev.slice(-2).map(a=>a[key][j]).concat(v)));
    const supply=count("rx",rx),need=count("rm",rm);
    const d=vec(n,j=>.18+((j*13+seed)%11)*.03+.018*Math.sin(j+t));
    const values=d.filter((q,i)=>supply[i]).sort((a,b)=>a-b);
    const pos=(values.length-1)/4,ix=Math.floor(pos);
    const threshold=values.length<5?.312:values[ix]+(values[ix+1]-values[ix])*(pos-ix);
    const L=vec(n,j=>+(need[j]&&!supply[j]&&d[j]<threshold));
    const shares=table(n,(i,j)=>m[j]?f[i][j]/m[j]:0);
    const E=table(n,(i,j)=>other[i][j]+L[j]*shares[i][j]/103);
    return {year:2015+t,x,m,rx,rm,need,supply,d,threshold,L,shares,E,G:background.map((b,j)=>b+L[j]),unknown:zero(n),known:vec(n,()=>true),f};
  }
  const past=[];
  history.forEach((f,t)=>past.push(state(f,t,past)));
  const B=[];
  for(let h=1;h<=5;h++){
    const raw=sample(h+9),x=raw.map(sum),m=vec(n,j=>sum(column(raw,j)));
    B.push(state(ipf(x,m,prior),9+h,past.concat(B)));
  }
  const result={B},observed=past[past.length-1];
  for(const k of ["X","M","J"]){
    const arr=[];
    for(let h=1;h<=5;h++){
      const b=B[h-1],pb=h===1?observed:B[h-2],prev=h===1?observed:arr[h-2];
      const target=(s,val)=>k===s||k==="J"?margin(prev[val][focus],b[val][focus],pb[val][focus],h,settings[s]):b[val][focus];
      const x=target("X","x"),m=target("M","m");
      let f=b.f;
      if(x!==b.x[focus]||m!==b.m[focus])f=ipf(...project(b.x,b.m,focus,x,m,settings.market),prior);
      arr.push(state(f,9+h,past.concat(arr)));
    }
    result[k]=arr;
  }
  return {past,paths:result};
}
function edge(a,b,i,j){
  const delta=b.E[i][j]-a.E[i][j];
  const role=(b.L[j]-a.L[j])*a.shares[i][j]/103;
  const mix=b.L[j]*(b.shares[i][j]-a.shares[i][j])/103;
  const status= Math.abs(delta)<1e-12?"Unchanged":a.E[i][j]===0?"Appeared":b.E[i][j]===0?"Disappeared":delta>0?"Stronger":"Weaker";
  return {delta,role,mix,product:role+mix,other:delta-role-mix,status};
}
const api={margin,project,ipf,binary,fixture,edge,names,products,sum,vec};
if(typeof module!=="undefined")module.exports=api;
root.Trade=api;
})(globalThis);
