"use strict";
// Évaluation (v1.09): live load capacity factor F along the bridge, CSA S6
// Section 14 (quickerbridge/evaluation.py). Opened from the Résistance tab, it
// uses the same girders, the same settings (a, L, ω2, end panels) and the
// effects of the analysis. The resistance adjustment factor U comes from
// Table 14.10 for the failure mode of each station, or is imposed here.
Object.assign(words.fr,{evTitle:'Évaluation · facteur F',evOpen:'Évaluation',evOpenHint:'Facteur F le long du pont, chapitre 14',evNeedBoth:'F compare la surcharge à ce qui reste après les charges permanentes : analysez « permanentes + surcharge ».',evNone:'La surcharge n’a pas d’effet ici.',evMoment:'Moment',evShear:'Cisaillement',evBoth:'Moment et cisaillement',evAuto:'Tableau 14.10',evManual:'Imposé',evU:'Facteur U',evLowest:'F minimal'});
Object.assign(words.en,{evTitle:'Evaluation · factor F',evOpen:'Evaluation',evOpenHint:'Factor F along the bridge, Section 14',evNeedBoth:'F compares the live load with what the permanent loads leave: analyse “permanent + live”.',evNone:'The live load has no effect here.',evMoment:'Moment',evShear:'Shear',evBoth:'Moment and shear',evAuto:'Table 14.10',evManual:'Imposed',evU:'Factor U',evLowest:'Lowest F'});

const EV_CHECKS=[['M','evMoment','M',RES_COLORS.M],['V','evShear','V',RES_COLORS.V],['MV','evBoth','V-M','#7a5bb5']];
// Rows of Table 14.10 that this module can meet; "other" is the U = 1 of 14.14.2.
const EV_TABLE=()=>[
 ['plastic',rT('Moment plastique (classes 1 et 2)','Plastic moment (classes 1 and 2)'),'M'],
 ['yield',rT('Moment élastique (classe 3)','Yield moment (class 3)'),'M'],
 ['ltb_inelastic',rT('Déversement inélastique','Inelastic lateral torsional buckling'),'M'],
 ['ltb_elastic',rT('Déversement élastique','Elastic lateral torsional buckling'),'M'],
 ['composite',rT('Dalle sur poutre d’acier, flexion','Slab on steel girder, bending'),'M'],
 ['shear_stocky',rT('Cisaillement, âme trapue','Shear, stocky web'),'V'],
 ['shear_tension',rT('Cisaillement, champ de tension','Shear, tension field'),'V'],
 ['other',rT('Absent du tableau : âme élancée en flexion, ou en cisaillement sans champ de tension','Not in the table: slender web in bending, or in shear without a tension field'),'MV']];
const evRowOf=category=>category==='slender'||category==='shear_slender'?'other':category;
// F is cut, never rounded up: 0.996 is not 1.00.
const evF=v=>v==null?'—':fmt(Math.floor(v*100+1e-9)/100,2);
const evState=v=>v==null?'':v>=1?'ok':'ng';
let evAll={key:null,data:null,promise:null,error:null},evIndex=null,evTimer=0,evObserver=null;

function evOpenNow(){return !!$('#ev-dialog')?.open;}
function evPayload(){const r=resSettings();return {...resPayload(),u_moment:r.u_moment,u_shear:r.u_shear};}
function evKey(){return `${jobId}|${JSON.stringify(evPayload())}|${JSON.stringify(model.sections.map(s=>s.composite||null))}`;}
function evUsable(){return resUsable()&&model.load_mode==='both';}
function evReady(){return model&&evAll.key===evKey()&&evAll.data?evAll.data:null;}
function evLoad(){
 if(!evUsable())return Promise.resolve(null);
 const key=evKey();if(evAll.key===key&&evAll.promise)return evAll.promise;
 evAll={key,data:null,promise:null,error:null};
 evAll.promise=solver.request('evaluation',{job:jobId,settings:evPayload(),composites:resComposites()}).then(d=>{if(evAll.key===key)evAll.data=d;return d;}).catch(e=>{
  // Result replaced by a newer analysis still running: its display asks again.
  if(/KeyError/.test(String(e?.message||e))){if(evAll.key===key)evAll.key=null;return null;}
  console.error(e);if(evAll.key===key)evAll.error=String(e?.message||e);return null;});
 return evAll.promise;
}
function evRefresh(delay=150){
 clearTimeout(evTimer);if(!model||!(inputPanel==='resistance'||evOpenNow()))return;
 evDraw();if(!evUsable()||evReady())return;
 evTimer=setTimeout(()=>evLoad().then(evDraw),delay);
}
function evDraw(){const box=$('#ev-kpis');if(box)box.innerHTML=evKpis();if(evOpenNow())evRender();}
// Lowest F of the three checks, the one that rates the bridge.
function evLowest(d){return EV_CHECKS.map(([k,,name])=>d.summary[k]?{k,name,...d.summary[k]}:null).filter(Boolean).sort((a,b)=>a.F-b.F)[0]||null;}
// Why there is nothing to show, or ''.
function evMessage(){
 if(!result)return t('resNeedAnalysis');
 if(result.kind==='thermal')return t('resThermal');
 if(!resGirders().length)return t('resNoGirder');
 if(model.load_mode!=='both')return t('evNeedBoth');
 if(evAll.key===evKey()&&evAll.error)return `${t('resError')} · ${esc(evAll.error)}`;
 return evReady()?'':t('resComputing');
}
// --- Résistance tab ------------------------------------------------------------------
function evKpis(){
 const message=evMessage();if(message)return `<p class="help">${message}</p>`;
 const d=evReady();
 return `<div class="rs-list">${EV_CHECKS.map(([k,,name])=>{const s=d.summary[k];return s?`<button type="button" class="rs-row ${evState(s.F)}" data-ev-open="${s.index}"><b>${name}</b><span class="rs-bar ev-bar"><i style="width:${Math.max(0,Math.min(100,s.F*50)).toFixed(1)}%"></i></span><strong>F ${evF(s.F)}</strong><small>x = ${fmt(s.x,2)} m</small></button>`:'';}).join('')}</div>`;
}
function evPanel(){
 return `<section class="rs-panel" aria-label="${esc(t('evOpen'))}"><div class="res-sum-head"><b>${t('evLowest')}</b><small>S6 · 14.15</small></div><div id="ev-kpis">${evKpis()}</div>
 <button type="button" id="ev-open" class="res-note-open"><svg class="res-note-icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M2.5 14.5a7.5 7.5 0 0 1 15 0M10 14.5l4-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="10" cy="14.5" r="1.4" fill="currentColor"/></svg><span><b>${t('evOpen')} ↗</b><small>${t('evOpenHint')}</small></span></button></section>`;
}
// --- window -----------------------------------------------------------------------------
function evOpen(index=null){
 if(!result||result.kind==='thermal'){$('#status').textContent=t(result?'resThermal':'resNeedAnalysis');return;}
 let dlg=$('#ev-dialog');
 if(!dlg){dlg=document.createElement('dialog');dlg.id='ev-dialog';dlg.className='section-dialog res-dialog ev-dialog';document.body.append(dlg);dlg.addEventListener('qb-resize',evDiagrams);}
 evIndex=index;evShell();qbFloat(dlg);dlg.querySelector('.rn-top').focus({preventScroll:true});
 evRender();if(evUsable()&&!evReady())evLoad().then(evDraw);
}
function evShell(){
 const dlg=$('#ev-dialog');
 dlg.innerHTML=`<div class="rn-top" tabindex="-1"><div class="sp-head"><div><b>${t('evTitle')}</b><small id="ev-sub"></small></div><button type="button" class="icon-button sp-close" data-ev-close title="${esc(t('spClose'))}" aria-label="${esc(t('spClose'))}">×</button></div>
 <div class="rn-bar"><div class="st-station-row rn-station"><button type="button" class="icon-button" data-ev-step="-1" title="${esc(t('resPrev'))}" aria-label="${esc(t('resPrev'))}">‹</button><label><span>${t('resStation')}</span><input id="ev-x" type="number" min="0" step="any" aria-label="${esc(t('resStation'))}"></label><button type="button" class="icon-button" data-ev-step="1" title="${esc(t('resNext'))}" aria-label="${esc(t('resNext'))}">›</button></div><div class="rn-chips" id="ev-chips"></div><p class="rn-verdict" id="ev-verdict" aria-live="polite"></p></div></div>
 <div class="ev-main"><p class="note" id="ev-message" hidden></p><div id="ev-body"><section class="rn-graphs"><header><h3>${rT('Facteur F le long du pont','Factor F along the bridge')}</h3><ul class="rp-legend"><li><i class="k-one"></i>F = 1</li><li><i class="k-over"></i>${rT('F &lt; 1 : surcharge d’évaluation non reprise','F &lt; 1: evaluation load not carried')}</li></ul></header><div class="res-diagrams" id="ev-diagrams"></div><p class="rp-help">${t('resDiagHelp')}</p></section>
 <div class="ev-cols"><section class="rn-card"><header><h4>${rT('Facteur d’ajustement de la résistance U','Resistance adjustment factor U')}</h4><span>14.14.2</span></header><div id="ev-u"></div><div class="rn-scroll" id="ev-table"></div></section><div id="ev-detail"></div></div>
 <section class="rn-card"><header><h4>${rT('À savoir','Notes')}</h4></header><ul class="ev-notes" id="ev-notes"></ul></section></div></div>`;
 qbEnhance(dlg);evUInputs();
 if(window.ResizeObserver){evObserver?.disconnect();let w=0;evObserver=new ResizeObserver(()=>{const b=$('#ev-diagrams');if(b&&b.clientWidth&&b.clientWidth!==w){w=b.clientWidth;evDiagrams();}});evObserver.observe($('#ev-diagrams'));}
}
function evRender(){
 const message=evMessage(),d=evReady(),note=$('#ev-message');
 note.hidden=!message;note.innerHTML=message;$('#ev-body').hidden=!d;
 $('#ev-sub').textContent=evLoadName();
 if(!d){$('#ev-chips').innerHTML=$('#ev-verdict').innerHTML='';return;}
 const low=evLowest(d);if(evIndex===null)evIndex=low?.index??0;evIndex=Math.max(0,Math.min(result.x.length-1,evIndex));
 const x=$('#ev-x');x.dataset.max=x.max=result.x.at(-1);if(document.activeElement!==x){x.value=qbFmtInput(Number(result.x[evIndex].toFixed(3)));qbCheck(x);}
 $('#ev-chips').innerHTML=EV_CHECKS.map(([k,,name])=>{const v=d.rows[k][evIndex],s=d.summary[k];return s?`<button type="button" class="rn-chip ${evState(v?.F)}" data-ev-open="${s.index}" title="${esc(rT(`Minimum du pont : ${evF(s.F)} à x = ${fmt(s.x,2)} m`,`Lowest of the bridge: ${evF(s.F)} at x = ${fmt(s.x,2)} m`))}"><b>${name}</b><strong>F ${evF(v?.F)}</strong><small>${s.index===evIndex?'minimum':`min ${evF(s.F)}`}</small></button>`:'';}).join('');
 $('#ev-verdict').innerHTML=low?`<i class="${evState(low.F)}"></i><span>${low.F>=1?rT(`F minimal ${evF(low.F)} (${low.name}, x = ${fmt(low.x,2)} m) : les poutres reprennent cette surcharge en flexion et en cisaillement.`,`Lowest F ${evF(low.F)} (${low.name}, x = ${fmt(low.x,2)} m): the girders carry this live load in bending and shear.`):low.F>0?rT(`F minimal ${evF(low.F)} (${low.name}, x = ${fmt(low.x,2)} m) : les poutres reprennent ${fmt(Math.floor(low.F*100),0)} % de cette surcharge.`,`Lowest F ${evF(low.F)} (${low.name}, x = ${fmt(low.x,2)} m): the girders carry ${fmt(Math.floor(low.F*100),0)}% of this live load.`):rT(`Les charges permanentes dépassent déjà la résistance (${low.name}, x = ${fmt(low.x,2)} m).`,`The permanent loads already exceed the resistance (${low.name}, x = ${fmt(low.x,2)} m).`)}</span>`:'';
 evDiagrams();evTable(d);evDetail(d);evNotes(d);resTexDraw($('#ev-dialog'));
}
function evLoadName(){return `CSA S6 · 14.15 · ${vehicleName()} · α_L = ${fmt(model.live.factor??1,2)}`.replace('α_L','αL');}
// --- diagrams ------------------------------------------------------------------------------
// Scale: the lowest values matter; F goes to infinity where the live effect vanishes.
function evTop(d,k){const low=d.summary[k].F,high=Math.max(...d.rows[k].filter(Boolean).map(v=>v.F));return Math.max(1.5,Math.min(high*1.05,Math.max(2,low*2.5)));}
function evPlot(d,k,color,W,H){
 const xs=result.x,total=xs.at(-1),{L,R}=resBox(W),top=16,bot=H-30,hi=evTop(d,k),lo=Math.min(0,d.summary[k].F*1.1);
 const X=x=>L+x/total*(R-L),Y=v=>bot-(Math.max(lo,Math.min(3*hi,v))-lo)/(hi-lo)*(bot-top),P=(x,y)=>`${x.toFixed(1)},${y.toFixed(1)}`,id=`ev-clip-${k}`,frame=`<clipPath id="${id}-f"><rect x="${L-3}" y="${top-8}" width="${R-L+6}" height="${bot-top+9}"/></clipPath>`;
 const step=resNice((hi-lo)/4),digits=step<.1?2:step<1?1:0;let g='';
 for(let n=Math.ceil(lo/step);n*step<=hi+1e-9;n++)g+=`<line x1="${L}" x2="${R}" y1="${Y(n*step).toFixed(1)}" y2="${Y(n*step).toFixed(1)}" class="rp-grid"/><text x="${L-8}" y="${(Y(n*step)+4).toFixed(1)}" text-anchor="end" class="rp-tick">${fmt(n*step,digits)}</text>`;
 result.reactions.forEach(s=>{g+=`<line x1="${X(s.x).toFixed(1)}" x2="${X(s.x).toFixed(1)}" y1="${top-6}" y2="${bot}" class="rp-support"/><path class="rp-pin" d="M${P(X(s.x),bot)}l-5,8h10Z"/>`;});
 // Runs of stations where F exists.
 const runs=[];let run=[];d.rows[k].forEach((v,i)=>{if(v)run.push([X(xs[i]),Y(v.F)]);else if(run.length){runs.push(run);run=[];}});if(run.length)runs.push(run);
 const lines=runs.map(r=>`M${r.map(p=>P(...p)).join('L')}`).join(''),one=Y(1);
 // Where the live load does little, the curve leaves through the top.
 g+=`${frame}<path clip-path="url(#${id}-f)" d="${runs.map(r=>`M${P(r[0][0],bot)}L${r.map(p=>P(...p)).join('L')}L${P(r.at(-1)[0],bot)}Z`).join('')}" fill="${color}" fill-opacity=".1"/>`;
 if(d.summary[k].F<1)g+=`<clipPath id="${id}"><rect x="${L}" y="${one.toFixed(1)}" width="${R-L}" height="${Math.max(0,bot-one).toFixed(1)}"/></clipPath><path class="res-over" clip-path="url(#${id})" d="${runs.map(r=>`M${P(r[0][0],one)}L${r.map(p=>P(...p)).join('L')}L${P(r.at(-1)[0],one)}Z`).join('')}"/>`;
 g+=`<path clip-path="url(#${id}-f)" d="${lines}" class="rp-eff" stroke="${color}"/><line x1="${L}" x2="${R}" y1="${one.toFixed(1)}" y2="${one.toFixed(1)}" class="ev-one"/>`;
 let last=-1e9;result.reactions.forEach((s,i)=>{const n=result.reactions.length-1,text=fmt(s.x,1),w=text.length*6.4,x=X(s.x),left=i===0?x:i===n?x-w:x-w/2;if(left<last+6||(i<n&&x+w/2>R-w-6))return;last=left+w;g+=`<text x="${x.toFixed(1)}" y="${H-6}" text-anchor="${i===0?'start':i===n?'end':'middle'}" class="rp-tick">${text}</text>`;});
 const cx=X(xs[evIndex]),here=d.rows[k][evIndex];
 g+=`<line x1="${cx.toFixed(1)}" x2="${cx.toFixed(1)}" y1="${top-10}" y2="${bot}" class="rp-cursor"/>`;
 const s=d.summary[k],sx=X(s.x),sy=Y(s.F),label=(x,y,text,cls)=>`<text x="${Math.max(L+40,Math.min(R-40,x)).toFixed(1)}" y="${y.toFixed(1)}" text-anchor="middle" class="${cls}">${text}</text>`;
 g+=`<circle class="res-dot ${evState(s.F)}" cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="4"/>${label(sx,sy+18<bot-2?sy+18:sy-10,`min ${evF(s.F)}`,`res-label ${evState(s.F)}`)}`;
 if(here&&evIndex!==s.index){const y=Math.max(top,Y(here.F));g+=`<circle cx="${cx.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="${color}" class="rp-ring"/>${label(cx,y-10<top?y+18:y-10,evF(here.F),'rp-value')}`;}
 return g+`<line class="rp-hover" y1="${top-10}" y2="${bot}" visibility="hidden"/>`;
}
function evDiagrams(){
 const box=$('#ev-diagrams'),d=evReady();if(!box||!d||!evOpenNow())return;
 const W=Math.max(300,Math.round((box.clientWidth||900)-(matchMedia('(max-width:820px)').matches?4:124)));
 box.innerHTML=EV_CHECKS.filter(([k])=>d.summary[k]).map(([k,label,,color])=>{const s=d.summary[k],H=k==='MV'?130:180;return `<div class="rp-row"><div class="rp-label"><span><i style="background:${color}"></i>${t(label)}</span><strong class="${evState(s.F)}">F ${evF(s.F)}</strong><small>min <br>x = ${fmt(s.x,2)} m</small></div><svg class="ev-plot" data-key="${k}" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" tabindex="0" role="slider" aria-label="F · ${esc(t(label))} · ${esc(t('resStation'))}" aria-valuemin="0" aria-valuemax="${result.x.length-1}" aria-valuenow="${evIndex}" aria-valuetext="x = ${fmt(result.x[evIndex],2)} m, F = ${evF(d.rows[k][evIndex]?.F)}">${evPlot(d,k,color,W,H)}</svg></div>`;}).join('');
}
function evTip(svg,e){
 let tip=$('#ev-tip');const d=evReady();
 if(!svg||!d){if(tip)tip.hidden=true;$$('#ev-dialog .rp-hover').forEach(l=>l.setAttribute('visibility','hidden'));return;}
 const i=resHoverIndex(svg,e);if(!tip){tip=document.createElement('div');tip.id='ev-tip';tip.className='res-tip';tip.setAttribute('aria-hidden','true');$('#ev-dialog').append(tip);}
 $$('#ev-dialog svg.ev-plot').forEach(s=>{const {L,R}=resBox(s.viewBox.baseVal.width),l=s.querySelector('.rp-hover'),x=L+result.x[i]/result.x.at(-1)*(R-L);l.setAttribute('x1',x);l.setAttribute('x2',x);l.setAttribute('visibility','visible');});
 tip.innerHTML=`<b>x = ${fmt(result.x[i],2)} m</b><table>${EV_CHECKS.filter(([k])=>d.summary[k]).map(([k,,name])=>{const v=d.rows[k][i];return `<tr><th>${name}</th><td class="${evState(v?.F)}">F ${evF(v?.F)}</td><td>${v?.U?`U ${f2(v.U)}`:''}</td></tr>`;}).join('')}</table>`;
 tip.hidden=false;const w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left='0px';tip.style.top='0px';const o=tip.getBoundingClientRect();
 tip.style.left=`${(e.clientX+16+w>innerWidth?e.clientX-w-16:e.clientX+16)-o.left}px`;tip.style.top=`${Math.max(6,Math.min(innerHeight-h-6,e.clientY-h-12))-o.top}px`;
}
function evGo(i){const j=Math.max(0,Math.min(result.x.length-1,i));if(j===evIndex)return;evIndex=j;evRender();}
// --- U ------------------------------------------------------------------------------------------
const EV_U=[['M','u_moment','evMoment'],['V','u_shear','evShear']];
function evUInputs(){
 const box=$('#ev-u');if(!box)return;const r=resSettings();
 box.innerHTML=EV_U.map(([k,path,label])=>`<div class="ev-u-row"><b>${t(label)}</b><div class="segmented small" role="group" aria-label="${esc(`${t('evU')} · ${t(label)}`)}">${[[false,'evAuto'],[true,'evManual']].map(([on,l])=>`<button type="button" data-ev-mode="${path}" data-on="${on}" class="${(r[path]!=null)===on?'active':''}" aria-pressed="${(r[path]!=null)===on}">${t(l)}</button>`).join('')}</div>${r[path]!=null?`<input type="number" step="any" min="0.01" max="2" data-path="resistance.${path}" data-scale="1" value="${r[path]}" aria-label="${esc(`${t('evU')} · ${t(label)}`)}">`:`<output id="ev-auto-${k}"></output>`}</div>`).join('');
 qbEnhance(box);
}
function evSetU(path,value){resSettings()[path]=value;updateProjectState();evUInputs();evRefresh(0);}
// Table 14.10, the row in force at the station marked; a click imposes a value.
function evTable(d){
 EV_U.forEach(([k])=>{const out=$(`#ev-auto-${k}`),v=d.rows[k][evIndex];if(out)out.textContent=v?`U = ${f2(v.U)} ${rT('à cette station','at this station')}`:'';});
 const used={};['M','V'].forEach(k=>{const v=d.rows[k][evIndex];if(v)used[evRowOf(v.category)]=(used[evRowOf(v.category)]||[]).concat(k);});
 $('#ev-table').innerHTML=`<table class="ev-table"><thead><tr><th>${rT('Tableau 14.10','Table 14.10')}</th><th>U</th><th></th></tr></thead><tbody>${EV_TABLE().map(([key,name,where])=>`<tr class="${used[key]?'on':''}"><td>${name}${used[key]?` <em>${used[key].join(', ')} ${rT('ici','here')}</em>`:''}</td><td>${f2(d.table[key])}</td><td>${[...where].map(k=>`<button type="button" class="text-button" data-ev-impose="${k}" data-value="${d.table[key]}" title="${esc(rT('Imposer cette valeur sur tout le pont','Impose this value on the whole bridge'))}">${rT('imposer','impose')}${where.length>1?` ${k}`:''}</button>`).join(' ')}</td></tr>`).join('')}</tbody></table>`;
}
// --- station: the terms of F -----------------------------------------------------------------------
function evDetail(d){
 const card=(k,label,unit)=>{
  const v=d.rows[k][evIndex],head=`<header><h4>${t(label)}</h4><span>14.15.2.1</span>${v?`<span class="res-tag ${evState(v.F)}">F ${evF(v.F)}</span>`:''}</header>`;
  if(!v)return `<section class="rn-card">${head}<p class="rn-foot">${t(result&&resReady()?.rows.Vr[evIndex]==null&&resReady()?'resNoSteelHere':'evNone')}</p></section>`;
  const side=k==='M'?(v.sign>0?'^+':'^-'):'',r=`${k}_r${side}`,cap=v.U*v.R,row=(s,l,n)=>`<tr><th>${s}</th><td>${l}</td><td>${fmt(n,Math.abs(n)<100?1:0)}</td><td>${unit}</td></tr>`;
  const variable=k==='M'&&v.category==='slender';
  return `<section class="rn-card">${head}<table class="ev-terms"><tbody>${row(rTexIn(r),k==='M'?(v.sign>0?rT('résistance, moment positif','resistance, positive moment'):rT('résistance, moment négatif','resistance, negative moment')):rT('résistance au cisaillement','shear resistance'),v.R)}
  <tr><th>U</th><td>${resSettings()[k==='M'?'u_moment':'u_shear']!=null?rT('imposé','imposed'):v.category==='slender'?rT('âme élancée, absente du tableau 14.10','slender web, not in Table 14.10'):v.category==='shear_slender'?rT('âme élancée sans champ de tension, absente du tableau','slender web without a tension field, not in the table'):EV_TABLE().find(([key])=>key===v.category)[1]}</td><td>${f2(v.U)}</td><td></td></tr>
  ${row('D',v.D<0?rT('charges permanentes pondérées, favorables ici','factored permanent loads, relieving here'):rT('charges permanentes pondérées','factored permanent loads'),v.D)}${row('L',rT('surcharge pondérée, impact et fraction compris','factored live load, impact and fraction included'),v.L)}</tbody></table>
  <div class="ev-eq">${rTex(rEq('F',`\\frac{U ${r}-D}{L}`,`\\frac{${rn(v.U,2)}\\times${rn(v.R,1)}-${v.D<0?`(${rn(v.D,1)})`:rn(v.D,1)}}{${rn(v.L,1)}}`,rn(Math.floor(v.F*1000+1e-9)/1000,3)))}</div>${variable?`<p class="rn-foot">${rT(`Âme élancée : F<sub>rd</sub> (10.10.4.4) dépend du moment. M<sub>r</sub> est calculé pour le moment D + F·L = ${f0(cap)} kN·m.`,`Slender web: F<sub>rd</sub> (10.10.4.4) depends on the moment. M<sub>r</sub> is computed for the moment D + F·L = ${f0(cap)} kN·m.`)}</p>`:''}</section>`;
 };
 $('#ev-detail').innerHTML=card('M','evMoment','kN·m')+card('V','evShear','kN')+`<button type="button" class="text-button" id="ev-sheet">${rT('Voir la note de résistance à cette station ↗','Open the resistance sheet at this station ↗')}</button>`;
}
function evNotes(d){
 const own=model.self_weight,dead=[...new Set([...(own?.apply?[own]:[]),...model.dead].map(x=>fmt(x.factor??1,2)))].join(' / '),notes=[
  rT(`Charges : ${esc(vehicleName())}, α<sub>L</sub> = ${fmt(model.live.factor??1,2)}, α<sub>D</sub> saisis ${dead||'—'}. Ces facteurs viennent de l’onglet Charges : choisissez-les selon l’indice β (tableaux 14.5 à 14.8).`,`Loads: ${esc(vehicleName())}, α<sub>L</sub> = ${fmt(model.live.factor??1,2)}, α<sub>D</sub> entered ${dead||'—'}. These factors come from the Loads tab: choose them from the reliability index β (Tables 14.5 to 14.8).`),
  rT('U vaut pour un élément sans défaut ni détérioration visible (14.14.2). Sinon, réduisez les épaisseurs et choisissez U vous-même.','U applies to a component without visible defect or deterioration (14.14.2). Otherwise reduce the thicknesses and choose U yourself.'),
  d.summary.MV?rT('Moment et cisaillement combinés : F tel que 0,727 M/(U M<sub>r</sub>) + 0,455 V/(U V<sub>r</sub>) = 1, par itération (10.10.5.2, 14.15.4). M et V des enveloppes sont supposés simultanés, ce qui est prudent.','Combined moment and shear: F such that 0.727 M/(U M<sub>r</sub>) + 0.455 V/(U V<sub>r</sub>) = 1, by iteration (10.10.5.2, 14.15.4). M and V of the envelopes are assumed concurrent, on the safe side.'):'',
  d.relieving.length?rT('À certaines stations où F < 1, les charges permanentes soulagent la surcharge : refaites le calcul avec le α<sub>D</sub> minimal.','At some stations where F < 1, the permanent loads relieve the live load: run the analysis again with the smallest α<sub>D</sub>.'):'',
  rT('Non couvert : rivets (U = 1,81), boulons (1,20), soudures (1,32), section nette (1,18), affichage des limites de charge (14.17).','Not covered: rivets (U = 1.81), bolts (1.20), welds (1.32), net section (1.18), load posting (14.17).')];
 $('#ev-notes').innerHTML=notes.filter(Boolean).map(n=>`<li>${n}</li>`).join('');
}
// --- events ------------------------------------------------------------------------------------------
document.addEventListener('click',e=>{
 if(!model||!e.target.closest)return;const at=s=>e.target.closest(s);let b;
 if(at('#ev-open')){evOpen();return;}
 if(b=at('[data-ev-open]')){const i=Number(b.dataset.evOpen);if(evOpenNow())evGo(i);else evOpen(i);return;}
 if(!at('#ev-dialog'))return;
 if(at('[data-ev-close]')){$('#ev-dialog').close();return;}
 if(at('#ev-sheet')){resOpenNote(evIndex);return;}
 if(b=at('[data-ev-step]')){evGo(evIndex+Number(b.dataset.evStep));return;}
 if(b=at('[data-ev-impose]')){evSetU(b.dataset.evImpose==='M'?'u_moment':'u_shear',Number(b.dataset.value));return;}
 // Imposed: starts from the value in force at the station.
 if(b=at('[data-ev-mode]')){const path=b.dataset.evMode,on=b.dataset.on==='true';if((resSettings()[path]!=null)!==on)evSetU(path,on?evReady()?.rows[path==='u_moment'?'M':'V'][evIndex]?.U??1:null);}
});
document.addEventListener('change',e=>{if(model&&e.target.id==='ev-x'&&e.target.validity.valid&&e.target.value!==''){evGo(nearest(numValue(e.target)));e.target.blur();}});
document.addEventListener('pointerdown',e=>{const svg=e.target.closest?.('svg.ev-plot');if(!svg)return;svg.focus({preventScroll:true});evGo(resHoverIndex(svg,e));});
document.addEventListener('pointermove',e=>{const svg=e.target.closest?.('svg.ev-plot');if(svg&&e.buttons===1)evGo(resHoverIndex(svg,e));if(svg||($('#ev-tip')&&!$('#ev-tip').hidden))evTip(e.pointerType==='touch'?null:svg,e);});
document.addEventListener('keydown',e=>{const svg=e.target.closest?.('svg.ev-plot'),step=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!svg||!step)return;e.preventDefault();const k=svg.dataset.key;evGo(evIndex+step);$(`#ev-diagrams svg[data-key="${k}"]`)?.focus({preventScroll:true});});
qbOn('inputs',()=>{if(evOpenNow()&&!document.activeElement?.closest?.('#ev-u'))evUInputs();evRefresh(0);});
qbOn('results',()=>evRefresh(0));
qbOn('resistance',()=>evRefresh(300));
qbOn('language',()=>{if(evOpenNow()){evShell();evRender();}});
qbOn('project-opening',()=>{evAll={key:null,data:null,promise:null,error:null};$('#ev-dialog')?.close();});
