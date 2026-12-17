(function(){
"use strict";
const T=globalThis.Trade,A=globalThis.TradePack,ids=A?A.countries:T.names,products=A?A.products:T.products;
const $=id=>document.getElementById(id),N=ids.length,H=A?A.year:2024,years=T.vec(5,i=>H+1+i);
const lastItem=values=>values[values.length-1];
const esc=x=>String(x).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const options=(arr,labels)=>arr.map((x,j)=>'<option value="'+esc(x)+'">'+esc(labels?labels[j]:x)+'</option>').join("");
const money=(x,sign=false)=>Number.isFinite(x)?(sign&&x>0?"+":"")+(x<0?"−":"")+"$"+Math.abs(x).toLocaleString("en-US",{maximumFractionDigits:0}):"—";
const short=x=>!Number.isFinite(x)?"—":(x<0?"−":"")+"$"+Intl.NumberFormat("en-US",{notation:"compact",maximumFractionDigits:2}).format(Math.abs(x));
const num=(z,d=6)=>Number.isFinite(z)?z.toFixed(d):"—",signed=z=>Math.abs(z)<1e-12?"0":(z>0?"+":"")+num(z,7);
const pct=x=>Number.isFinite(x)?(100*x).toFixed(2)+"%":"—";
function table(head,rows){return '<div class="scroll"><table><thead><tr>'+head.map(c=>'<th>'+esc(c)+'</th>').join("")+'</tr></thead><tbody>'+rows.join("")+'</tbody></table></div>';}
const row=(a,sel=false)=>'<tr'+(sel?' class="selected"':'')+'>'+a.map(q=>'<td>'+q+'</td>').join("")+'</tr>';
const cards=entries=>'<div class="kpi">'+entries.map(([a,b])=>'<div><span class="muted">'+esc(a)+'</span><b>'+esc(b)+'</b></div>').join("")+'</div>';
const status=(s,i)=>s.known&&!s.known[i]?"Outside support":s.L[i]?"Locked in":s.supply[i]?"Supply":s.need[i]?"Near alternative":"No need signal";
const setup={X:{amount:5,unit:"pp",start:2},M:{amount:3,unit:"pp",start:2}};
let code,panels,mode,path,edgeId,info,ticket=0,view,cache={},privateKey="";
const initial=c=>ids.includes(c);
function fields(key,label){
 return '<div class="box"><strong>'+label+'</strong><div class="controls"><label>Adjustment<select id="'+key+'unit"><option value="pp">Growth, percentage points</option><option value="usd">Deviation, USD millions</option></select></label><label>First year<select id="'+key+'start">'+options([1,2,3,4,5],years)+'</select></label><label>Signed change<input type="number" step="any" required id="'+key+'amount"></label></div></div>';
}
function pathButtons(){
 $("paths").innerHTML=["B","X","M","J"].map((k,j)=>'<button data-path="'+k+'" aria-pressed="'+(path===k)+'">'+["B · Baseline","X · Export only","M · Import only","J · Joint"][j]+'</button>').join("");
}
function setInputs(key,data){
 for(const col of ["unit","start","amount"])$(key+col).value=data[col];
}
function reset(){
 code="903141";panels=["KR","US","JP"].filter(initial);mode="usd";path="J";edgeId=null;
 $("product").value=code;$("scale").checked=false;
 $("focus").value=panels[0]||ids[0];$("year").value=H+5;
 $("direction").value="in";$("comparison").value="scenario";$("layer").value="all";
 $("window").value=5;$("market").value="flexible";
 for(const k of ["X","M"])setInputs(k,setup[k]);
 update();
}
function keyInput(k){
 const amount=$(k+"amount").valueAsNumber;
 if(!Number.isFinite(amount))throw Error("Enter a signed change or zero.");
 return {unit:$(k+"unit").value,start:Number($(k+"start").value),amount};
}
// The pinned Firefox on some clusters predates DecompressionStream.
// Only the fixed gzip envelope written by publish.py is supported.
function unpackLocal(src){
 if(src[0]!==31||src[1]!==139||src[2]!==8||src[3]!==0)throw Error("Unexpected private data encoding");
 const out=new Uint8Array(new DataView(src.buffer).getUint32(src.length-4,true));
 let offset=80,n=0,last=0;
 function bits(k){
  if(offset+k>(src.length-8)*8)throw Error("Incomplete gzip member");
  let q=0;
  for(let j=0;j<k;j++,offset++)q|=((src[offset>>3]>>(offset&7))&1)<<j;
  return q;
 }
 function tree(widths){
  const count=Array(16).fill(0),next=count.slice(),lookup=count.map(()=>[]);
  widths.forEach(k=>{if(k)count[k]++;});
  for(let i=1;i<=15;i++)next[i]=(next[i-1]+count[i-1])*2;
  widths.forEach((k,s)=>{if(k)lookup[k][next[k]++]=s;});
  return ()=>{
   let code=0;
   for(let k=1;k<=15;k++){
    code=code*2+bits(1);
    if(lookup[k][code]!==undefined)return lookup[k][code];
   }
   throw Error("Invalid prefix");
  };
 }
 const lengths=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
 while(!last){
  last=bits(1);const kind=bits(2);
  if(!kind){
   offset=(offset+7)&~7;
   const k=bits(16);if((k^bits(16))!==65535)throw Error("Stored block size");
   for(let i=0;i<k;i++)out[n++]=bits(8);
   continue;
  }
  let literal,distance;
  if(kind===1){
   literal=tree(T.vec(288,i=>i<144?8:i<256?9:i<280?7:8));
   distance=tree(Array(32).fill(5));
  }else if(kind===2){
   const a=bits(5)+257,b=bits(5)+1,k=bits(4)+4;
   const ranks=Array(19).fill(0),lens=[];
   [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15].slice(0,k).forEach(z=>ranks[z]=bits(3));
   const read=tree(ranks);
   while(lens.length<a+b){
    const z=read();
    if(z<=15)lens.push(z);
    else lens.push(...Array(z===16?bits(2)+3:z===17?bits(3)+3:bits(7)+11).fill(z===16?lastItem(lens):0));
   }
   literal=tree(lens.slice(0,a));distance=tree(lens.slice(a));
  }else throw Error("Unexpected block type");
  while(true){
   const s=literal();
   if(s<256)out[n++]=s;
   else if(s===256)break;
   else{
    const idx=s-257,k=lengths[idx]+bits(idx===28?0:Math.max(0,(idx>>2)-1));
    const z=distance(),more=Math.max(0,(z>>1)-1);
    const back=z<4?z+1:((2+(z&1))<<more)+1+bits(more);
    if(back>n||n+k>out.length)throw Error("Invalid back-reference");
    for(let r=0;r<k;r++){out[n]=out[n-back];n++;}
   }
  }
 }
 if(n!==out.length)throw Error("Incomplete private data");
 return JSON.parse(new TextDecoder().decode(out));
}

async function unpack(text){
 const raw=atob(text),a=Uint8Array.from(raw,c=>c.charCodeAt(0));
 if(typeof DecompressionStream==='undefined')return unpackLocal(a);
 const stream=new Blob([a]).stream().pipeThrough(new DecompressionStream("gzip"));
 return JSON.parse(await new Response(stream).text());
}
async function loadPrivate(s){
 const runs=A.runs.filter(r=>r.focus===s.focus&&r.code===code&&r.window===s.window&&r.market===s.market);
 const run=runs.find(r=>r.X.unit===s.X.unit)||runs[0];
 if(!run)path="B";
 for(const k of ["X","M"]){
   if(run)setInputs(k,run[k]);
   $(k+"unit").disabled=k==="M"||runs.length<2;
   $(k+"start").disabled=$(k+"amount").disabled=true;
 }
 const requested=code;
 const key=requested+"."+s.window;
 if(key!==privateKey){
   const [piece,past,nets,previous]=await Promise.all([unpack(A.baselines[key]),unpack(A.history[code]),unpack(A.net[s.window]),unpack(A.previous)]);
   past.slice(-3).forEach((r,i)=>r.E=previous[i]);
   piece.B.forEach((r,i)=>Object.assign(r,nets[i]));
   cache={...piece,past};privateKey=key;
 }
 const packet=cache,all={B:packet.B};
 if(run){
  if(packet.run!==run){packet.scenarios=await unpack(run.payload);packet.run=run;}
  Object.assign(all,packet.scenarios);
 }
 else for(const k of ["X","M","J"])all[k]=packet.B;
 $("support").textContent=run?"Precomputed experiment. Select either adjustment profile under exports. B, X, M and J use the same underlying trade baseline.":"Baseline only at this selection. Choose an available experiment below to compare paths.";
 for(const series of Object.values(all)) for(const z of series)if(!z.shares){
   const matrix=T.ipf(z.x,z.m,packet.prior);
   z.shares=matrix.map(row=>row.map((v,j)=>z.m[j]>0?v/z.m[j]:0));
 }
 return {past:packet.past,paths:all,supported:Boolean(run)};
}
function chart(country,flow,ymax){
 const c=ids.indexOf(country),r=mode==="usd"?flow:"r"+flow;
 const obs=info.past,base=info.paths.B,scenario=info.paths[path];
 const dots=xs=>xs.map(s=>s[r][c]);
 const values=[dots(obs),dots(base),dots(scenario)],max=ymax||extent(c,flow);
 const Y=q=>160-135*Math.max(0,q)/max, X=j=>55+j*355/(obs.length+4);
 const label=v=>mode==="usd"?short(v):num(v,2),end=X(obs.length+4);
 let svg='<svg class="plot" viewBox="0 0 565 198" role="img" aria-label="'+esc(country)+' '+flow+' outlook"><rect x="'+X(obs.length-1)+'" width="'+(end-X(obs.length-1))+'" y="15" height="145" fill="#f0f7f6"/>';
 for(let i=0;i<3;i++){
  const q=i*max/2,y=Y(q);
  svg+='<path d="M55 '+y+'H410" stroke="#d5e2e4"/><text x="50" y="'+(y+4)+'" text-anchor="end">'+label(q)+'</text>';
 }
 svg+='<path d="M'+X(obs.length-1)+' 16V161" stroke="#677f89" stroke-dasharray="4 4"/>';
 const band=base.map(z=>z.bounds?.[flow]?.[c]);
 if(mode==="usd"&&base.every(z=>z.calibrated)&&band.every(a=>a?.every(Number.isFinite))){
  const outline=[...band.map((b,i)=>X(i+obs.length)+","+Y(b[0])),...band.map((b,i)=>X(i+obs.length)+","+Y(b[1])).reverse()];
  svg+='<polygon points="'+outline.join(" ")+'" fill="#c5e6e3"/>';
 }
 const coords=(a,start)=>a.map((q,i)=>Number.isFinite(q)?((i===0||!Number.isFinite(a[i-1]))?"M":"L")+X(i+start)+" "+Y(q):"").join(" ");
 const colors=["#16384a","#007567","#a53771"],tags=[country,flow.toUpperCase()+"₀",flow.toUpperCase()+"₁"];
 let ypos=[Y(lastItem(values[1])||0),Y(lastItem(values[2])||0)];
 if(Math.abs(ypos[0]-ypos[1])<17){ypos[0]-=10;ypos[1]+=10;}
 values.forEach((vs,j)=>{
   const v=j?[lastItem(values[0]),...vs]:vs;
   svg+='<path d="'+coords(v,j?obs.length-1:0)+'" fill="none" stroke="'+colors[j]+'" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="'+["none","6 5","1 5"][j]+'"/>';
   if(j){
    const h=+view.year-H-1;
    if(Number.isFinite(vs[h]))svg+='<circle cx="'+X(obs.length+h)+'" cy="'+Y(vs[h])+'" r="'+(j===2?3:4)+'" fill="'+colors[j]+'"/>';
    svg+='<text x="419" y="'+(ypos[j-1]+3)+'" style="fill:'+colors[j]+';font-weight:bold">'+tags[j]+' '+label(lastItem(vs))+'</text>';
   }
 });
 svg+='<text x="56" y="14" class="heavy">'+esc(country)+'</text>';
 for(const i of [0,Math.floor((obs.length-1)/2),obs.length-1,obs.length+4])svg+='<text x="'+X(i)+'" y="181" text-anchor="middle">'+(obs[0].year+i)+'</text>';
 return svg+'</svg>';
}
function extent(c,k){
 const s=mode==="usd"?k:"r"+k;
 return 1.1*Math.max(.1,...[...info.past,...info.paths.B,...info.paths[path]].map(a=>Math.max(a[s][c]||0,mode==="usd"&&a.calibrated?a.bounds?.[k]?.[c]?.[1]||0:0)));
}
function tradeView(k,w){
 const x=k==="x",sym=x?"X":"M",c=ids.indexOf(view.focus),h=view.year-H-1,b=info.paths.B,a=info.paths[path],t=a[h];
 const sv=b[h].bounds?.[k]?.[c];
 let html='<section><small>'+(x?"01 · Exports":"02 · Imports")+' &nbsp; / &nbsp; '+view.focus+' '+view.year+'</small><h2>'+(x?"Export":"Import")+' outlook</h2>';
 html+=cards([[sym+"₀ · Baseline",short(b[h][k][c])],[sym+"₁ · Selected",short(t[k][c])],["Change",short(t[k][c]-b[h][k][c])]]);
 html+='<p class="muted">'+(sv&&sv.every(Number.isFinite)?"Baseline 90% residual range "+short(sv[0])+" to "+short(sv[1])+". Check held-out coverage.":"No calibrated interval available.")+'</p><div class="legend"><b>Observed</b><b>'+sym+'₀</b><b>'+sym+'₁</b> '+(mode==="usd"?"Current USD":"RCA ratio")+'</div>';
 for(const id of panels)html+=chart(id,k,w);
 if(!panels.length)html+='<p>Use the economy selector to reveal a panel.</p>';
 html+='<h3>'+view.focus+' · Annual amounts in current USD</h3>';
 html+=table(["Year",sym+"₀",sym+"₁","Δ USD","RCA₀","RCA₁",x?"Supply":"Need","Range for baseline"],years.map((yr,i)=>{
   const u=b[i][k][c],v=a[i][k][c],band=b[i].bounds?.[k]?.[c];
   return row([yr,money(u),money(v),money(v-u,true),num(b[i]["r"+k][c],3),num(a[i]["r"+k][c],3),a[i].known&&!a[i].known[c]?"—":a[i][x?"supply":"need"][c]?"Yes":"No",band?.every(Number.isFinite)?band.map(short).join(" – "):"—"],i===h);
 }));
 html+='<details><summary>History and country comparisons</summary>';
 for(const id of panels){
   const j=ids.indexOf(id);
   html+='<h3>'+id+'</h3>'+table(["Year","Recorded","Baseline","Selected","Δ USD","RCA"],[
    ...info.past.map(z=>row([z.year,money(z[k][j]),"—","—","—",num(z["r"+k][j],4)])),
    ...a.map((z,i)=>row([z.year,"—",money(b[i][k][j]),money(z[k][j]),money(z[k][j]-b[i][k][j],true),num(z["r"+k][j],4)]))]);
 }
 html+='</details>';
 const trade=ids.map((id,j)=>({id,v:x?t.shares[c][j]*t.m[j]:t.shares[j][c]*t.m[c]})).filter(d=>d.v>0).sort((a,b)=>b.v-a.v);
 html+='<h3>'+(x?"Leading destinations":"Leading suppliers")+'</h3>'+table(["Economy","USD","Share of "+sym+"₁"],trade.slice(0,5).map(d=>row([d.id,money(d.v),pct(d.v/t[k][c])])));
 const absorb=ids.map((id,j)=>({id,v:t[k][j]-b[h][k][j]})).filter(d=>d.id!==view.focus&&Math.abs(d.v)>.005).sort((a,b)=>Math.abs(b.v)-Math.abs(a.v));
 html+='<details><summary>Changes elsewhere · '+view.market+' world</summary>'+table(["Economy","Δ USD"],absorb.map(d=>row([d.id,money(d.v,true)])))+'</details></section>';
 return html;
}
function network(){
 const h=view.year-H-1,c=ids.indexOf(view.focus),incoming=$("direction").value==="in",single=$("layer").value==="one";
 const obs=lastItem(info.past),b=info.paths.B[h],s=info.paths[path][h],future=$("comparison").value==="evolution";
 const a=future?obs:b,t=future?b:s;
 const weight=(q,i,j)=>single?q.shares[i][j]*q.L[j]/103:q.E[i][j];
 const pair=i=>incoming?[i,c]:[c,i];
 const links=ids.map((id,k)=>{
  const [i,j]=pair(k),orig=weight(obs,i,j),base=weight(b,i,j),val=weight(s,i,j),v=weight(t,i,j),u=weight(a,i,j);
  return {id,i,j,v,u,orig,base,val,delta:v-u,why:T.edge(a,t,i,j)};
 }).filter(l=>l.i!==l.j).sort((x,y)=>Math.abs(y.delta)-Math.abs(x.delta)||y.v-x.v||x.id.localeCompare(y.id));
 if(!links.some(x=>x.id===edgeId))edgeId=links[0].id;
 const pick=links.find(x=>x.id===edgeId),{i,j}=pick;
 const total=state=>incoming?T.sum(state.E.map(z=>z[c])):T.sum(state.E[c]);
 let html=cards([["Locked goods · G",obs.G[c]+" → "+b.G[c]+" → "+s.G[c]],["Exposure · observed",num(total(obs))],["Baseline",num(total(b))],["Selected",num(total(s))],["Full Δ",signed(total(t)-total(a))]]);
 html+='<p class="muted">Dimensionless weights · '+H+' observed → '+view.year+' baseline → '+view.year+' selected. G counts classified locked goods. '+(s.unknown[c]?s.unknown[c]+" unclassified goods at the focus. ":"")+'Incoming residual '+num(s.G[c]/103-T.sum(s.E.map(rr=>rr[c])))+'.</p>';
 const label=future?"Baseline minus observed":"Selected minus same-year baseline";

 const leading=links.filter(z=>Math.abs(z.delta)>1e-12);
 html+='<h3>'+label+' · '+(leading.length?leading.length+" changed links":"No change")+'</h3>';
 const prev=info.paths.B;
 // Use the same non-overlapping partner slots on both sides of the comparison.
 const show=links.slice(0,7);
 if(!show.some(e=>e.id===edgeId))show[show.length-1]=pick;
 const pos=show.map(l=>l.id).sort();
 const arrow=(l,m)=>{
   const idx=pos.indexOf(l.id),alpha=2*Math.PI*idx/pos.length-Math.PI/2;
   const u=Math.cos(alpha),v=Math.sin(alpha),coord=(r)=>[184+r*u,155+r*v];
   const [sx,sy]=coord(incoming?110:31),[ex,ey]=coord(incoming?31:110),[tx,ty]=coord(135);
   const color=l.delta>1e-12?"#007766":l.delta< -1e-12?"#a53e69":"#668496";
   const q=l[m];
   return (q>0?'<line x1="'+sx+'" y1="'+sy+'" x2="'+ex+'" y2="'+ey+'" stroke="'+color+'" stroke-width="'+Math.min(12,1+350*q)+'" marker-end="url(#arr'+m+')"/>':'')+'<text class="heavy" text-anchor="middle" x="'+tx+'" y="'+(ty+4)+'">'+l.id+'</text>';
 };
 const diagram=(m,tag)=>'<div><small>'+tag+'</small><svg class="plot" viewBox="0 0 368 310" role="img" aria-label="'+tag+'"><defs><marker id="arr'+m+'" markerWidth="9" markerHeight="9" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path fill="#43576b" d="M0 0L8 4L0 8Z"/></marker></defs>'+show.map(l=>arrow(l,m)).join("")+'<circle cx="184" cy="155" r="24" fill="#153345"/><text text-anchor="middle" x="184" y="160" style="fill:white;font-weight:bold">'+view.focus+'</text></svg></div>';
 html+='<div class="networkLayout"><div><div style="display:grid;grid-template-columns:1fr 1fr">'+diagram("u",future?"Observed":"Baseline")+diagram("v",future?"Baseline":"Selected")+'</div><p class="muted">Up to seven neighbors. Green increases, plum decreases, gray is unchanged. Widths cap at 0.0314. All partners remain in the ranking.</p></div>';
 html+=table(["Supplier → buyer","Observed","Baseline","Selected","Δ","Status"],links.map(l=>row(['<button data-edge="'+l.id+'">'+ids[l.i]+' → '+ids[l.j]+'</button>',num(l.orig),num(l.base),num(l.val),signed(l.delta),Math.abs(l.delta)<1e-12?"Unchanged":l.u===0?"Appeared":l.v===0?"Disappeared":l.delta>0?"Stronger":"Weaker"],l.id===edgeId)))+'</div>';
 const z=pick.why;
 html+='<div class="explain"><strong>'+ids[i]+' → '+ids[j]+' · '+code+'</strong><p>'+status(a,j)+' → '+status(t,j)+'. Supplier share '+(a.m[j]?pct(a.shares[i][j]):"unavailable")+' → '+(t.m[j]?pct(t.shares[i][j]):"unavailable")+'. '+(a.L[j]!==t.L[j]?"The importer changed its lock-in status.":t.L[j]?"The role was retained. Its contribution follows the supplier share.":"This product has no locked weight on either side.")+'</p>';
 html+=cards([["Product role Δ",signed(z.role)],["Product mix Δ",signed(z.mix)],["Other 102 Δ",signed(z.other)],["Basket Δ",signed(z.delta)]]);
 if(t.sensitive?.[i]?.[j])html+='<p>The direction is sensitive to partner allocation.</p>';
 if((a.known&&!a.known[j])||(t.known&&!t.known[j]))html+='<p>Incomplete product support. Interpret zero recorded contribution with caution.</p>';
 html+='</div>';
 html+=table(["Year",ids[j]+" supply","Need","Density","Threshold","Locked","Share","Product weight","Basket edge","B − observed","Selected − B"],[...info.past.slice(-3),...info.paths[path]].map(q=>{
  const k=q.year-H-1,flag=v=>v?"Yes":"No",ok=q.known?.[j]!==false;
  return row([q.year,ok?flag(q.supply[j]):"—",ok?flag(q.need[j]):"—",num(q.d[j],4),num(q.threshold,4),ok?flag(q.L[j]):"—",q.m[j]?pct(q.shares[i][j]):"—",num(q.L[j]*q.shares[i][j]/103),num(q.E[i][j]),k<0?"—":signed(prev[k].E[i][j]-obs.E[i][j]),k<0?"—":signed(q.E[i][j]-prev[k].E[i][j])],q.year===+view.year);
 }));
 const at=k=>info.paths[k][h];
 html+='<h3>Four paths · same market and year</h3>';
 const line=(label,fn)=>{
   const [u,v,w,r]=["B","X","M","J"].map(k=>fn(at(k)));
   return row([label,num(u),signed(v-u),signed(w-u),signed(r-u),signed(r-v-w+u)]);
 };
 html+=table(["Measure","B","X − B","M − B","J − B","Interaction"],[line("G · "+view.focus,z=>z.G[c]),line("Basket edge",z=>z.E[i][j]),line("Product edge",z=>z.shares[i][j]*z.L[j]/103)]);
 $("network").innerHTML=html;
}
function render(){
 const k=panels.length&&$("scale").checked?Math.max(...panels.flatMap(id=>["x","m"].map(r=>extent(ids.indexOf(id),r)))):0;
 $("usd").setAttribute("aria-pressed",mode==="usd");$("rca").setAttribute("aria-pressed",mode==="rca");
 $("charts").innerHTML=tradeView("x",k)+tradeView("m",k);network();pathButtons();
 if(info.supported===false)for(const b of $("paths").querySelectorAll("button"))b.disabled=b.dataset.path!=="B";
}
async function update(){
 const serial=++ticket;
 $("charts").setAttribute("aria-busy","true");
 try{
  $("error").textContent="";
  const term=$("product").value.trim().toLowerCase(),match=Object.keys(products).filter(p=>p===term.slice(0,6)||products[p].toLowerCase().includes(term));
  if(!term||match.length!==1)throw Error("Select one matching HS6 code from the product list.");
  code=match[0];$("product").value=code;$("description").textContent=code+" · "+products[code];
  const s={focus:$("focus").value,market:$("market").value,year:+$("year").value,window:+$("window").value,X:keyInput("X"),M:keyInput("M")};
  const result=A?await loadPrivate(s):T.fixture(code,s);
  if(serial!==ticket)return;
  view=s;info=result;
  if(!A)$("support").textContent="Artificial assumptions. Growth compounds from the first selected year. Dollar changes apply to each year’s baseline. The other 102 goods stay fixed in this teaching example.";
  $("countrySummary").textContent="Economy panels · "+(panels.join(", ")||"none");
  $("countries").innerHTML=ids.map(c=>'<label><input type="checkbox" value="'+c+'" '+(panels.includes(c)?"checked":"")+'>'+c+'</label>').join("");
  render();
 }catch(err){if(serial===ticket){info=null;$("error").textContent=err.message;$("charts").textContent="";$("network").textContent="";}}
 finally{if(serial===ticket)$("charts").setAttribute("aria-busy","false");}
}
$("status").textContent=A?"Private research · BACI "+A.release+" · last observation "+H+" · conditional projections "+(H+1)+"–"+(H+5):"Synthetic workshop · All amounts, roles and links are invented teaching examples. No empirical forecasts are loaded.";
if(A)$("status").className="real";
$("products").innerHTML=options(Object.keys(products),Object.values(products));$("focus").innerHTML=options(ids);
$("year").innerHTML=options(years);
$("assumptions").innerHTML=fields("X","Export assumption · X")+fields("M","Import assumption · M");
$("methods").textContent=A?A.methods:"The synthetic example has three selectable HS6 labels, eight economies and a fixed artificial remainder. It uses a synthetic density series and threshold fallback. Margin weights are illustrative and proportional to squared scale. No statistical intervals apply.";
if(A){
 const lab=document.createElement("label");lab.textContent="Available experiments";
 const pick=document.createElement("select");pick.id="presets";
 const presets=[...new Set(A.runs.map(r=>r.focus+" "+r.code))];
 pick.innerHTML=options(["Choose case",...presets]);lab.append(pick);$("support").after(lab);
 pick.onchange=()=>{if(!pick.selectedIndex)return;const [c,p]=pick.value.split(" ");$("focus").value=c;$("product").value=p;panels=[...new Set([c,...panels])];path="J";update();};
}
for(const id of ["product","focus","window","market","year","Xstart","Xunit","Xamount","Mstart","Munit","Mamount"]){
 $(id).onchange=()=>{if(id==="focus"){edgeId=null;if(!panels.includes($("focus").value))panels.push($("focus").value);}update();};
}
$("countries").onchange=()=>{panels=[...$("countries").querySelectorAll(":checked")].map(e=>e.value);if(info){$("countrySummary").textContent="Economy panels · "+(panels.join(", ")||"none");render();}};
$("reset").onclick=()=>{if($("presets"))$("presets").selectedIndex=0;reset();};
for(const k of ["usd","rca"])$(k).onclick=()=>{mode=k;if(info)render();};
$("scale").onchange=()=>{if(info)render();};
$("paths").onclick=e=>{if(e.target.dataset.path){path=e.target.dataset.path;if(info)render();}};
for(const k of ["direction","comparison","layer"])$(k).onchange=()=>{edgeId=null;if(info)network();};
$("network").onclick=e=>{if(e.target.dataset.edge){edgeId=e.target.dataset.edge;network();const el=$("network").querySelector('[data-edge="'+edgeId+'"]');if(el)el.focus({preventScroll:true});}};
reset();
})();
