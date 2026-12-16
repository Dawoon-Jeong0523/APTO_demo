(function(){
'use strict';
const M=window.AptoModel, $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const routes=['Trade landscape','Opportunities','Investment plans','Technology test','Evidence review'];
const icons={
chart:'M3 3v18h18 M8 16v-5m5 5V5m5 11V8',grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
tune:'M3 7h4m5 0h9M3 17h9m5 0h4 M12 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0m5 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0',
chip:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5Q16 3 12 6v14',info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5m0-9v.5',
reset:'M3 4v6h6M3 10a9 9 0 1 1 2 8',brief:'M6 2h8l5 5v15H5V2zM13 2v6h6M9 12h6m-6 4h6',
close:'M5 5l14 14M5 19L19 5',print:'M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6zM17 12h1'
};
const icon=name=>`<svg width="19" height="19" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name]}"/></svg>`;
const escapeText=t=>String(t).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[c]));
const fresh=()=>({page:0,year:2023,plan:0,net:3,loss:4,base:6,extra:[3,1],saved:[0,2],funds:[[450,350,100,100],[200,250,350,200]],tech:0,reach:10,gain:130,event:1,arm:2,note:'',usd:100,target:150,years:12});
let s=fresh();
const money=n=>'$'+n.toLocaleString('en-US')+'M';
const names=['Research','Prototypes & testing','Process improvement','Workforce training'];
const colors=['#007566','#42a998','#e4a068','#859eb7'];
const plans=['A. Entry','B. Retention'];
const history={2007:[74,44],2023:[53,66]};
const facts=()=>history[s.year], poss=()=>103-facts()[0];
const calc=(p=-1)=>M.evaluate({held:facts()[0],rival_final:facts()[1]+s.net,losses:s.loss,reference_entries:s.base,extra_entries:p===-1?0:s.extra[p],prevented_exits:p===-1?0:s.saved[p]});
const budgetOK=p=>{try{M.budget(s.funds[p]);return true}catch{return false}};
const headline=(label,h,d,extra='')=>`<div class="top"><div><div class="kicker">${label}</div><h1>${h}</h1><p>${d}</p></div>${extra}</div>`;
const go=(i,text,c='primary')=>`<button class="${c}" data-page="${i}">${text}</button>`;
const segment=(key,choices,active,cls='segment')=>`<div role="group" aria-label="${key} selection" class="${cls}">${choices.map((title,i)=>`<button data-set="${key}" data-i="${i}" aria-pressed="${i===active}">${title}</button>`).join('')}</div>`;
const badge=t=>`<span class="badge">${t}</span>`;
const legend=(color,label)=>`<i style="--c:${color}"></i><span>${label}</span>`;
const flag=(us)=>`<svg width="32" height="22" viewBox="0 0 32 22" aria-hidden="true">${us?`<path fill="#fff" d="M0 0h32v22H0z"/>${Array.from({length:7},(_,n)=>`<rect x="0" y="${n*44/13}" width="32" height="${22/13}" fill="#b64248"/>`).join('')}<rect width="14" height="12" fill="#2c4a71"/>${Array.from({length:20},(_,n)=>`<circle cx="${2+n%5*2.5}" cy="${2+Math.floor(n/5)*2.6}" r=".65" fill="white"/>`).join('')}`:`<path fill="#ce382d" d="M0 0h32v22H0z"/><path fill="#ffe483" d="m6 3 1 3h3L7.5 8l1 3L6 9l-2.5 2 1-3L2 6h3z"/><g fill="#ffe483">${[[11,2.6],[13.5,5.1],[13.5,8.4],[11,11]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="1"/>`).join('')}</g>`}</svg>`;
const meter=(us,v)=>`<div class="meter"><div class="row"><span class="flaglabel">${flag(us)}${us?'United States':'China'}</span><span class="value"><b>${v}</b> / 103</span></div><div class="bar ${us?'us':'cn'}" aria-hidden="true">${Array.from({length:103},(_,i)=>`<i class="${i<v?'on':''}"></i>`).join('')}</div></div>`;
const flare=`<svg class="flare" width="160" height="150" viewBox="0 0 160 150" aria-hidden="true">${Array.from({length:11},(_,i)=>`<path d="M${10*i} 0v${8+i*6}l66 66h100" fill="none" stroke="#8aeaca" stroke-width="1.3"/>`).join('')}</svg>`;
const historyChart=()=>`<svg viewBox="0 0 540 152" role="img" aria-label="Endpoints only. U.S. export breadth went from 74 to 53. China went from 44 to 66." font-family="inherit" font-size="15" font-weight="600">
<path d="M136 29v110m264-110v110" stroke="#d6e4e7"/><g fill="#4b6675"><text x="136" y="18" text-anchor="middle">2007</text><text x="400" y="18" text-anchor="middle">2023</text></g>
${[[43,106,'#007566','U.S.',74,53],[133,67,'#bf572d','China',44,66]].map(([a,b,c,n,x,y])=>`<g fill="${c}"><path d="M136 ${a}L400 ${b}" stroke="${c}" stroke-width="3"/><circle cx="136" cy="${a}" r="6"/><circle cx="400" cy="${b}" r="6"/><text x="120" y="${a+5}" text-anchor="end">${n}  ${x}</text><text x="416" y="${b+5}">${n}  ${y}</text></g>`).join('')}</svg>`;
function landscape(){
 const [u,c]=facts(), behind=c-u;
 return headline('AI-enabling goods','Who leads in AI-enabling exports?','Compare the breadth of U.S. and Chinese export specializations.',segment('year',['2007','2023'],+(s.year===2023)))+
 `<div class="two"><section class="card chart"><div class="row startline"><h2>Export specializations</h2>${badge('Trade data · '+s.year)}</div>
 ${meter(true,u)}${meter(false,c)}
 <div class="row footnote"><span class="small">Each bar segment represents one of 103 goods.</span><button class="txt" data-act="methods">${icon('info')} How RCA works</button></div></section>
 <section class="hero">${flare}<div class="label">U.S. position in ${s.year}</div><div class="mega">${behind>0?behind+1:-behind}</div><h2>${behind>0?'more goods to lead':'goods ahead of China'}</h2><p>${behind>0?`The U.S. needs ${behind} more to tie and one more to lead, if neither country loses ground and China adds no goods.`:`The U.S. led by ${-behind} goods. By 2023, China held a lead of 13.`}</p>${go(1,'Explore investment options')}</section></div>
 <section class="card history"><div><div class="label">2007 to 2023</div><h2>The lead changed hands</h2><p>U.S. specializations fell by 21 while China gained 22. That’s a 43-good swing in the gap.</p><button data-act="dollar" class="txt">Explore a dollar target</button></div>${historyChart()}</section>`;
}
const slider=(key,label,min,max,v)=>`<div class="slider"><div class="row"><label for="n-${key}">${label}</label><input id="n-${key}" data-key="${key}" type="number" min="${min}" max="${max}" step="1" inputmode="numeric" value="${v}" required></div><input aria-label="${label} slider" type="range" id="r-${key}" data-key="${key}" min="${min}" max="${max}" value="${v}"></div>`;
const baseline=()=>`<div class="row"><h2>Reference path</h2><span class="tag">${s.year} to 2035</span></div>
 ${slider('net','China’s net change',-facts()[1],103-facts()[1],s.net)}
 ${slider('loss','U.S. specializations lost',0,facts()[0],s.loss)}
 ${slider('base','New U.S. entries without support',0,poss(),s.base)}`;
const planControls=()=>`${slider('extra','Additional entries',0,poss()-s.base,s.extra[s.plan])}
 ${slider('saved','Losses prevented',0,s.loss,s.saved[s.plan])}`;
const amountbar=p=>`<span class="marker">${s.funds[p].map((n,i)=>`<i style="background:${colors[i]};flex:${n}"></i>`).join('')}</span>`;
const need=r=>r.need_to_lead===null?'Lead unattainable':r.need_to_lead===0?`Ahead by ${r.total-r.rival}`:r.need_to_lead+' more to lead';
function opportunities(){
 return headline('Portfolio decision','Where would you put $1 billion?','Choose a five-year research strategy. You can adjust both plans in the next step.')+
 `<div class="duo">${plans.map((plan,i)=>`<button data-set="plan" data-i="${i}" class="choice" aria-pressed="${i===s.plan}"><span class="row"><span class="label">Plan ${i?'B':'A'}</span><span class="radio"></span></span>
 <strong>${i?'Protect existing strengths':'Enter new markets'}</strong><span class="desc">${i?'Improve manufacturing processes and train workers to help retain specializations at risk.':'Fund research and prototype testing to help new technologies reach buyers.'}</span>
 ${amountbar(i)}<span class="legend">${names.map((k,j)=>legend(colors[j],money(s.funds[i][j]))).join('')}</span>
 <span class="meta">${s.extra[i]} additional ${s.extra[i]===1?'entry':'entries'}, ${s.saved[i]} ${s.saved[i]===1?'loss':'losses'} prevented</span><span class="small">Assumed outcomes by 2035</span></button>`).join('')}</div>
 <div class="row spaced"><div class="legend">${names.map((k,j)=>legend(colors[j],k)).join('')}</div>${go(2,'Test plan '+(s.plan?'B':'A'))}</div>
 <section class="card spaced"><div class="row"><h2>Which goods would you prioritize?</h2><span class="tag">Selection criteria</span></div>
 <div class="fact"><b>New entries</b><span>Check three years of export history and whether the country could sustain a new specialization.</span></div>
 <div class="fact"><b>Retention</b><span>Look for a weakening export share, prior exits and a process or workforce constraint that research can address.</span></div>
 <div class="fact"><b>Supply exposure</b><span>Consider import reliance, supplier concentration and alternatives.</span></div>
 <p class="small">This workshop uses aggregate counts. Ranking individual goods requires a verified country-by-product dataset.</p></section>`;
}
function impact(){
 const ref=calc(),a=calc(0),b=calc(1),r=s.plan?b:a,extent=Math.max(r.lead_target||103,a.total,b.total);
 return `<div class="row"><h2>2035 comparison</h2>${badge('Scenario')}</div>
 <div class="row result"><div><div class="small">${plans[s.plan]}</div><div class="score">${need(r)}</div></div><div class="big">${r.total}<span class="small"> U.S. goods</span></div></div>
 <div class="row"><b>China ${r.rival}</b><span class="small">${r.lead_target===null?'All 103 goods held':'U.S. target to lead is '+r.lead_target}</span></div>
 <div class="legend">${legend('#007566','Retained')}${legend('#a6ddcd','New')}${legend('#f3ddc9','Shortfall')}</div>
 ${[ref,a,b].map((x,i)=>`<div class="summaryrow ${s.plan===i-1?'active':''}"><div class="row"><label>${['Reference',...plans][i]}</label><span class="small">${x.total} goods · ${need(x)}</span></div><div class="planbar" role="img" aria-label="${x.retained} retained, ${x.new} new, ${need(x)}">${[x.retained,x.new,x.need_to_lead||0].map((v,j)=>v?`<i style="width:${v*99/extent}%;background:${['#007566','#a6ddcd','#f3ddc9'][j]};color:${j===0?'white':'#153141'}">${v/extent>.068?v:''}</i>`:'').join('')}</div></div>`).join('')}
 <p class="small">${r.retained} retained + ${r.new} new in your plan. ${r.need_to_lead===null?'A strict lead is impossible within this basket.':r.total>r.rival?'The U.S. would hold a lead.':r.total===r.rival?'A tie still requires one more good to lead.':`${r.need_to_tie} more would tie China.`}</p>`;
}
function budgetRow(){
 const f=s.funds[s.plan],sum=f.reduce((a,b)=>a+b,0),left=1000-sum;
 return `<div class="row"><b>${money(sum)} allocated</b><b style="color:${left<0?'var(--alert)':'var(--green)'}">${money(Math.abs(left))} ${left<0?'over budget':'left'}</b></div>${left<0?'<p class="warn">Reduce spending to confirm this plan.</p>':''}`;
}
function investment(){
 const p=s.plan;
 return headline('Five-year research portfolio','What would it take to lead?','Adjust the trade assumptions, then choose how to fund your strategy.',segment('plan',plans,p))+
 `<div class="split plans"><section class="card">${baseline()}<div class="line"><h3>${plans[p]} assumptions</h3>${planControls()}</div><div class="small spaced" id="limit" role="status">Avoided losses cannot exceed reference losses. Entries must be new goods.</div></section>
 <section class="card" id="impact" aria-live="polite">${impact()}</section></div>
 <section class="card spaced"><div class="row"><h2>Allocate $1 billion</h2><span class="tag">USD millions</span></div><div class="duo">
 <div class="amt">${s.funds[p].map((n,i)=>`<div class="row"><label class="numberlabel" for="b-${i}">${names[i]}</label><span class="amount">$ <input type="number" id="b-${i}" data-fund="${i}" min="0" max="1000" step="1" inputmode="numeric" value="${n}" required> M</span></div>`).join('')}</div>
 <div><div id="budget" aria-live="polite" class="spaced">${budgetRow()}</div><p class="small">Changing allocations updates your balance only. There is no validated estimate of how many specializations a dollar of funding creates.</p>
 <div class="actions"><button class="txt" data-act="defaults">Restore plan defaults</button><button class="primary" data-page="3" id="confirm" ${budgetOK(p)?'':'disabled'}>Choose a technology test</button></div></div>
 </div></section>`;
}

function eventTitle(){
 return s.event===0?'Will the United States specialize in more AI-enabling export goods than China in 2035?':s.event===1?`Will independent testing confirm 800 Gbps over ${s.reach} km by the end of 2028?`:'Will the selected performance frontier improve by more than 0.10 log units in the target year?';
}
function milestone(){
 return s.tech===0?`Independent test at 800 Gbps over ${s.reach} km`:`Illustrative performance index from 100 to ${s.gain}`;
}
function gainResult(){
 const jump=M.jump({prior:100,current:s.gain,direction:'higher',n_positive:40});
 return `<div class="result"><div class="small">Change in log₁₀ frontier</div><div class="row"><strong class="big">${Math.log10(s.gain/100).toFixed(4)}</strong>${badge(jump?'Jump':'Below threshold')}</div></div><p class="small">The unrounded gain must exceed 0.10. This illustration assumes an eligible indicator with 40 positive listings in the target year.</p>`;
}
function tech(){
 const end=s.reach===10?411:133;
 return headline('Technical milestone','What would justify the next grant?','Explore a technical example independently of the trade calculation.',segment('tech',['Optical link','Frontier jump'],s.tech))+
 `<div class="duo"><section class="card">${s.tech===0?`<div class="row"><h2>Optical transceiver</h2>${badge('Design target')}</div>
 <p>Keep the rate fixed at 800 Gbps. Change how far the signal must travel.</p>
 <div class="graphic"><svg viewBox="0 0 460 185" role="img" aria-label="Illustration of two transceivers connected over ${s.reach} kilometers">
 <defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" stroke="#dce7ea" stroke-width=".8" fill="none"/></pattern></defs><rect width="460" height="185" fill="url(#grid)"/>
 <g font-size="14" fill="#365564" text-anchor="middle"><text x="230" y="32" font-weight="600">800 Gbps</text><path d="M48 98H412" stroke="#adc4ca" stroke-width="3" stroke-dasharray="5 4"/><path d="M48 98H${end}" stroke="#007566" stroke-width="4"/>
 ${[48,end].map((x,i)=>`<g transform="translate(${x},98)"><rect x="-22" y="-21" width="44" height="42" fill="#143947" rx="6"/><rect x="-14" y="-11" width="28" height="17" fill="#6adebb" rx="2"/><path d="M-12 12h12m3 0h9" stroke="white" stroke-width="3"/><text y="-33">${i?'Receive':'Send'}</text></g>`).join('')}
 <path d="M48 145H412" stroke="#9cb2b9"/>${[0,2,4,6,8,10].map(i=>`<path d="M${48+i*36.4} 140v10" stroke="#718b98"/><text x="${48+i*36.4}" y="169">${i} km</text>`).join('')}</g></svg></div>
 <div class="row"><b>Required reach</b>${segment('reach',['2 km','10 km'],+(s.reach===10))}</div>`:
 `<div class="row"><h2>FPGA performance frontier</h2>${badge('Illustration')}</div>
 <p>Suppose the previous logic cell count frontier had an index of 100. What would qualify as a jump?</p>
 ${slider('gain','New frontier index',100,170,s.gain)}<div id="gainResult" aria-live="polite">${gainResult()}</div>
 <div class="chips spaced"><button class="chip" data-act="g125">Try 125</button><button class="chip" data-act="g130">Try 130</button></div>`}
 </section><section class="card"><div class="label">Next funding decision</div><h2 class="spaced">${s.tech?'Did performance genuinely advance?':'Can a third party reproduce the result?'}</h2>
 ${s.tech?`<div class="fact"><b>Measure</b><span>Use the running maximum of the annual 99th percentile for a measure where higher is better.</span></div><div class="fact"><b>Sample</b><span>Require 40 positive observations per eligible year and eight eligible years. Leave missing years unscored.</span></div><div class="fact"><b>Decision</b><span>Verify the metric, sample and year before using a jump in the funding review.</span></div>`:
 `<div class="fact"><b>Milestone</b><span>Publish independent test results for ${s.reach} km at 800 Gbps by December 31, 2028.</span></div>
 <div class="fact"><b>Still needed</b><span>Choose the prototype, fiber type, error tolerance, protocol and independent testing lab.</span></div>
 <div class="fact"><b>Decision</b><span>If the prototype misses its target, compare alternative designs before funding scale-up.</span></div>`}
 <div class="actions"><button class="primary" data-act="useTech">Review this question</button></div></section></div>
 <section class="card spaced"><h2>How the research informs the decision</h2><div class="three spaced">
 <div><h3>Design history</h3><p class="small">Check whether a feature recurs in later designs. A similar feature in another family is a lead for further research.</p></div>
 <div><h3>Knowledge reuse</h3><p class="small">Trace papers and patent families shared across comparable products. Reuse counts cannot establish a dollar cost.</p></div>
 <div><h3>Alternative approaches</h3><p class="small">Search for technologies that perform the same function. Verify power, reliability and test conditions before comparing them.</p></div></div></section>`;
}
function evidence(){
 const nr=s.event===0,op=s.event===1;
 const rules=nr?'Use the same 103 HS 2007 codes and the first agreed release covering 2035. A tie resolves to No. Missing required coverage defers the decision.':op?`Require a public independent report confirming the specific prototype, fiber and error limit at ${s.reach} km by December 31, 2028.`:'Define the metric, direction, eligible years and target calendar year in advance. Use the unrounded base-10 log gain from the previous frontier.';
 const wait=nr?'Freeze the product list and resolution vintage.':op?'Specify the prototype and the full test protocol.':'Confirm the metric, eligible history and year.';
 const armTitles=['Question only','Add historical data','Add research evidence'];
 const details=['Keep the event and resolution criteria identical across all three forecasts. This condition includes no additional study notes.',nr?'Add the dated U.S. and China specialization counts after verifying the basket and historical series.':'Add verified performance history and the number of eligible observations in each year.',nr?'Keep the same trade history. Add reviewed findings on entry, retention and import exposure, including contrary evidence.':'Keep the same historical evidence. Add verified findings about technical feasibility, relevant design families and competing approaches.'];
 return headline('Preseen experiment','What evidence would change your mind?','Compare information given to a forecaster for the same event.')+
 `<div class="split"><section class="card"><label class="label" for="event">Forecast question</label>
 <select id="event"><option value="0" ${nr?'selected':''}>National export breadth · 2035</option><option value="1" ${op?'selected':''}>Optical test · 2028</option><option value="2" ${s.event===2?'selected':''}>Performance jump · Draft</option></select>
 <h2 class="spaced">${eventTitle()}</h2><p class="small">${rules}</p>
 <div class="notice spaced"><b>Draft only.</b> ${wait} No forecast has been submitted.</div>
 <label class="line" style="display:block;font-weight:600" for="memo">What would you check before funding?</label>
 <textarea id="memo" rows="3" maxlength="240" placeholder="For example, require an independent test before the next grant.">${escapeText(s.note)}</textarea><p class="small">Included in your brief. Cleared on reset.</p></section>
 <section class="card"><div class="row"><h2>Forecast inputs</h2><span class="tag">Offline preview</span></div>
 <p class="small">Choose a condition to see what the forecaster would receive.</p><div class="spaced">${segment('arm',['P0','P1','P2'],s.arm)}</div>
 <h3 class="spaced">${armTitles[s.arm]}</h3><p>${details[s.arm]}</p>
 <table class="et spaced"><thead><tr><th>Arm</th><th>Inputs</th><th>Status</th></tr></thead><tbody>${armTitles.map((t,i)=>`<tr><td>P${i}</td><td>${t}</td><td>${i===2?'Needs review':'Not run'}</td></tr>`).join('')}</tbody></table>
 <p class="small">${nr?'Short-term entry estimates cannot predict the national lead in 2035.':op?'A successful test does not guarantee market entry.':'Compare a jump only with the same indicator and forecast horizon.'} Score accuracy after outcomes are known.</p>
 <div class="actions"><button class="primary" data-act="brief">${icon('brief')} View decision brief</button></div></section></div>`;
}
function brief(){
 const ref=calc(),a=calc(0),b=calc(1),list=[ref,a,b],row=(title,key)=>`<tr><td>${title}</td>${list.map(r=>`<td>${r[key]??'Impossible'}</td>`).join('')}</tr>`;
 return `<div class="brief"><div class="kicker">APTO Technology Investment Studio</div><h2 id="modal-title">Investment decision brief</h2>
 <p><b>${plans[s.plan]} · ${money(s.funds[s.plan].reduce((a,b)=>a+b,0))} allocated over five years</b></p>
 <p>In ${s.year}, the U.S. specialized in ${facts()[0]} of 103 AI-enabling export goods and China in ${facts()[1]}. The reference path assumes a net change of ${s.net>0?'+':''}${s.net} for China, ${s.loss} U.S. losses and ${s.base} new U.S. entries.</p>
 <table><thead><tr><th>2035 assumptions</th><th>Reference</th><th>A. Entry</th><th>B. Retention</th></tr></thead><tbody>
 ${row('U.S. retained','retained')}${row('U.S. new','new')}${row('U.S. total','total')}${row('China total','rival')}${row('More to lead','need_to_lead')}</tbody></table>
 <p class="small">Selected allocation in USD millions. ${names.map((v,i)=>v+' '+s.funds[s.plan][i]).join(', ')}. Balance ${money(1000-s.funds[s.plan].reduce((a,b)=>a+b,0))}.</p>
 <h3>Technical check</h3><p>${milestone()}. This is an independent illustration. Its export impact has not been established.</p>
 <h3>Forecast question</h3><p>${eventTitle()} <b>Preseen · Not submitted.</b> P${s.arm} is selected for review.</p>
 <div class="decision"><b>Before the next grant</b><p>${escapeText(s.note)||'Which assumptions need independent evidence before you would approve the next round of funding?'}</p></div>
 <p class="small">Source — APTO research team, Dec 1, 2026, slides 3 and 5–6. Historical counts use export RCA above 1. All future changes and budgets are workshop assumptions. Funding effects are unverified.</p></div>`;
}
function dollarResult(){
 const r=M.cagr(s.usd,s.target,s.years);
 return `<div class="result"><strong class="big">${r===null?'Unavailable':(r*100).toFixed(2)+'%'}</strong><p>${r===null?'Use a positive starting value and a positive duration.':'Annual compound growth to tie. A lead requires exceeding the unrounded rate.'}</p></div>`;
}
function openModal(kind){
 let page='';
 if(kind==='methods')page=`<div class="methods"><h2 id="modal-title">Data &amp; methods</h2><h3>What counts as a specialization?</h3><p>Revealed comparative advantage (RCA) divides a good’s share of a country’s merchandise exports by its share of world merchandise exports. The Studio counts each distinct good with RCA above 1.</p>
 <p>The denominator includes all merchandise. A country may export a product even when its RCA is below 1. The count measures export breadth. It cannot establish domestic production capacity or AI-specific revenue.</p>
 <h3>What the data cover</h3><p>The APTO research team reported two observations for a 103-good basket using six-digit HS 2007 codes. The comparison connects two endpoints. No intervening years are estimated.</p>
 <p class="small">Source — APTO research presentation, December 1, 2026, slides 3 and 5–6. Original country-level counts await local replication. Item rankings and live forecasts are unavailable in this workshop.</p>
 <h3>What the 2035 scenario means</h3><p>Retained goods plus new entries give the U.S. total. A lead requires one more good than China. If China holds all 103, a lead is impossible. Budgets and changes are hypothetical. No data are submitted to Preseen.</p></div>`;
 if(kind==='dollar')page=`<h2 id="modal-title">Growth needed to tie</h2><p class="muted">Illustrative dollar values, separate from reported counts.</p>${slider('usd','U.S. starting exports ($B)',0,500,s.usd)}${slider('target','Comparator’s target ($B)',0,500,s.target)}${slider('years','Years',0,30,s.years)}<div id="rate" aria-live="polite">${dollarResult()}</div>`;
 if(kind==='brief'){
  const ok=budgetOK(0)&&budgetOK(1)&&!$('main input:invalid');
  page=ok?brief()+`<div class="actions">${go(4,'Edit decision','secondary')}<button class="primary" data-act="print">${icon('print')} Print or save PDF</button></div>`:
  `<h2 id="modal-title">Check the investment plans</h2><p>Correct invalid entries and bring both plans within $1 billion before exporting the decision brief.</p><div class="actions">${go(2,'Review allocations')}</div>`;
 }
 if(kind==='reset')page=`<h2 id="modal-title">Reset this session?</h2><p>Clear the note and restore both plans, the 2023 comparison and all starting assumptions.</p><div class="actions"><button class="secondary" data-act="close">Cancel</button><button class="primary" data-act="erase">Reset session</button></div>`;
 $('#sheet').innerHTML=`<div class="toolbar"><span class="label">APTO workshop</span><button aria-label="Close" data-act="close">${icon('close')}</button></div>`+page;
 $('#modal').showModal();$('#modal').scrollTop=0;
}
function render(move=false){
 $$('#tabs button').forEach((b,i)=>{if(i===s.page)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
 $('#main').innerHTML=[landscape,opportunities,investment,tech,evidence][s.page]();
 if(move){$('#main').focus({preventScroll:true});window.scrollTo(0,0);$('#tabs [aria-current]').scrollIntoView({block:'nearest',inline:'nearest'})}
}
function setInput(key,v){
 const p=s.plan;
 if(['saved','extra'].includes(key))s[key][p]=v;else s[key]=v;
 let changed=false;
 for(let i=0;i<2;i++){
  if(s.saved[i]>s.loss){s.saved[i]=s.loss;changed=true}
  if(s.extra[i]>poss()-s.base){s.extra[i]=poss()-s.base;changed=true}
 }
 if($('#impact')){
  for(const t of ['extra','saved'])$$('[data-key="'+t+'"]').forEach(el=>{el.max=t==='extra'?poss()-s.base:s.loss;el.value=s[t][p]});
  $('#impact').innerHTML=impact();
  $('#limit').textContent=changed?'Plan counts were capped at the available losses or unheld goods.':'Avoided losses cannot exceed reference losses. Entries must be new goods.';
 }
 if($('#gainResult'))$('#gainResult').innerHTML=gainResult();
 if($('#rate'))$('#rate').innerHTML=dollarResult();
}
function updateBtn(){
 if($('#confirm'))$('#confirm').disabled=!budgetOK(s.plan)||!!$('main input:invalid');
}
document.addEventListener('input',e=>{
 const t=e.target,k=t.dataset.key;
 if(t.id==='memo'){s.note=t.value;return}
 if(t.id==='event'){s.event=+t.value;render();$('#event').focus({preventScroll:true});return}
 if(!t.matches('input'))return;
 if(!t.validity.valid){updateBtn();if(t.dataset.fund!==undefined)$('#budget').innerHTML='<p class="warn">Enter a whole amount from 0 to 1,000.</p>';return}
 if(k){$$('input[data-key="'+k+'"]').forEach(el=>{if(el!==t)el.value=t.value});setInput(k,+t.value)}
 if(t.dataset.fund!==undefined){s.funds[s.plan][+t.dataset.fund]=+t.value;$('#budget').innerHTML=budgetRow()}
 updateBtn();
});
document.addEventListener('change',e=>{
 const t=e.target;
 if(t.matches('input')&&!t.validity.valid){
  const k=t.dataset.key;
  t.value=k?(Array.isArray(s[k])?s[k][s.plan]:s[k]):s.funds[s.plan][+t.dataset.fund];
  if($('#budget'))$('#budget').innerHTML=budgetRow();
  updateBtn();$('#announce').textContent='Invalid value. Restored last valid amount.';
 }
});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 const {page,set,i,act}=b.dataset;
 if(page!==undefined){$('#modal').close();s.page=+page;render(true);return}
 if(set){
  if(set==='year'){const val=+i===1?2023:2007;if(s.year===val)return;s.year=val;s.net=Math.min(s.net,103-facts()[1]);s.net=Math.max(s.net,-facts()[1]);s.loss=Math.min(s.loss,facts()[0]);s.base=Math.min(s.base,poss());setInput('base',s.base)}
  else if(set==='reach'){s.reach=+i===0?2:10;s.event=1}
  else {s[set]=+i;if(set==='tech')s.event=s.tech===0?1:2}
  render();$('[data-set="'+set+'"][data-i="'+i+'"]')?.focus({preventScroll:true});return;
 }
 if(['methods','dollar','brief','reset'].includes(act))openModal(act);
 if(act==='close')$('#modal').close();
 if(act==='erase'){$('#modal').close();s=fresh();$('#sheet').replaceChildren();$('#print').replaceChildren();render(true);$('#announce').textContent='New session started.'}
 if(act==='print'){$('#print').innerHTML=brief();$('#modal').close();window.print()}
 if(act==='defaults'){const d=fresh();s.funds[s.plan]=d.funds[s.plan];s.extra[s.plan]=Math.min(d.extra[s.plan],poss()-s.base);s.saved[s.plan]=Math.min(s.loss,d.saved[s.plan]);render()}
 if(act==='g125'||act==='g130'){s.gain=Number(act.slice(1));render()}
 if(act==='useTech'){s.event=s.tech===0?1:2;s.page=4;render(true)}
});
window.addEventListener('beforeprint',()=>{$('#print').innerHTML=budgetOK(0)&&budgetOK(1)&&!$('main input:invalid')?brief():'Correct the budget and input values to print this brief.'});
window.addEventListener('afterprint',()=>$('#print').replaceChildren());
$('#modal').addEventListener('click',e=>{if(e.target===$('#modal'))$('#modal').close()});
$$('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));
$('#tabs').innerHTML=routes.map((r,i)=>`<button data-page="${i}">${icon(['chart','grid','tune','chip','book'][i])}${r}</button>`).join('');
render();
})();

