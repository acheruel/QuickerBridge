"use strict";
// Résistance tab and calculation sheet: factored resistance of the steel
// girders, CSA S6-25 Section 10, at every station of the analysis
// (quickerbridge/resistance.py). Display only: the effects are those of the
// analysis (permanent loads, live load or both, chosen in the sheet). Each
// girder section (I-girder or web plate with four angles) resists as a
// composite girder or as the girder alone.
// v1.07: the sheet has four parts that fold: geometry and properties, effects,
// resistance, formulas and assumptions. The settings a, L, ω2, end panel and
// girder type live in the sheet; the tab keeps the summary. A row of the sheet
// opens on its formula, the numbers put in it and the reason of the choice
// (LaTeX drawn by KaTeX, dist/vendor/katex). Every table can be copied.
Object.assign(words.fr,{resistanceTab:'Résistance',resSheet:'Note de calcul',resSheetHint:'Paramètres, détail des calculs, formulaire',resNoGirder:'Aucune poutre en acier à vérifier : la résistance est calculée pour les sections « Poutre en I » et « Âme + 4 cornières » (onglet Sections).',resTypeComposite:'Mixte',resTypeSteel:'Acier seul',resDefineSlab:'Définir la dalle ↗',resTypesHelp:'Mixte : avec la dalle des « Propriétés de section » (connecteurs). Acier seul : sans connecteurs, ou pendant la construction.',resStiffened:'Raidisseurs transversaux',resSpacing:'Espacement a (mm)',resUnbraced:'Longueur non retenue L (mm)',resFoot:'S6-25, chapitre 10. Efforts de l’analyse, avec les facteurs de charge saisis (onglet Charges).',resLoadMode:'Cas analysé : {mode}. Pour la vérification ÉLUL, analysez « permanentes + surcharge ».',resComputing:'Calcul…',resNeedAnalysis:'Résultats disponibles après l’analyse.',resThermal:'Pas de résistance pour une déformation imposée.',resError:'Calcul impossible',resSummary:'Rapports D/C maximaux',resAt:'x = {x} m',resOk:'OK',resNg:'NG',resStation:'Station x (m)',resPrev:'Station précédente',resNext:'Station suivante',resNoteTitle:'Résistance · note de calcul',resNoSteelHere:'Pas de poutre en acier à vérifier à cette station.',resEffects:'Efforts comparés',resEffDead:'Permanentes',resEffLive:'Surcharge',resEffBoth:'Perm. + surcharge',resEffShort:{dead:'permanentes',live:'surcharge',both:'permanentes + surcharge'},resDiagHelp:'Cliquez ou glissez sur un diagramme pour choisir la station (← → au clavier).',resShear:'Cisaillement',resMoment:'Moment',resClass:'classe',
 resSecGeo:'Géométrie et propriétés',resSecLoads:'Sollicitations',resSecRes:'Résistance',resSecForms:'Formulaire et hypothèses',resCopy:'Copier',resCopied:'Copié ✓',resCopyAll:'Copier la note',resPrint:'Imprimer',resExpand:'Déplier tous les calculs',resCollapse:'Replier les calculs',resOmega2:'Coefficient ω₂',resOmegaOne:'ω₂ = 1',resOmegaAuto:'calculé',resEndPanel:'Panneau d’extrémité',resEndAnchored:'ancré',resEndFree:'non ancré (Ft = 0)',resEndPost:'double raidisseur à l’appui',resPostE:'Entre les raidisseurs e (mm)',resPostA:'Aire d’une paire (mm²)',resVerifyAs:'Vérifier comme',resChecked:'Sections vérifiées',resInI:'Poutre en I',resInRiveted:'Âme + 4 cornières',resWhyEi:'EI direct : aucune géométrie d’acier. Choisissez « Poutre en I » ou « Âme + 4 cornières » dans l’onglet Sections pour la vérifier.',resWhyNebt:'NEBT : béton précontraint, hors du chapitre 10.',resUnused:'non utilisée par le pont'});
Object.assign(words.en,{resistanceTab:'Resistance',resSheet:'Calculation sheet',resSheetHint:'Settings, detailed calculations, formulas',resNoGirder:'No steel girder to check: the resistance is computed for “I-girder” and “Web plate + 4 angles” sections (Sections tab).',resTypeComposite:'Composite',resTypeSteel:'Steel alone',resDefineSlab:'Define the slab ↗',resTypesHelp:'Composite: with the slab of “Section properties” (shear connectors). Steel alone: no connectors, or during construction.',resStiffened:'Transverse stiffeners',resSpacing:'Spacing a (mm)',resUnbraced:'Unbraced length L (mm)',resFoot:'S6-25, Section 10. Effects of the analysis, with the load factors entered (Loads tab).',resLoadMode:'Case analysed: {mode}. For the ULS check, analyse “permanent + live”.',resComputing:'Computing…',resNeedAnalysis:'Available once the analysis has run.',resThermal:'No resistance for an imposed deformation.',resError:'Calculation failed',resSummary:'Maximum D/C ratios',resAt:'x = {x} m',resOk:'OK',resNg:'NG',resStation:'Station x (m)',resPrev:'Previous station',resNext:'Next station',resNoteTitle:'Resistance · calculation sheet',resNoSteelHere:'No steel girder to check at this station.',resEffects:'Effects compared',resEffDead:'Permanent',resEffLive:'Live',resEffBoth:'Perm. + live',resEffShort:{dead:'permanent',live:'live',both:'permanent + live'},resDiagHelp:'Click or drag on a diagram to pick the station (← → keys).',resShear:'Shear',resMoment:'Moment',resClass:'class',
 resSecGeo:'Geometry and properties',resSecLoads:'Effects',resSecRes:'Resistance',resSecForms:'Formulas and assumptions',resCopy:'Copy',resCopied:'Copied ✓',resCopyAll:'Copy the sheet',resPrint:'Print',resExpand:'Unfold every calculation',resCollapse:'Fold the calculations',resOmega2:'Coefficient ω₂',resOmegaOne:'ω₂ = 1',resOmegaAuto:'computed',resEndPanel:'End panel',resEndAnchored:'anchored',resEndFree:'not anchored (Ft = 0)',resEndPost:'double stiffener at bearing',resPostE:'Between the stiffeners e (mm)',resPostA:'Area of one pair (mm²)',resVerifyAs:'Check as',resChecked:'Sections checked',resInI:'I-girder',resInRiveted:'Web plate + 4 angles',resWhyEi:'Direct EI: no steel geometry. Choose “I-girder” or “Web plate + 4 angles” in the Sections tab to check it.',resWhyNebt:'NEBT: prestressed concrete, outside Section 10.',resUnused:'not used by the bridge'});

const RES_DEFAULTS={types:[],stiffened:true,stiffener_spacing:3000,end_panel:'free',end_post_spacing:0,end_post_area:0,unbraced_length:6000,effects:'both',omega2_auto:false};
const RES_LEGACY=['mode','section','fy_bar','phi_s','phi_r','phi_c','mf_pos','mf_neg','mf_neg_steel','vf'];
const RES_COLORS={M:'#008378',V:'#407dcc',cap:'#2f4a5a'};
let resAll={key:null,data:null,promise:null,error:null},resTimer=0;
// Sentences used once stay next to the calculation they explain.
const rT=(fr,en)=>lang==='fr'?fr:en;
function resSettings(){
 if(!model.resistance||typeof model.resistance!=='object')model.resistance={};
 const r=model.resistance;RES_LEGACY.forEach(k=>delete r[k]);
 for(const k in RES_DEFAULTS)if(r[k]===undefined)r[k]=clone(RES_DEFAULTS[k]);
 return r;
}
function resSlab(s){return s&&s.composite&&s.composite.enabled?s.composite:null;}
function resGirders(){return model.sections.map((s,i)=>[i,s]).filter(([,s])=>s.kind==='girder');}
function resType(i){const s=model.sections[i];if(!resSlab(s))return 'steel';return resSettings().types[i]||'composite';}
function resSetType(i,kind){const r=resSettings();while(r.types.length<model.sections.length)r.types.push('composite');r.types.length=model.sections.length;r.types[i]=kind;}
const resComposites=()=>model.sections.map(s=>s.composite?clone(s.composite):null);
function resPayload(){const r=resSettings();return {types:r.types.slice(0,model.sections.length),stiffened:r.stiffened,stiffener_spacing:r.stiffener_spacing,end_panel:r.end_panel,end_post_spacing:r.end_post_spacing,end_post_area:r.end_post_area,unbraced_length:r.unbraced_length,effects:r.effects||'both',omega2_auto:!!r.omega2_auto};}
function resKey(){return `${jobId}|${JSON.stringify(resPayload())}|${JSON.stringify(model.sections.map(s=>s.composite||null))}`;}
function resUsable(){return !!(model&&result&&result.kind!=='thermal'&&jobId&&resGirders().length);}
function resReady(){return model&&resAll.key===resKey()&&resAll.data?resAll.data:null;}
function resWanted(){return !!model&&(inputPanel==='resistance'||resNoteOpen());}
function resLoad(){
 if(!resUsable())return Promise.resolve(null);
 const key=resKey();if(resAll.key===key&&resAll.promise)return resAll.promise;
 resAll={key,data:null,promise:null,error:null};
 resAll.promise=solver.request('resistance',{job:jobId,settings:resPayload(),composites:resComposites()}).then(d=>{if(resAll.key===key)resAll.data=d;return d;}).catch(e=>{
  // Result replaced by a newer analysis still running: its display asks again.
  if(/KeyError/.test(String(e?.message||e))){if(resAll.key===key)resAll.key=null;return null;}
  console.error(e);if(resAll.key===key)resAll.error=String(e?.message||e);return null;});
 return resAll.promise;
}
function resAfterLoad(){if(resAuto&&resReady()){resAuto=false;resIndex=resDefaultIndex();}resPanelRefresh();if(resNoteOpen())resNoteRender(true);}
function resRefresh(delay=150){
 clearTimeout(resTimer);
 if(!resWanted())return;
 resPanelRefresh();
 resTimer=setTimeout(()=>{resLoad().then(resAfterLoad);},delay);
}
// --- small formatting helpers ------------------------------------------------
const resPct=v=>v==null?'—':`${fmt(100*v,1)} %`;
const resState=v=>v==null?'':v<=1?'ok':'ng';
const RES_CHECKS=[['r_pos','M+','positive'],['r_neg','M−','negative'],['r_v','V','shear'],['r_mv','V-M','interaction']];
function resMaxEntry(d){const s=d.summary;return RES_CHECKS.map(([k,label])=>s[k]?{k,label,...s[k]}:null).filter(Boolean).sort((a,b)=>b.ratio-a.ratio)[0]||null;}
function resEffName(e=resSettings().effects||'both'){return t('resEffShort')[e]||e;}
const resTag=v=>v==null?'':`<span class="res-tag ${resState(v)}">${t(v<=1?'resOk':'resNg')}</span>`;
const f0=v=>v==null?'—':fmt(v,0),f1=v=>v==null?'—':fmt(v,1),f2=v=>v==null?'—':fmt(v,2),f3=v=>v==null?'—':fmt(v,3);
// --- Résistance tab: summary, sections checked, button to the sheet ----------
function resKpis(){
 if(!result)return `<p class="help">${t('resNeedAnalysis')}</p>`;
 if(result.kind==='thermal')return `<p class="help">${t('resThermal')}</p>`;
 if(resAll.key===resKey()&&resAll.error)return `<p class="note res-error">${t('resError')} · ${esc(resAll.error)}</p>`;
 const d=resReady();if(!d)return `<p class="help res-wait">${t('resComputing')}</p>`;
 const g=resMaxEntry(d);
 return `<div class="rs-list">${RES_CHECKS.map(([k,label])=>{const s=d.summary[k];if(!s)return '';return `<button type="button" class="rs-row ${resState(s.ratio)}" data-res-open="${s.index}" title="${esc(t('resSheet'))} · ${esc(t('resAt').replace('{x}',fmt(s.x,2)))}"><b>${label}</b><span class="rs-bar"><i style="width:${Math.min(100,s.ratio*100/1.5).toFixed(1)}%"></i></span><strong>${resPct(s.ratio)}</strong><small>x = ${fmt(s.x,2)} m</small></button>`;}).join('')}</div>${g?`<p class="rs-verdict">${resVerdictShort(d,g)}</p>`:''}`;
}
function resVerdictShort(d,g){
 const name=d.rows.section[g.index]!=null?esc(d.sections[d.rows.section[g.index]]):'';
 return rT(`${g.label} gouverne à x = ${fmt(g.x,2)} m (${name}) : ${g.ratio<=1?'résistance suffisante':'résistance dépassée'}.`,`${g.label} governs at x = ${fmt(g.x,2)} m (${name}): ${g.ratio<=1?'adequate':'resistance exceeded'}.`);
}
function resModeNote(){
 if(!result||result.kind==='thermal'||model.load_mode==='both')return '';
 const mode=$(`#load-mode [data-mode="${model.load_mode}"]`)?.textContent||model.load_mode;
 return `<p class="note res-mode-note">${t('resLoadMode').replace('{mode}',`« ${esc(mode.trim())} »`)}</p>`;
}
// Sections checked, with their largest D/C, or why one is not.
function resSectionList(){
 const d=resReady(),best={};
 if(d)d.rows.section.forEach((k,i)=>{if(k==null)return;RES_CHECKS.forEach(([key,label])=>{const v=d.rows[key]?.[i];if(v!=null&&(!best[k]||v>best[k].v))best[k]={v,label,i};});});
 return `<ul class="rs-sections">${model.sections.map((s,i)=>{
  if(s.kind!=='girder')return `<li class="off"><span><b>${esc(s.name)}</b><small>${t(s.kind==='nebt'?'resWhyNebt':'resWhyEi')}</small></span><em>—</em></li>`;
  const b=best[i],kind=`${t(s.built_up?'resInRiveted':'resInI')} · ${t(resType(i)==='composite'?'resTypeComposite':'resTypeSteel').toLowerCase()}`;
  return `<li><span><b>${esc(s.name)}</b><small>${kind}</small></span>${b?`<button type="button" class="rs-dc ${resState(b.v)}" data-res-open="${b.i}" title="${esc(t('resSheet'))}">${b.label} ${resPct(b.v)}</button>`:`<em>${d?t('resUnused'):'…'}</em>`}</li>`;
 }).join('')}</ul>`;
}
function resSettingsLine(){
 const r=resSettings();
 return [r.stiffened?`a = ${fmt(r.stiffener_spacing,0)} mm`:rT('âme non raidie','unstiffened web'),`L = ${fmt(r.unbraced_length,0)} mm`,r.omega2_auto?rT('ω₂ calculé','ω₂ computed'):'ω₂ = 1',...(r.stiffened&&r.end_panel==='free'?[rT('Ft = 0 aux extrémités','Ft = 0 at the ends')]:r.stiffened&&r.end_panel==='post'?[rT('double raidisseur à l’appui','double stiffener at the bearing')]:[])].join(' · ');
}
function resistancePanel(){
 resSettings();
 if(!resGirders().length)return `<p class="note">${t('resNoGirder')}</p>`;
 return `<section class="rs-panel" aria-label="${esc(t('resSummary'))}"><div class="res-sum-head"><b>${t('resSummary')}</b><small id="res-eff-name">${esc(resEffName())}</small></div><div id="res-mini">${resMini()}</div><div id="res-kpis">${resKpis()}</div>${resModeNote()}
 <button type="button" id="res-note-open" class="res-note-open" ${result&&result.kind!=='thermal'?'':'disabled'}><svg class="res-note-icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 2.5h8.5L16 6v11.5H4zM12.5 2.5V6H16M6.8 9.5h6.4M6.8 12h6.4M6.8 14.5h4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg><span><b>${t('resSheet')} ↗</b><small>${t('resSheetHint')}</small></span></button><p class="rs-settings" id="res-settings-line">${resSettingsLine()}</p></section>
 <h3 class="rs-h">${t('resChecked')}</h3><div id="res-sections">${resSectionList()}</div><p class="help res-foot">${t('resFoot')}</p>`;
}
function resPanelRefresh(){const put=(id,html)=>{const el=$(id);if(el)el.innerHTML=html;};put('#res-mini',resMini());put('#res-kpis',resKpis());put('#res-sections',resSectionList());put('#res-eff-name',esc(resEffName()));put('#res-settings-line',resSettingsLine());const b=$('#res-note-open');if(b)b.disabled=!(result&&result.kind!=='thermal');}
// Called by onInput for every resistance.* field: no analysis, only this module.
function resistanceChanged(path,el){
 if(el&&(el.tagName==='SELECT'||el.type==='checkbox'))resParamsRender();
 if($$('#res-dialog input[data-path^="resistance."]').some(x=>!x.validity.valid||x.value===''))return;
 resRefresh(200);
}
// --- LaTeX -------------------------------------------------------------------------
// Numbers for LaTeX: thin space for thousands, {,} so that a comma keeps its place.
const rn=(v,d=0)=>v==null?'\\text{—}':v===Infinity?'\\infty':fmt(v,d).replace(/−/g,'-').replace(/,/g,'{,}').replace(/[\u00a0\u202f ]/g,'\\,');
const rp=(v,p,d=3)=>`${rn(v/10**p,d)}\\times 10^{${p}}`;
const ru=u=>`\\ \\mathrm{${u}}`;
const rHi=x=>`\\textcolor{#00736c}{${x}}`;
// One aligned equation: left side, formula, numbers, result (the last one in colour).
const rEq=(lhs,...rhs)=>`\\begin{aligned}${lhs}${rhs.map((r,i)=>`&= ${i===rhs.length-1?rHi(r):r}`).join('\\\\[7pt]')}\\end{aligned}`;
// Subscripts of S follow the language: sup, inf, arm / top, bot, bar.
const rSub=x=>lang==='fr'?x:x.replace(/_\{sup\}/g,'_{top}').replace(/_\{inf\}/g,'_{bot}').replace(/_\{arm\}/g,'_{bar}').replace(/<sub>sup<\/sub>/g,'<sub>top</sub>').replace(/<sub>inf<\/sub>/g,'<sub>bot</sub>');
const rTex=(tex,cls='')=>`<div class="rk ${cls}" data-tex="${esc(rSub(tex))}"></div>`;
const rTexIn=tex=>`<span class="rk-in" data-tex="${esc(tex)}" data-inline="1"></span>`;
// Draws the formulas that can be seen: those of folded rows wait.
function resTexDraw(root){
 if(!root)return;
 root.querySelectorAll('[data-tex]').forEach(el=>{
  if(el.dataset.done||el.closest('details:not([open])'))return;
  el.dataset.done='1';
  if(typeof katex==='undefined'){el.textContent=el.dataset.tex;return;}
  try{katex.render(el.dataset.tex,el,{displayMode:!el.dataset.inline,throwOnError:false,strict:false});}catch(e){el.textContent=el.dataset.tex;}
 });
}
// --- calculation sheet window ------------------------------------------------------
// resAuto: sheet opened before the ratios are known; it goes to the governing
// station when they arrive, unless a station is chosen meanwhile.
let resAuto=false,resIndex=null,resDetail=null,resDetailToken=0,resDetailTimer=0,resObserver=null,resFormsKey='';
const resOpenRows=new Set();
// Parts folded by the user, kept on this computer.
const RES_PARTS=['geo','loads','res','forms'];
let resFolded=new Set((qbStore(s=>s.getItem('qb-res-folded'))||'').split(',').filter(k=>RES_PARTS.includes(k)));
function resNoteOpen(){return !!$('#res-dialog')?.open;}
function resDialog(){
 let dlg=$('#res-dialog');if(dlg)return dlg;
 dlg=document.createElement('dialog');dlg.id='res-dialog';dlg.className='section-dialog res-dialog';document.body.appendChild(dlg);
 dlg.addEventListener('close',()=>{if(!dlg.open)resIndex=null;});
 dlg.addEventListener('qb-resize',()=>resDiagrams());
 return dlg;
}
function resDefaultIndex(){const d=resReady(),m=d&&resMaxEntry(d);return m?m.index:0;}
async function resOpenNote(index=null){
 if(!result||result.kind==='thermal'||!jobId){$('#status').textContent=t(result&&result.kind==='thermal'?'resThermal':'resNeedAnalysis');return;}
 const dlg=resDialog();resIndex=index;resDetail=null;dlg.innerHTML='';resNoteShell();qbFloat(dlg);dlg.querySelector('.rn-top').focus({preventScroll:true});
 resAuto=index===null;await resLoad();if(resIndex===null)resIndex=resDefaultIndex();if(resReady())resAuto=false;resNoteRender(true);
}
function resPart(k,n,title,body){return `<details class="rn-part" data-res-part="${k}" ${resFolded.has(k)?'':'open'}><summary><i>${n}</i><b>${title}</b><small id="res-sum-${k}"></small></summary><div class="rn-part-body">${body}</div></details>`;}
function resNoteShell(){
 const dlg=$('#res-dialog');if(!dlg||dlg.querySelector('#res-main'))return;
 resFormsKey='';
 const icon=(id,label,path)=>`<button type="button" class="rn-act" ${id} title="${esc(label)}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="${path}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg><span>${label}</span></button>`;
 dlg.innerHTML=`<div class="rn-top" tabindex="-1"><div class="sp-head"><div><b id="res-title">${t('resNoteTitle')}</b><small id="res-sub">CSA S6-25</small></div><span class="rn-acts">${icon('data-res-copy="all"',t('resCopyAll'),'M7 6.5V3h9v11h-3.5M4 6.5h8.5V17H4z')}${icon('data-res-print',t('resPrint'),'M6 7V3h8v4M6 14H3.5V7h13v7H14M6 11.5h8V17H6z')}</span><button type="button" class="icon-button sp-close" data-res-close title="${esc(t('spClose'))}" aria-label="${esc(t('spClose'))}">×</button></div>
 <div class="rn-bar"><div class="st-station-row rn-station"><button type="button" class="icon-button" data-res-step="-1" title="${esc(t('resPrev'))}" aria-label="${esc(t('resPrev'))}">‹</button><label><span>${t('resStation')}</span><input id="res-x" type="number" min="0" step="any" aria-label="${esc(t('resStation'))}"></label><button type="button" class="icon-button" data-res-step="1" title="${esc(t('resNext'))}" aria-label="${esc(t('resNext'))}">›</button></div><div class="rn-chips" id="res-chips"></div><p class="rn-verdict" id="res-verdict" aria-live="polite"></p></div></div>
 <div id="res-main"><section class="rn-graphs" aria-label="${esc(rT('Efforts et résistance','Effects and resistance'))}"><header><h3>${rT('Efforts et résistance','Effects and resistance')}</h3><div class="rn-eff"><span>${t('resEffects')}</span><div class="segmented small" role="group" aria-label="${esc(t('resEffects'))}">${[['dead','resEffDead'],['live','resEffLive'],['both','resEffBoth']].map(([k,l])=>`<button type="button" data-res-effects="${k}">${t(l)}</button>`).join('')}</div></div>${resLegend()}</header><div class="res-diagrams" id="res-diagrams"></div><p class="rp-help">${t('resDiagHelp')}</p></section>
 ${resPart('geo',1,t('resSecGeo'),'<div id="res-geo"></div>')}
 ${resPart('loads',2,t('resSecLoads'),'<div id="res-loads"></div>')}
 ${resPart('res',3,t('resSecRes'),'<div class="rn-params" id="res-params"></div><div id="res-checks"></div>')}
 ${resPart('forms',4,t('resSecForms'),'<div id="res-forms"></div>')}</div>`;
 resParamsRender();
 if(window.ResizeObserver){resObserver?.disconnect();let w=0;resObserver=new ResizeObserver(()=>{const b=$('#res-diagrams');if(b&&resNoteOpen()&&b.clientWidth!==w){w=b.clientWidth;if(w)resDiagrams();}});resObserver.observe(dlg.querySelector('#res-diagrams'));}
}
// Settings of the check: a, end panel, L, ω2. Same data-path fields as the
// input panel, so saving and undo follow the usual way.
function resParamsRender(){
 const box=$('#res-params');if(!box)return;
 const r=resSettings(),num=(path,label,v,max=200000,min=1)=>`<label class="rn-p"><span>${label}</span><input type="number" step="any" min="${min}" max="${max}" data-path="${path}" data-scale="1" value="${v}"></label>`;
 box.innerHTML=`<label class="rn-p rn-tick"><input type="checkbox" data-path="resistance.stiffened" ${r.stiffened?'checked':''}><span>${t('resStiffened')}</span></label>${r.stiffened?`${num('resistance.stiffener_spacing',t('resSpacing'),r.stiffener_spacing)}<label class="rn-p"><span>${t('resEndPanel')}</span><select data-path="resistance.end_panel">${[['free','resEndFree'],['post','resEndPost'],['anchored','resEndAnchored']].map(([v,l])=>`<option value="${v}" ${r.end_panel===v?'selected':''}>${t(l)}</option>`).join('')}</select></label>${r.end_panel==='post'?num('resistance.end_post_spacing',t('resPostE'),r.end_post_spacing,2e5,0)+num('resistance.end_post_area',t('resPostA'),r.end_post_area,1e7,0):''}`:''}${num('resistance.unbraced_length',t('resUnbraced'),r.unbraced_length)}<div class="rn-p"><span>${t('resOmega2')}</span><div class="segmented small" role="group" aria-label="${esc(t('resOmega2'))}">${[[false,'resOmegaOne'],[true,'resOmegaAuto']].map(([v,l])=>`<button type="button" data-res-omega="${v}" class="${!!r.omega2_auto===v?'active':''}" aria-pressed="${!!r.omega2_auto===v}">${t(l)}</button>`).join('')}</div></div>`;
 if(typeof qbEnhance==='function')qbEnhance(box);
}
function resNoteRender(fetch=false){
 const dlg=$('#res-dialog');if(!dlg||!dlg.open||!result)return;resNoteShell();
 if(resIndex===null)resIndex=resDefaultIndex();resIndex=Math.max(0,Math.min(result.x.length-1,resIndex));
 const xi=dlg.querySelector('#res-x');xi.dataset.max=xi.max=result.x.at(-1);if(document.activeElement!==xi){xi.value=qbFmtInput(Number(result.x[resIndex].toFixed(3)));qbCheck(xi);}
 const e=resSettings().effects||'both';dlg.querySelectorAll('[data-res-effects]').forEach(b=>{const on=b.dataset.resEffects===e;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on));});
 resChips();resDiagrams();
 if(fetch)resDetailRequest(0);else resBodyRender();
}
function resDetailRequest(delay=130){
 clearTimeout(resDetailTimer);const token=++resDetailToken;$('#res-main')?.classList.add('res-stale');
 resDetailTimer=setTimeout(async()=>{
  if(!resUsable()||resIndex===null)return;
  try{const d=await solver.request('resistance',{job:jobId,settings:resPayload(),composites:resComposites(),index:resIndex});if(token!==resDetailToken)return;resDetail=resComplete(d);}
  catch(e){if(token!==resDetailToken)return;const m=String(e?.message||e);if(/KeyError/.test(m))return;resDetail={error:m};}
  resBodyRender();
 },delay);
}
function resGo(i){if(!result)return;const j=Math.max(0,Math.min(result.x.length-1,i));if(j===resIndex)return;resAuto=false;resIndex=j;resNoteRender();resDetailRequest();}
// D/C of the station; a click goes to the station where that check governs.
function resChips(){
 const box=$('#res-chips');if(!box)return;const d=resReady();
 if(!d){box.innerHTML=`<span class="res-wait">${t('resComputing')}</span>`;return;}
 const r=d.rows,i=resIndex;
 box.innerHTML=r.Vr[i]==null?`<span class="res-wait">${t('resNoSteelHere')}</span>`:RES_CHECKS.filter(([k])=>r[k]?.[i]!=null).map(([k,l])=>{const m=d.summary[k],here=m.index===i;return `<button type="button" class="rn-chip ${resState(r[k][i])}" data-res-open="${m.index}" title="${esc(rT(`Maximum du pont : ${resPct(m.ratio)} à x = ${fmt(m.x,2)} m`,`Bridge maximum: ${resPct(m.ratio)} at x = ${fmt(m.x,2)} m`))}"><b>${l}</b><strong>${resPct(r[k][i])}</strong><small>${here?rT('maximum','maximum'):`max ${resPct(m.ratio)}`}</small></button>`;}).join('');
}
function resCurves(key){
 const e=resSettings().effects||'both',d=result.dead?.[key]||result.x.map(()=>0),hi=result.max[key],lo=result.min[key];
 if(e==='dead')return {hi:d,lo:d};
 if(e==='live')return {hi:hi.map((v,i)=>v-d[i]),lo:lo.map((v,i)=>v-d[i])};
 return {hi,lo};
}
function resNice(v){const p=10**Math.floor(Math.log10(v)),m=v/p;return (m<1.5?1:m<3?2:m<7?5:10)*p;}
// Margins of a diagram, shared by the drawing and the pointer (mini: the tab).
const resBox=(W,mini)=>mini?{L:5,R:W-5}:{L:54,R:W-14};
// D/C along the bridge: one hue, light to dark, then red above 1.
const resHeat=v=>v>1?'#c0392b':v>.9?'#00655f':v>.75?'#1f8f87':v>.5?'#6fbdb5':v>.25?'#b3dcd6':'#dceeeb';
function resRatios(key,d){const r=d?.rows;if(!r)return null;return r.Vr.map((_,i)=>{const v=(key==='M'?[r.r_pos?.[i],r.r_neg?.[i]]:[r.r_v?.[i]]).filter(x=>x!=null);return v.length?Math.max(...v):null;});}
// Vr is constant by zone: between two stations the lower value holds, so the
// change is drawn as a step, on the safe side.
function resSteps(v,key){const xs=result.x,out=[];v.forEach((y,i)=>{const p=v[i-1];if(key==='V'&&i&&y!=null&&p!=null&&Math.abs(y-p)>1e-6)out.push(y>p?[xs[i],p]:[xs[i-1],y]);out.push([xs[i],y]);});return out;}
// One diagram (V or M): effects against resistance, exceedances, D/C ribbon and
// the station. v1.08: reserve shaded up to the resistance, values on the left.
function resPlot(key,W,H,d,mini=false){
 const xs=result.x,total=xs.at(-1),{L,R}=resBox(W,mini),top=mini?12:22,bot=H-(mini?22:44),X=x=>L+x/total*(R-L),dir=key==='M'?1:-1,color=RES_COLORS[key],id=`rg-${key}${mini?'-m':''}`;
 const {hi,lo}=resCurves(key),r=d?.rows;
 const lines=!r?[]:key==='M'?[{v:r.Mr_pos,s:1,name:'Mr+',sum:d.summary.r_pos,eff:hi},{v:r.Mr_neg,s:-1,name:'Mr−',sum:d.summary.r_neg,eff:lo}].filter(l=>l.v):[{v:r.Vr,s:1,name:'Vr',eff:hi},{v:r.Vr,s:-1,name:'Vr',eff:lo}];
 if(r&&key==='V'&&d.summary.r_v){const i=d.summary.r_v.index;lines[Math.abs(hi[i])>=Math.abs(lo[i])?0:1].sum=d.summary.r_v;}
 // Each side of the axis takes the height its curves need.
 const caps=k=>lines.filter(l=>l.s===k).flatMap(l=>l.v.filter(v=>v!=null)),peakP=Math.max(0,...hi,...lo,...caps(1)),peakN=Math.max(0,...hi.map(v=>-v),...lo.map(v=>-v),...caps(-1)),sum=Math.max(1e-6,peakP+peakN);
 const pad=mini?1.04:1.1,span=(bot-top)/pad,mid=dir>0?top+(bot-top-span)/2+span*peakN/sum:bot-(bot-top-span)/2-span*peakN/sum,k1=span/sum,Y=v=>mid+dir*v*k1;
 const P=(x,y)=>`${x.toFixed(1)},${y.toFixed(1)}`;
 let g=`<defs><linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${top}" y2="${bot}"><stop offset="0" stop-color="${color}" stop-opacity=".34"/><stop offset="${((mid-top)/(bot-top)).toFixed(3)}" stop-color="${color}" stop-opacity=".07"/><stop offset="1" stop-color="${color}" stop-opacity=".34"/></linearGradient></defs>`;
 // Reserve: from the axis to the resistance.
 lines.forEach(l=>{let run=[];const close=()=>{if(run.length>1)g+=`<path class="rp-reserve" d="M${P(X(run[0][0]),mid)}${run.map(([x,v])=>`L${P(X(x),Y(l.s*v))}`).join('')}L${P(X(run.at(-1)[0]),mid)}Z"/>`;run=[];};resSteps(l.v,key).forEach(p=>{if(p[1]==null)close();else run.push(p);});close();});
 if(!mini){
  const step=resNice(sum/5),digits=step>=1?0:1;
  for(let k=-Math.floor(peakN*1.05/step);k<=Math.floor(peakP*1.05/step);k++){const y=Y(k*step);if(y<top-6||y>bot+6)continue;g+=`${k?`<line x1="${L}" x2="${R}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" class="rp-grid"/>`:''}<text x="${L-8}" y="${(y+4).toFixed(1)}" text-anchor="end" class="rp-tick">${fmt(k*step,digits)}</text>`;}
 }
 result.reactions.forEach(s=>{g+=`<line x1="${X(s.x).toFixed(1)}" x2="${X(s.x).toFixed(1)}" y1="${top-6}" y2="${bot}" class="rp-support"/>`;});
 const j=model.joint;if(j?.enabled)g+=`<line x1="${X(j.x).toFixed(1)}" x2="${X(j.x).toFixed(1)}" y1="${top-6}" y2="${bot}" class="joint-line ${j.kind}"/>`;
 const path=v=>{let p='',on=false;v.forEach((y,i)=>{if(y==null){on=false;return;}p+=`${on?'L':'M'}${P(X(xs[i]),Y(y))}`;on=true;});return p;};
 g+=`<path d="${path(hi)}${lo.map((_,q)=>{const i=lo.length-1-q;return `L${P(X(xs[i]),Y(lo[i]))}`;}).join('')}Z" fill="url(#${id})"/>`;
 g+=`<line x1="${L}" x2="${R}" y1="${mid.toFixed(1)}" y2="${mid.toFixed(1)}" class="rp-zero"/>`;
 result.reactions.forEach(s=>{const x=X(s.x),w=mini?3:5;g+=`<path class="rp-pin" d="M${P(x,mid)}l${-w},${w*1.6}h${2*w}Z"/>`;});
 lines.forEach(l=>{
  // Effect beyond the resistance: red band between the two curves.
  let band='';for(let i=1;i<xs.length;i++){const a=l.v[i-1],b=l.v[i];if(a==null||b==null)continue;const ea=l.s*l.eff[i-1],eb=l.s*l.eff[i];if(ea<=a&&eb<=b)continue;
   band+=`M${P(X(xs[i-1]),Y(l.s*a))}L${P(X(xs[i]),Y(l.s*b))}L${P(X(xs[i]),Y(l.s*Math.max(eb,b)))}L${P(X(xs[i-1]),Y(l.s*Math.max(ea,a)))}Z`;}
  if(band)g+=`<path class="res-over" d="${band}"/>`;
 });
 g+=`<path d="${path(hi)}" class="rp-eff" stroke="${color}"/><path d="${path(lo)}" class="rp-eff" stroke="${color}"/>`;
 lines.forEach(l=>{let on=false;g+=`<path class="res-cap" d="${resSteps(l.v,key).map(([x,v])=>{if(v==null){on=false;return '';}const c=on?'L':'M';on=true;return c+P(X(x),Y(l.s*v));}).join('')}"/>`;});
 // D/C ribbon.
 const q=resRatios(key,d),ry=bot+(mini?5:9),rh=mini?5:8;
 if(q){let from=0;for(let i=1;i<=q.length;i++){const c=v=>v==null?'':resHeat(v);if(i<q.length&&c(q[i])===c(q[from]))continue;const x0=X(xs[from]),x1=X(xs[Math.min(i,q.length-1)]);if(q[from]!=null&&x1>x0)g+=`<rect x="${x0.toFixed(1)}" y="${ry}" width="${(x1-x0+.3).toFixed(1)}" height="${rh}" fill="${c(q[from])}"/>`;from=i;}}
 let last=-1e9;result.reactions.forEach((s,i)=>{const x=X(s.x),text=fmt(s.x,1),w=text.length*(mini?5.6:6.4),n=result.reactions.length-1,left=i===0?x:i===n?x-w:x-w/2;if(left<last+6||(i<n&&x+w/2>X(total)-w-6))return;last=left+w;g+=`<text x="${x.toFixed(1)}" y="${H-(mini?2:8)}" text-anchor="${i===0?'start':i===n?'end':'middle'}" class="rp-tick">${text}</text>`;});
 // Labels never overlap: a new one moves away from the axis, then is dropped.
 const labels=[],bottom=bot-2;
 const label=(x,y,text,cls)=>{const w=text.length*(mini?6:6.7),cx=Math.max(L+w/2+2,Math.min(R-w/2-2,x)),up=y<mid;let ly=y;const hit=()=>labels.some(b=>Math.abs(b.x-cx)<(b.w+w)/2+4&&Math.abs(b.y-ly)<14);for(let n=0;n<4&&hit();n++)ly+=up?-14:14;if(ly<9||ly>bottom+2||hit()){ly=y;for(let n=0;n<4&&hit();n++)ly+=up?14:-14;if(hit())return;}labels.push({x:cx,y:ly,w});g+=`<text x="${cx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" class="${cls}">${text}</text>`;};
 // Station line first: the labels stay readable over it.
 if(!mini){const x=X(xs[resIndex??0]).toFixed(1);g+=`<line x1="${x}" x2="${x}" y1="${top-10}" y2="${ry+rh+2}" class="rp-cursor"/>`;}
 // Governing ratios: dot on the resistance curve and its value.
 lines.forEach(l=>{if(!l.sum)return;const i=l.sum.index,v=l.v[i];if(v==null)return;const y=Y(l.s*v),cx=X(xs[i]),in_=y>mid?-7:15;g+=`<circle class="res-dot ${resState(l.sum.ratio)}" cx="${cx.toFixed(1)}" cy="${y.toFixed(1)}" r="${mini?3:4}"/>`;const out=y>mid?y+19:y-11,fits=l.sum.ratio<=1&&out>10&&out<bottom;label(cx,fits?out:y+in_,mini?`${l.name} ${resPct(l.sum.ratio)}`:`${l.name} ${fmt(v,0)} · ${resPct(l.sum.ratio)}`,`res-label ${resState(l.sum.ratio)}`);});
 if(mini)return g+`<line class="rp-hover" y1="${top-6}" y2="${ry+rh}" visibility="hidden"/>`;
 // Station: its values, then the peaks where there is room.
 const i=resIndex??0,cx=X(xs[i]);
 const at=(y,far)=>y+((y>mid)===far?-8:15),same=Math.abs(hi[i]-lo[i])*k1<.5;
 (same?[hi[i]]:[hi[i],lo[i]]).forEach(v=>{const far=Math.abs(v)>=Math.max(Math.abs(hi[i]),Math.abs(lo[i]))-1e-9;const y=Y(v),text=fmt(v,0);g+=`<circle cx="${cx.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="${color}" class="rp-ring"/>`;if(Math.abs(v)*k1>9)label(cx+(cx<W-90?1:-1)*(text.length*3.4+10),at(y,far),text,'rp-value');});
 const peak=(v,best)=>{let k=0;v.forEach((y,i)=>{if(best(y,v[k]))k=i;});return k;};
 [[hi,peak(hi,(a,b)=>a>b)],[lo,peak(lo,(a,b)=>a<b)]].forEach(([v,k])=>{if(k===i||(xs[k]===xs[i]&&Math.abs(v[k]-v[i])*k1<1)||Math.abs(v[k])*k1<12)return;const y=Y(v[k]);label(X(xs[k]),y>mid?y-7:y+15,fmt(v[k],0),'rp-peak');});
 return g+`<line class="rp-hover" y1="${top-10}" y2="${ry+rh+2}" visibility="hidden"/>`;
}
const RES_PLOTS=[['M','resMoment','kN·m',230],['V','resShear','kN',210]];
function resBest(key,d){if(!d)return null;return (key==='M'?[d.summary.r_pos,d.summary.r_neg]:[d.summary.r_v]).filter(Boolean).sort((a,b)=>b.ratio-a.ratio)[0]||null;}
function resLegend(){
 return `<ul class="rp-legend"><li><i class="k-eff"></i>${rT('Efforts pondérés','Factored effects')}</li><li><i class="k-cap"></i>${rT('Résistance pondérée','Factored resistance')}</li><li><i class="k-over"></i>${rT('Dépassement','Exceeded')}</li><li><i class="k-heat"></i>${rT('D/C de 0 à 1, rouge au-delà','D/C from 0 to 1, red above')}</li></ul>`;
}
function resDiagrams(){
 const box=$('#res-diagrams');if(!box||!result)return;
 const d=resReady(),W=Math.max(300,Math.round((box.clientWidth||900)-(matchMedia('(max-width:820px)').matches?4:124)));
 box.innerHTML=RES_PLOTS.map(([key,label,unit,H])=>{const b=resBest(key,d);return `<div class="rp-row"><div class="rp-label"><span><i style="background:${RES_COLORS[key]}"></i>${t(label)}</span><small>${unit}</small>${b?`<strong class="${resState(b.ratio)}">${resPct(b.ratio)}</strong><small>D/C max<br>x = ${fmt(b.x,2)} m</small>`:''}</div><svg class="res-plot" data-key="${key}" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" tabindex="0" role="slider" aria-label="${esc(t(label))} · ${esc(t('resStation'))}" aria-valuemin="0" aria-valuemax="${result.x.length-1}" aria-valuenow="${resIndex??0}" aria-valuetext="x = ${fmt(result.x[resIndex??0],2)} m">${resPlot(key,W,H,d)}</svg></div>`;}).join('');
}
// The same two diagrams, small, at the top of the Résistance tab.
function resMini(){
 const d=resReady();if(!d||!result||result.kind==='thermal'||!d.rows.Vr.some(v=>v!=null))return '';
 const W=Math.max(240,Math.round(($('#res-mini')?.clientWidth||330)));
 return RES_PLOTS.map(([key,label,unit])=>{const b=resBest(key,d);return `<figure class="rs-mini"><figcaption><b>${t(label)}</b><small>${unit}</small></figcaption><svg class="res-plot mini" data-key="${key}" data-mini="1" viewBox="0 0 ${W} 132" width="${W}" height="132" role="img" aria-label="${esc(`${t(label)} : ${rT('efforts et résistance','effects and resistance')}${b?`, D/C max ${resPct(b.ratio)}`:''}`)}">${resPlot(key,W,132,d,true)}</svg></figure>`;}).join('')+resLegend();
}
// Pointer over a diagram: values of the nearest station, in every diagram.
function resHoverIndex(svg,e){const b=svg.getBoundingClientRect(),W=svg.viewBox.baseVal.width,{L,R}=resBox(W,svg.dataset.mini);return b.width?nearest(Math.max(0,Math.min(1,((e.clientX-b.left)/b.width*W-L)/(R-L)))*result.x.at(-1)):0;}
function resTip(svg,e){
 let tip=$('#res-tip');
 if(!svg||!result){if(tip)tip.hidden=true;$$('.rp-hover').forEach(l=>l.setAttribute('visibility','hidden'));return;}
 const i=resHoverIndex(svg,e),d=resReady(),r=d?.rows,key=svg.dataset.key,{hi,lo}=resCurves(key),host=svg.closest('dialog')||document.body;
 if(!tip){tip=document.createElement('div');tip.id='res-tip';tip.setAttribute('aria-hidden','true');}
 if(tip.parentNode!==host)host.appendChild(tip);
 $$('svg.res-plot').forEach(s=>{const l=s.querySelector('.rp-hover');if(!l)return;const {L,R}=resBox(s.viewBox.baseVal.width,s.dataset.mini),x=L+result.x[i]/result.x.at(-1)*(R-L);l.setAttribute('x1',x);l.setAttribute('x2',x);l.setAttribute('visibility','visible');});
 const row=(name,eff,cap,capName,q)=>`<tr><th>${name}</th><td>${fmt(eff,0)}</td><td>${cap==null?'—':`${capName} ${fmt(cap,0)}`}</td><td class="${resState(q)}">${resPct(q)}</td></tr>`;
 const body=key==='M'?[row('M max',hi[i],r?.Mr_pos?.[i],'Mr+',r?.r_pos?.[i]),r&&!r.Mr_neg?'':row('M min',lo[i],r?.Mr_neg?.[i],'Mr−',r?.r_neg?.[i])]:[row('V',Math.abs(hi[i])>=Math.abs(lo[i])?hi[i]:lo[i],r?.Vr?.[i],'Vr',r?.r_v?.[i])];
 const name=r&&r.section[i]!=null?d.sections[r.section[i]]:'';
 tip.innerHTML=`<b>x = ${fmt(result.x[i],2)} m</b>${name?`<small>${esc(name)}</small>`:''}<table>${body.join('')}</table><small>${svg.dataset.mini?rT('Clic : ouvrir la note à cette station','Click: open the sheet at this station'):rT('Clic : choisir cette station','Click: choose this station')}</small>`;
 tip.hidden=false;
 const w=tip.offsetWidth,h=tip.offsetHeight,vx=e.clientX+16+w>innerWidth?e.clientX-w-16:e.clientX+16,vy=Math.max(6,Math.min(innerHeight-h-6,e.clientY-h-12));
 // A dialog that was moved is the reference of its fixed children.
 tip.style.left='0px';tip.style.top='0px';const o=tip.getBoundingClientRect();tip.style.left=`${Math.max(6,vx)-o.left}px`;tip.style.top=`${vy-o.top}px`;
}
function resPick(svg,e){resGo(resHoverIndex(svg,e));}
document.addEventListener('pointerdown',e=>{const svg=e.target.closest?.('svg.res-plot');if(!svg||!result||svg.dataset.mini)return;svg.setPointerCapture?.(e.pointerId);svg.dataset.drag='1';resPick(svg,e);});
document.addEventListener('pointermove',e=>{const svg=e.target.closest?.('svg.res-plot');if(svg&&svg.dataset.drag==='1')resPick(svg,e);if(svg||($('#res-tip')&&!$('#res-tip').hidden))resTip(e.pointerType==='touch'&&!svg?.dataset.drag?null:svg,e);});
document.addEventListener('pointerleave',()=>resTip(null));
document.addEventListener('click',e=>{const svg=e.target.closest?.('svg.res-plot.mini');if(!svg||!result)return;const i=resHoverIndex(svg,e);resTip(null);resOpenNote(i);});
['pointerup','pointercancel','lostpointercapture'].forEach(ev=>document.addEventListener(ev,()=>$$('svg.res-plot').forEach(s=>s.dataset.drag=''),true));
document.addEventListener('keydown',e=>{const svg=e.target.closest?.('svg.res-plot:not(.mini)');if(!svg||resIndex===null)return;const s=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!s)return;e.preventDefault();const k=svg.dataset.key;resGo(resIndex+s);$(`#res-diagrams svg[data-key="${k}"]`)?.focus({preventScroll:true});});
// --- what the sheet needs beyond the worker answer ----------------------------------
const RES_E=200000,RES_G=77000;
const resMu=(lt,L)=>{const gj=RES_G*lt.J,ei=RES_E*lt.Iy,b1=Math.PI*lt.beta_x/(2*L)*Math.sqrt(ei/gj),b2=Math.PI**2*RES_E*lt.Cw/(L*L*gj);return lt.omega2*Math.PI/L*Math.sqrt(ei*gj)*(b1+Math.sqrt(1+b2+b1*b1))/1e6;};
// Largest L without any reduction for lateral buckling: 1.15 (1 − 0.28 M/Mu) ≥ 1.
function resPlateau(lt,m){
 const need=.28/(1-1/1.15)*m,ok=L=>resMu(lt,L)>=need;if(!ok(100))return null;
 let a=100,b=200;while(ok(b)&&b<1e6){a=b;b*=2;}if(b>=1e6)return null;
 for(let k=0;k<40;k++){const c=(a+b)/2;if(ok(c))a=c;else b=c;}return a;
}
function resLtbCase(lt,m,phi){
 const over=lt.Mu>.67*m,raw=over?1.15*phi*m*(1-.28*m/lt.Mu):phi*lt.Mu;
 lt.Mr0=lt.Mr0??raw;lt.case=lt.case||(!over?'elastic':raw>=phi*m?'plateau':'inelastic');
 if(lt.L_plateau===undefined)lt.L_plateau=resPlateau(lt,m);
}
function resComplete(d){
 const s=d.section,st=d.props?.steel||{},sh=d.shear,phi=d.phi.s;
 d.girder=d.girder||{A:st.A,z:st.y_top,Ix:st.Ix,S_top:st.S_top,S_bot:st.S_bot,Zx:st.Zx,Iy:st.Iy,J:st.J,Cw:st.Cw,ho:st.h_prime,h:sh.h,Aw:sh.Aw,Acf_top:s.top_width*s.top_thickness,Acf_bot:s.bottom_width*s.bottom_thickness};
 if(sh.tension===undefined)sh.tension=sh.a!=null&&sh.case!=='a';
 if(sh.Vr_no_tension===undefined)sh.Vr_no_tension=phi*sh.Aw*sh.Fcr/1000;
 if(sh.a_max===undefined)sh.a_max=sh.a==null?null:sh.h_w>150?67500*sh.h/sh.h_w**2:3*sh.h;
 if(sh.needs_stiffeners===undefined)sh.needs_stiffeners=sh.h_w>150;
 ['positive','negative'].forEach(k=>{
  const m=d[k];if(!m)return;
  if(m.method==='steel'){m.base=m.rule==='10.10.2.3'?m.Mp:m.My;resLtbCase(m.ltb,m.base,phi);}
  else if(m.method==='elastic')resLtbCase(m.ltb,m.ltb.My,phi);
  const c=d.check[k];
  if(m.frd&&!c.frd_parts&&c.Mf>0){const stress=c.Mf*1e6/(phi*m.frd.S),den=300+1200*m.frd.Acf/m.frd.Aw,lim=1900/Math.sqrt(stress);c.frd_parts={stress,limit_stress:lim,denominator:den,value:1-(m.frd.slenderness-lim)/den};}
 });
 return d;
}
// --- cards: one value per row, a row opens on its calculation ----------------------
// Rows are also kept as plain cells for the copy buttons.
let resTables=new Map();
const rPlain=h=>String(h??'').replace(/<br\s*\/?>/g,' ').replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&').trim();
const rNumCell=v=>v==null||!Number.isFinite(v)?'':String(+v.toPrecision(8)).replace('.',lang==='fr'?',':'.');
const rCopyBtn=id=>`<button type="button" class="rn-copy" data-res-copy="${id}">${t('resCopy')}</button>`;
function rRow(card,o){
 const v=o.v!==undefined?o.v:o.n==null?'—':fmt(o.n,o.d??0),key=`${card}.${o.k||rPlain(o.s||o.l)}`;
 const head=`<span class="rn-l">${o.s?`<b>${rSub(o.s)}</b>`:''}${o.l?`<em>${o.l}</em>`:''}</span><span class="rn-v">${v}</span><span class="rn-u">${o.u||''}</span><span class="rn-c">${o.tag||o.c||''}</span>`;
 if(!o.x)return `<div class="rn-row ${o.cls||''}">${head}<span></span></div>`;
 return `<details class="rn-row ${o.cls||''}" data-rk="${esc(key)}" ${resOpenRows.has(key)?'open':''}><summary>${head}<span class="rn-chev" aria-hidden="true"></span></summary><div class="rn-x">${o.x}</div></details>`;
}
function rCard(id,title,clause,rows,{intro='',foot='',cls=''}={}){
 resTables.set(id,{title,head:[rT('Symbole','Symbol'),rT('Description','Description'),rT('Valeur','Value'),rT('Unité','Unit'),rT('Article','Clause')],rows:rows.filter(o=>!o.sub&&!o.cases).map(o=>[rPlain(rSub(o.s||'')),rPlain(o.l),o.n!==undefined?rNumCell(o.n):rPlain(o.v),rPlain(o.u),rPlain(o.c||o.tag)])});
 return `<section class="rn-card ${cls}"><header><h4>${title}</h4>${clause?`<span>${clause}</span>`:''}${rCopyBtn(id)}</header>${intro}<div class="rn-rows">${rows.map(o=>o.cases?o.cases:o.sub?`<p class="rn-sub">${o.sub}</p>`:rRow(id,o)).join('')}</div>${foot?`<p class="rn-foot">${foot}</p>`:''}</section>`;
}
const rWhy=(...p)=>p.filter(Boolean).map(x=>`<p>${x}</p>`).join('');
// The possible cases side by side, the one that applies marked.
const rCases=list=>`<ol class="rn-cases">${list.map(c=>`<li class="${c.on?'on':''}" ${c.on?'aria-current="true"':''}><b>${c.t}</b><small>${c.c}</small></li>`).join('')}</ol>`;
// --- 1 · geometry and properties ---------------------------------------------------
// Section to scale (thin plates are drawn at least 2.4 px thick).
function resSectionSvg(d){
 const s=d.section,bu=s.built_up,comp=d.kind==='composite'?s.composite:null,W=310,H=330,top0=30,bot0=24,bmax=Math.max(s.top_width,s.bottom_width);
 const slabH=comp?comp.slab_thickness+comp.haunch:0,D=s.depth+slabH,k=Math.min((H-top0-bot0)/D,150/bmax),cx=158,y0=top0+((H-top0-bot0)-D*k)/2,y=z=>y0+z*k,th=v=>Math.max(2.4,v*k);
 let g='';const T=(x,yy,txt,a='middle',c='')=>`<text x="${x.toFixed(1)}" y="${yy.toFixed(1)}" text-anchor="${a}" class="${c}">${txt}</text>`;
 const dimV=(x,a,b,txt,side)=>`<path class="rs-dim" d="M${x},${a.toFixed(1)}V${b.toFixed(1)}M${x-3},${a.toFixed(1)}h6M${x-3},${b.toFixed(1)}h6"/><text transform="translate(${x+(side<0?-5:13)},${((a+b)/2).toFixed(1)}) rotate(-90)" text-anchor="middle">${txt}</text>`;
 const yt=y(slabH),yb=y(D),w=th(s.web_thickness);
 if(comp){
  const bw=Math.min(comp.effective_width*k,232),hb=comp.haunch*k,ts=comp.slab_thickness*k,cut=comp.effective_width*k>232;
  g+=`<rect class="rs-conc" x="${cx-bw/2}" y="${y(0)}" width="${bw}" height="${ts}"/><rect class="rs-conc" x="${cx-s.top_width*k/2}" y="${y(0)+ts}" width="${s.top_width*k}" height="${hb}"/>`;
  if(cut)g+=[-1,1].map(q=>`<path class="rs-cut" d="M${cx+q*bw/2},${y(0)-4}l-4,${(ts+8)/3}l8,${(ts+8)/3}l-4,${(ts+8)/3}"/>`).join('');
  const bars=d.positive?.bars||d.negative?.bars||[];bars.forEach(b=>{for(let q=-4;q<=4;q++)g+=`<circle class="rs-bar" cx="${(cx+q*bw/9.2).toFixed(1)}" cy="${y(b.z).toFixed(1)}" r="1.5"/>`;});
  g+=T(cx,y(0)-9,`b<tspan dy="2" font-size="8">e</tspan><tspan dy="-2"> ${f0(comp.effective_width)}</tspan>`);
 }
 if(bu){
  const a=bu.leg_out*k,b=bu.leg_web*k,q=th(bu.thickness),hw0=yt+bu.gap_top*k,hw1=yb-bu.gap_bottom*k,gauge=(d.classes.gauge??0)*k;
  g+=`<rect class="rs-web" x="${cx-w/2}" y="${hw0}" width="${w}" height="${hw1-hw0}"/>`;
  [[1,yt,1],[-1,yt,1],[1,yb,-1],[-1,yb,-1]].forEach(([sx,yy,sy])=>{const x=cx+sx*w/2;g+=`<path class="rs-steel" d="M${x},${yy}h${sx*a}v${sy*q}h${-sx*(a-q)}v${sy*(b-q)}h${-sx*q}z"/>`;});
  if(gauge)[yt+gauge,yb-gauge].forEach(yy=>{g+=`<path class="rs-rivet" d="M${cx-w/2-13},${yy.toFixed(1)}h${w+26}"/>`;});
  g+=T(cx,(comp?y(0)-22:yt-9),`2 L ${f0(bu.leg_out)}×${f0(bu.leg_web)}×${f1(bu.thickness)}`)+T(cx,yb+16,`2 L ${f0(bu.leg_out)}×${f0(bu.leg_web)}×${f1(bu.thickness)}`);
 }else{
  const tt=th(s.top_thickness),tb=th(s.bottom_thickness);
  g+=`<rect class="rs-web" x="${cx-w/2}" y="${yt}" width="${w}" height="${yb-yt}"/><rect class="rs-steel" x="${cx-s.top_width*k/2}" y="${yt}" width="${s.top_width*k}" height="${tt}"/><rect class="rs-steel" x="${cx-s.bottom_width*k/2}" y="${yb-tb}" width="${s.bottom_width*k}" height="${tb}"/>`;
  g+=(comp?T(cx+s.top_width*k/2+12,yt+3,`${f0(s.top_width)} × ${f1(s.top_thickness)}`,'start'):T(cx,yt-9,`${f0(s.top_width)} × ${f1(s.top_thickness)}`))+T(cx,yb+16,`${f0(s.bottom_width)} × ${f1(s.bottom_thickness)}`);
 }
 const half=Math.max(bmax*k/2,20),xl=cx-half-46,xr=cx+Math.max(half+24,58),h=d.shear.h,zt=bu?(d.classes.gauge??0):s.top_thickness;
 g+=dimV(xl,yt,yb,`d ${f0(s.depth)}`,-1)+dimV(xr,yt+zt*k,yt+(zt+h)*k,`h ${f0(h)}`,1);
 g+=`<path class="rs-lead" d="M${cx+w/2},${(yt+(yb-yt)*.72).toFixed(1)}h16"/>`+T(cx+w/2+19,yt+(yb-yt)*.72+4,`w ${f1(s.web_thickness)}`,'start');
 const m=d.positive,pna=comp&&m?(m.pna==='slab'?m.a:slabH+(m.dc_flange||0)+(m.dc_web||0)):null,na=y(comp?pna??slabH+d.girder.z:d.girder.z);
 g+=`<path class="rs-na" d="M${cx-half-12},${na.toFixed(1)}H${cx+half+8}"/>`+T(cx-half-15,na+4,comp?rT('ANP','PNA'):rT('ANÉ','ENA'),'end','rs-na-t');
 return `<svg class="rn-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(s.name)}">${g}</svg>`;
}
function resDimsCard(d){
 const s=d.section,bu=s.built_up,comp=d.kind==='composite'?s.composite:null,rows=[];
 if(bu){
  const hw=s.depth-bu.gap_top-bu.gap_bottom;
  rows.push({s:'d',l:rT('hauteur, dos à dos des cornières','depth, back to back of angles'),n:s.depth,d:1,u:'mm'},{s:'h<sub>w</sub> × w',l:rT('âme','web plate'),v:`${f1(hw)} × ${f1(s.web_thickness)}`,u:'mm'},{s:'4 L',l:rT('aile horizontale × verticale × t','outstanding × web leg × t'),v:`${f1(bu.leg_out)} × ${f1(bu.leg_web)} × ${f1(bu.thickness)}`,u:'mm'},{s:'e',l:rT('débord des cornières (haut / bas)','angles beyond the web (top / bottom)'),v:`${f1(bu.gap_top)} / ${f1(bu.gap_bottom)}`,u:'mm'},{s:'g',l:rT(`talon à la ligne de rivets${bu.gauge==null?' (trusquinage usuel)':''}`,`heel to the rivet line${bu.gauge==null?' (usual gauge)':''}`),n:d.classes.gauge,d:1,u:'mm'});
 }else rows.push({s:'d',l:rT('hauteur','depth'),n:s.depth,d:1,u:'mm'},{s:'b<sub>t</sub> × t<sub>t</sub>',l:rT('semelle sup.','top flange'),v:`${f1(s.top_width)} × ${f1(s.top_thickness)}`,u:'mm'},{s:'h × w',l:rT('âme','web'),v:`${f1(d.shear.h)} × ${f1(s.web_thickness)}`,u:'mm'},{s:'b<sub>b</sub> × t<sub>b</sub>',l:rT('semelle inf.','bottom flange'),v:`${f1(s.bottom_width)} × ${f1(s.bottom_thickness)}`,u:'mm'});
 if(comp)rows.push({s:'b<sub>e</sub> × t<sub>c</sub>',l:rT('dalle','slab'),v:`${f0(comp.effective_width)} × ${f0(comp.slab_thickness)}`,u:'mm'},{l:rT('gousset (béton non compté)','haunch (concrete not counted)'),n:comp.haunch,u:'mm'},{l:rT('armatures sup. / inf.','bars, top / bottom'),v:`${comp.bar_top} @ ${f0(comp.spacing_top)} / ${comp.bar_bottom} @ ${f0(comp.spacing_bottom)}`,u:'mm'});
 rows.push({sub:rT('Matériaux et coefficients','Materials and factors')},{s:'F<sub>y</sub>',l:rT('acier','steel'),n:d.Fy,u:'MPa'},{s:'E<sub>s</sub> / G<sub>s</sub>',v:`${fmt(RES_E,0)} / ${fmt(RES_G,0)}`,u:'MPa'},{s:'φ<sub>s</sub>',l:rT('flexion et cisaillement','flexure and shear'),n:d.phi.s,d:2,c:'10.5.7'});
 if(comp){const ec=d.props?.composite?.Ec,p=d.positive;rows.push({s:"f′<sub>c</sub> / E<sub>c</sub>",l:rT('béton','concrete'),v:`${f0(comp.fc)} / ${f0(ec)}`,u:'MPa'});if(p.alpha1)rows.push({s:'α<sub>1</sub>',n:p.alpha1,d:3,c:'8.8.3',x:rTex(rEq('\\alpha_1',dec("0.85-0.0015f_c'\\ge 0.67"),rn(p.alpha1,3)))});rows.push({s:'φ<sub>c</sub> / φ<sub>r</sub>',l:rT('béton / armatures','concrete / bars'),v:`${f2(d.phi.c)} / ${f2(d.phi.r)}`,c:'8.4.6 · 10.5.7'},{s:'f<sub>y</sub>',l:rT('armatures','bars'),n:d.fy_bar,u:'MPa'});}
 return rCard('dims',rT('Dimensions et matériaux','Dimensions and materials'),'',rows);
}
const dec=x=>lang==='fr'?x.replace(/(\d)\.(\d)/g,'$1{,}$2'):x;
function resPropsCard(d){
 const s=d.section,g=d.girder,bu=s.built_up,comp=d.kind==='composite'?d.props?.composite:null,yb=s.depth-g.z,rows=[];
 const hw=bu?s.depth-bu.gap_top-bu.gap_bottom:d.shear.h,w=s.web_thickness;
 const area=bu?[`h_w w+4\\,t\\,(a+b-t)`,`${rn(hw,1)}\\times${rn(w,2)}+4\\times${rn(bu.thickness,2)}\\,(${rn(bu.leg_out,1)}+${rn(bu.leg_web,1)}-${rn(bu.thickness,2)})`]:[`b_t t_t+h\\,w+b_b t_b`,`${rn(s.top_width,1)}\\times${rn(s.top_thickness,2)}+${rn(hw,1)}\\times${rn(w,2)}+${rn(s.bottom_width,1)}\\times${rn(s.bottom_thickness,2)}`];
 rows.push({s:'A',l:rT('aire','area'),n:g.A,u:'mm²',x:rTex(rEq('A',...area,rn(g.A)+ru('mm^2')))},
 {s:'ȳ',l:rT('centre de gravité, depuis le bas','centroid, from the bottom'),n:yb,d:1,u:'mm',x:rTex(rEq('\\bar y','\\frac{\\sum A_i y_i}{\\sum A_i}',rn(yb,1)+ru('mm')))},
 {s:'I<sub>x</sub>',l:rT('inertie forte','strong inertia'),n:g.Ix/1e6,d:1,u:'10⁶ mm⁴',x:rTex(rEq('I_x','\\sum\\left(\\frac{b_i t_i^3}{12}+A_i\\,(y_i-\\bar y)^2\\right)',rp(g.Ix,6,1)+ru('mm^4')))},
 {s:'S<sub>sup</sub>',l:rT('module élastique, haut','elastic modulus, top'),n:g.S_top/1e3,d:0,u:'10³ mm³',x:rTex(rEq('S_{sup}','\\frac{I_x}{d-\\bar y}',`\\frac{${rp(g.Ix,6,1)}}{${rn(g.z,1)}}`,rp(g.S_top,3,0)+ru('mm^3')))},
 {s:'S<sub>inf</sub>',l:rT('module élastique, bas','elastic modulus, bottom'),n:g.S_bot/1e3,d:0,u:'10³ mm³',x:rTex(rEq('S_{inf}','\\frac{I_x}{\\bar y}',`\\frac{${rp(g.Ix,6,1)}}{${rn(yb,1)}}`,rp(g.S_bot,3,0)+ru('mm^3')))},
 {s:'Z<sub>x</sub>',l:rT('module plastique','plastic modulus'),n:g.Zx/1e3,d:0,u:'10³ mm³',x:rWhy(rT('Aires de part et d’autre de l’axe qui partage l’aire en deux moitiés.','Areas on both sides of the axis that halves the area.'))+rTex(rEq('Z_x','\\sum A_i\\,|y_i-y_{p}|',rp(g.Zx,3,0)+ru('mm^3')))},
 {s:'I<sub>y</sub>',l:rT('inertie faible','weak inertia'),n:g.Iy/1e6,d:2,u:'10⁶ mm⁴'},
 {s:'J',l:rT('torsion','torsion'),n:g.J/1e3,d:1,u:'10³ mm⁴',x:rWhy(bu?rT('Âme et ailes des cornières comptées séparément (pièces non solidaires en torsion) : borne inférieure, prudente.','Web and angle legs counted separately (parts not acting together in torsion): lower bound, on the safe side.'):'')+rTex(rEq('J','\\sum\\frac{b_i t_i^3}{3}',rp(g.J,3,1)+ru('mm^4')))},
 {s:'C<sub>w</sub>',l:rT('gauchissement','warping'),n:g.Cw/1e12,d:2,u:'10¹² mm⁶',x:rTex(rEq('C_w','h_o^2\\,\\frac{I_{yc}I_{yt}}{I_{yc}+I_{yt}}',rp(g.Cw,12,2)+ru('mm^6')))+rWhy(rT(`h<sub>o</sub> = ${f1(g.ho)} mm entre les centres de gravité des semelles.`,`h<sub>o</sub> = ${f1(g.ho)} mm between the flange centroids.`))});
 if(comp){
  const c3=comp['3n'],c1=comp['1n'],neg=comp.negative,ec=comp.Ec;
  rows.push({sub:rT('Section mixte','Composite section')},{s:'n',l:'E<sub>s</sub>/E<sub>c</sub>',n:comp.n,d:2,x:rTex(rEq('n','\\frac{E_s}{E_c}',`\\frac{${rn(RES_E)}}{${rn(ec)}}`,rn(comp.n,2)))},{s:'I',l:'3n',n:c3.I/1e6,u:'10⁶ mm⁴'},{s:'S<sub>inf</sub>',l:'3n',n:c3.S.S5/1e3,u:'10³ mm³'},{s:'I',l:'1n',n:c1.I/1e6,u:'10⁶ mm⁴'},{s:'S<sub>inf</sub>',l:'1n',n:c1.S.S5/1e3,u:'10³ mm³'});
  if(d.negative&&neg)rows.push({s:'I′',l:rT('fissurée, acier + armatures (M−)','cracked, steel + bars (M−)'),n:neg.I/1e6,u:'10⁶ mm⁴'},{s:'S′<sub>inf</sub>',l:rT('fissurée','cracked'),n:neg.S.S5/1e3,u:'10³ mm³'});
 }
 return rCard('props',rT('Propriétés de section','Section properties'),comp?rT('acier seul, puis mixte','steel alone, then composite'):rT('section brute','gross section'),rows);
}
function resClassCard(d){
 const cl=d.classes,lim=cl.limits,root=Math.sqrt(d.Fy),leg=cl.flange_basis==='leg/t',basis=leg?'a/t':'b/2t',web=cl.web_basis==='h/w'?'h/w':'2d<sub>c</sub>/w';
 const lines=[[rT('Semelle sup.','Top flange'),basis,cl.top_flange,lim.flange],[rT('Semelle inf.','Bottom flange'),basis,cl.bottom_flange,lim.flange]];
 const two=cl.web.negative&&Math.abs(cl.web.negative.ratio-cl.web.positive.ratio)>1e-6;
 lines.push([rT('Âme','Web')+(two?' M+':''),web,cl.web.positive,lim.web]);if(two)lines.push([rT('Âme','Web')+' M−',web,cl.web.negative,lim.web]);
 resTables.set('class',{title:rT('Classe de la section (10.9.2)','Section class (10.9.2)'),head:[rT('Élément','Element'),rT('Élancement','Slenderness'),rT('Valeur','Value'),rT('Limite cl. 1','Limit cl. 1'),rT('Limite cl. 2','Limit cl. 2'),rT('Limite cl. 3','Limit cl. 3'),rT('Classe','Class')],rows:lines.map(([a,b,v,l])=>[a,rPlain(b),rNumCell(v.ratio),...l.map(rNumCell),String(v.class)])});
 const flange=Math.max(cl.top_flange.class,cl.bottom_flange.class),w=cl.web.positive.class,key=k=>{const c=cl[k];const wk=cl.web[k].class;return wk>flange?rT('par l’âme','by the web'):wk<flange?rT('par les semelles','by the flanges'):rT('semelles et âme','flanges and web');};
 const badge=(k,l)=>cl[k]==null?'':`<span class="rn-class c${cl[k]}"><small>${l}</small><b>${t('resClass')} ${cl[k]}</b><em>${key(k)}</em></span>`;
 const c4=w===4&&flange<4&&d.kind==='steel',x=rWhy(rT('La classe de la section est la plus défavorable de ses éléments comprimés (10.9.2.1, sans effort axial).','The class is that of the worst element in compression (10.9.2.1, no axial load).'),
  leg?rT('Aile horizontale de la cornière prise en entier (10.9.2.2 b); paire de cornières en contact continu avec l’âme (tableau 10.3).','Outstanding leg of the angle at its full width (10.9.2.2 b); pair of angles in continuous contact with the web (Table 10.3).'):rT('Semelles : demi-largeur b/2 (10.9.2.2 c).','Flanges: half width b/2 (10.9.2.2 c).'),
  cl.h_basis==='rivets'?rT('Âme : h entre les lignes de rivets les plus proches (10.9.2.3 c).','Web: h between the nearest rivet lines (10.9.2.3 c).'):rT('Âme : h libre entre les semelles (10.9.2.3).','Web: clear h between the flanges (10.9.2.3).'),
  cl.web_basis==='h/w'?rT('Section mixte : âme classée sur h/w.','Composite section: web graded on h/w.'):rT('Poutre seule : h remplacé par 2d<sub>c</sub>, d<sub>c</sub> = hauteur d’âme comprimée élastique (10.10.2.1, 10.10.3.1).','Girder alone: h replaced by 2d<sub>c</sub>, d<sub>c</sub> = elastic depth of web in compression (10.10.2.1, 10.10.3.1).'))
  +rTex(rEq(`\\text{${rT('semelle','flange')}}`,`\\frac{145}{\\sqrt{F_y}},\\ \\frac{170}{\\sqrt{F_y}},\\ \\frac{250}{\\sqrt{F_y}}`,lim.flange.map(v=>rn(v,1)).join('\\,;\\ ')))+rTex(rEq(`\\text{${rT('âme','web')}}`,`\\frac{1100}{\\sqrt{F_y}},\\ \\frac{1700}{\\sqrt{F_y}},\\ \\frac{1900}{\\sqrt{F_y}}`,lim.web.map(v=>rn(v,1)).join('\\,;\\ ')));
 return `<section class="rn-card rn-wide"><header><h4>${rT('Classe de la section','Section class')}</h4><span>10.9.2 · ${rT('tableau','Table')} 10.3</span>${rCopyBtn('class')}</header><div class="rn-class-body"><div class="rn-scroll"><table class="rn-table"><thead><tr><th>${rT('Élément','Element')}</th><th>${rT('Élancement','Slenderness')}</th><th>${rT('Valeur','Value')}</th><th>${rT('Classe','Class')} 1</th><th>${rT('Classe','Class')} 2</th><th>${rT('Classe','Class')} 3</th><th>${rT('Classe','Class')} 4</th></tr></thead><tbody>${lines.map(([a,b,v,l])=>`<tr><th>${a}</th><td>${b}</td><td class="val">${f1(v.ratio)}</td>${l.map((q,i)=>`<td class="${v.class===i+1?'hit':v.class>i+1?'past':''}">≤ ${f1(q)}</td>`).join('')}<td class="${v.class===4?'hit c4':''}">&gt; ${f1(l[2])}</td></tr>`).join('')}</tbody></table></div><div class="rn-classes">${badge('positive','M+')}${badge('negative','M−')}</div></div>
 ${rRow('class',{k:'why',l:rT('Règles et limites utilisées','Rules and limits used'),v:'',x})}${c4?`<p class="rn-foot">${rT('Âme de classe 4, semelles de classe 3 ou mieux : M<sub>r</sub> se calcule sur le module élastique S, puis F<sub>rd</sub> le réduit (10.10.4.4).','Class 4 web, flanges of class 3 or better: M<sub>r</sub> uses the elastic modulus S, then F<sub>rd</sub> reduces it (10.10.4.4).')}</p>`:''}</section>`;
}
function resGeoHtml(d){
 const i=d.section_index,slab=resSlab(model.sections[i]),kind=resType(i);
 const type=`<div class="rn-type"><span>${t('resVerifyAs')}</span><div class="segmented small" role="group" aria-label="${esc(t('resVerifyAs'))}">${[['composite','resTypeComposite'],['steel','resTypeSteel']].map(([k,l])=>`<button type="button" data-res-kind="${k}" data-sec="${i}" class="${kind===k?'active':''}" aria-pressed="${kind===k}" ${k==='composite'&&!slab?'disabled':''} title="${esc(t('resTypesHelp'))}">${t(l)}</button>`).join('')}</div>${slab?'':`<button type="button" class="text-button" data-res-slab="${i}">${t('resDefineSlab')}</button>`}</div>`;
 return `<div class="rn-geo"><figure class="rn-card rn-fig"><figcaption><b>${esc(d.section.name)}</b><small>${t(d.section.built_up?'resInRiveted':'resInI')} · mm</small></figcaption>${resSectionSvg(d)}${type}</figure>${resDimsCard(d)}${resPropsCard(d)}${resClassCard(d)}</div>`;
}
// --- 2 · effects at the station -------------------------------------------------------
function resLoadsHtml(d){
 const st=d.stages;if(!st)return '';
 const comp=d.kind==='composite',e=d.effects?.effects||'both',c=d.check,S=rT('acier seul','steel alone');
 const rows=[[rT('Poids propre','Self-weight'),S,'self_weight',e==='live'],[rT('Permanentes « poutre seule »','“Girder alone” permanent'),S,'dead_steel',e==='live'],[rT('Autres permanentes','Other permanent'),comp?rT('mixte 3n','composite 3n'):S,'dead_3n',e==='live'],[rT('Surcharge, enveloppe max','Live, max envelope'),comp?rT('mixte 1n','composite 1n'):S,'live_max',e==='dead'],[rT('Surcharge, enveloppe min','Live, min envelope'),comp?rT('mixte 1n','composite 1n'):S,'live_min',e==='dead']];
 const used=[['M<sub>f</sub>+',c.positive.Mf,null],...(c.negative?[['M<sub>f</sub>−',c.negative.Mf,null]]:[]),['V<sub>f</sub>',null,c.shear.Vf]];
 resTables.set('loads',{title:rT(`Sollicitations pondérées à x = ${fmt(d.x,2)} m`,`Factored effects at x = ${fmt(d.x,2)} m`),head:[rT('Étape','Stage'),rT('Reprise par','Carried by'),'M (kN·m)','V (kN)'],rows:rows.map(([a,b,k])=>[a,b,rNumCell(st.M[k]),rNumCell(st.V[k])]).concat(used.map(([a,m,v])=>[rPlain(a),rT('retenu','used'),m==null?'':rNumCell(m),v==null?'':rNumCell(v)]))});
 return `<section class="rn-card"><header><h4>${rT('Sollicitations pondérées','Factored effects')} · x = ${fmt(d.x,2)} m</h4><span>${esc(resEffName(e))}</span>${rCopyBtn('loads')}</header><div class="rn-scroll"><table class="rn-table rn-loads"><thead><tr><th>${rT('Étape de chargement','Load stage')}</th><th>${rT('Reprise par','Carried by')}</th><th>M <small>kN·m</small></th><th>V <small>kN</small></th></tr></thead><tbody>${rows.map(([a,b,k,dim])=>`<tr class="${dim?'dim':''}"><th>${a}</th><td>${dim?rT('non retenu','not used'):b}</td><td class="val">${f1(st.M[k])}</td><td class="val">${f1(st.V[k])}</td></tr>`).join('')}</tbody><tfoot>${used.map(([a,m,v])=>`<tr><th>${a}</th><td>${rT('retenu','used')}</td><td class="val">${m==null?'':f1(m)}</td><td class="val">${v==null?'':f1(v)}</td></tr>`).join('')}</tfoot></table></div><p class="rn-foot">${rT('M<sub>f</sub> et V<sub>f</sub> viennent des enveloppes : ils ne sont pas forcément simultanés (prudent pour l’interaction V-M).','M<sub>f</sub> and V<sub>f</sub> come from the envelopes: not necessarily concurrent (safe for the V-M interaction).')}</p></section>`;
}
// --- 3 · resistance ---------------------------------------------------------------------
function resSummaryCard(d){
 const c=d.check,rows=[];
 const line=(sign,label)=>{const k=c[sign];if(k)rows.push([label,'M<sub>f</sub>',k.Mf,'M<sub>r</sub>',k.Mr,'kN·m',k.ratio]);};
 line('positive',rT('Moment M+','Moment M+'));line('negative',rT('Moment M−','Moment M−'));
 rows.push([t('resShear'),'V<sub>f</sub>',c.shear.Vf,'V<sub>r</sub>',c.shear.Vr,'kN',c.shear.ratio]);
 if(c.interaction)rows.push([rT('Interaction V-M','V-M interaction'),'',null,'',null,'',c.interaction.value]);
 resTables.set('checks',{title:rT(`Vérifications à x = ${fmt(d.x,2)} m`,`Checks at x = ${fmt(d.x,2)} m`),head:[rT('Vérification','Check'),rT('Effort','Effect'),rT('Résistance','Resistance'),rT('Unité','Unit'),'D/C','' ],rows:rows.map(r=>[rPlain(r[0]),rNumCell(r[2]),rNumCell(r[4]),r[5],rNumCell(r[6]),r[6]==null?'':t(r[6]<=1?'resOk':'resNg')])});
 return `<section class="rn-card rn-wide rn-checks"><header><h4>${rT('Vérifications à la station','Checks at the station')}</h4><span>x = ${fmt(d.x,2)} m</span>${rCopyBtn('checks')}</header><div class="rn-scroll"><table class="rn-table"><thead><tr><th>${rT('Vérification','Check')}</th><th>${rT('Effort pondéré','Factored effect')}</th><th>${rT('Résistance','Resistance')}</th><th class="wide">D/C</th><th></th></tr></thead><tbody>${rows.map(([a,s1,v1,s2,v2,u,r])=>`<tr><th>${a}</th><td class="val">${v1==null?'—':`<i>${s1}</i> ${fmt(v1,0)} <small>${u}</small>`}</td><td class="val">${v2==null?'≤ 1':`<i>${s2}</i> ${fmt(v2,0)} <small>${u}</small>`}</td><td class="wide"><div><span class="rn-meter ${resState(r)}"><i style="width:${r==null?0:Math.min(100,r/1.5*100).toFixed(1)}%"></i></span><strong class="${resState(r)}">${resPct(r)}</strong></div></td><td>${resTag(r)}</td></tr>`).join('')}</tbody></table></div></section>`;
}
// Lateral-torsional buckling: rows shared by the girder alone and class 3-4 composite M−.
function resLtbRows(m,lt,base,sym,phi){
 const g=lt.segment,ratio=lt.Mu/base,dsym=lt.beta_x&&Math.abs(lt.beta_x)>1;
 const muX=rTex(rEq('B_1',`\\frac{\\pi\\beta_x}{2L}\\sqrt{\\frac{E_s I_y}{G_s J}}`,rn(lt.B1,4)))+rTex(rEq('B_2',`\\frac{\\pi^2 E_s C_w}{L^2 G_s J}`,rn(lt.B2,2)))+rTex(rEq('M_u',`\\frac{\\omega_2\\pi}{L}\\sqrt{E_s I_y G_s J}\\left(B_1+\\sqrt{1+B_2+B_1^2}\\right)`,`\\frac{${rn(lt.omega2,2)}\\,\\pi}{${rn(lt.L)}}\\sqrt{${rn(RES_E)}\\cdot ${rp(lt.Iy,6,2)}\\cdot ${rn(RES_G)}\\cdot ${rp(lt.J,3,1)}}\\\\&\\qquad\\times\\left(${rn(lt.B1,3)}+\\sqrt{1+${rn(lt.B2,1)}+${rn(lt.B1**2,3)}}\\right)`,rn(lt.Mu)+ru('kN\\cdot m')));
 const rows=[{sub:rT('Déversement de la semelle comprimée','Lateral-torsional buckling of the compression flange')},
 {s:'L',l:g?rT(`segment non retenu, x = ${fmt(g.x0,2)} à ${fmt(g.x1,2)} m`,`unbraced segment, x = ${fmt(g.x0,2)} to ${fmt(g.x1,2)} m`):rT('longueur non retenue','unbraced length'),n:lt.L,u:'mm',c:'10.10.2.3'},
 {s:'ω<sub>2</sub>',l:g?rT('gradient de moment','moment gradient'):rT('pris égal à 1 (prudent)','taken as 1 (safe)'),n:lt.omega2,d:3,c:'10.10.2.3',x:g?rTex(rEq('\\omega_2','\\frac{4M_{max}}{\\sqrt{M_{max}^2+4M_a^2+7M_b^2+4M_c^2}}\\le '+dec('2.5'),`\\frac{4\\times${rn(Math.abs(g.Mmax))}}{\\sqrt{${rn(Math.abs(g.Mmax))}^2+4\\cdot ${rn(Math.abs(g.Ma))}^2+7\\cdot ${rn(Math.abs(g.Mb))}^2+4\\cdot ${rn(Math.abs(g.Mc))}^2}}`,rn(lt.omega2,3)))+rWhy(rT('M<sub>a</sub>, M<sub>b</sub>, M<sub>c</sub> : moments pondérés au quart, au milieu et aux trois quarts du segment (kN·m).','M<sub>a</sub>, M<sub>b</sub>, M<sub>c</sub>: factored moments at the quarter, mid and three-quarter points of the segment (kN·m).')):rWhy(rT('Choisissez « calculé » plus haut pour tenir compte de la forme du diagramme des moments.','Choose “computed” above to take the shape of the moment diagram into account.'))},
 ...(dsym?[{s:'β<sub>x</sub>',l:rT('asymétrie','monosymmetry'),n:lt.beta_x,d:1,u:'mm',c:'C10.10.2.3',x:rTex(rEq('\\beta_x',dec('0.9')+'\\,h_o\\left(\\frac{2I_{yc}}{I_y}-1\\right)\\left[1-\\left(\\frac{I_y}{I_x}\\right)^2\\right]',rn(lt.beta_x,1)+ru('mm')))}]:[]),
 {s:'M<sub>u</sub>',l:rT('moment critique élastique','critical elastic moment'),n:lt.Mu,u:'kN·m',c:'10.10.2.3',x:muX}];
 const cond=v=>`${rTexIn(v)}`,M=sym;
 rows.push({cases:rCases([{t:rT('Aucune réduction','No reduction'),c:cond(`M_u\\ge ${dec('2.15')}\\,${M}`),on:lt.case==='plateau'},{t:rT('Déversement inélastique','Inelastic buckling'),c:cond(`${dec('0.67')}\\,${M}<M_u<${dec('2.15')}\\,${M}`),on:lt.case==='inelastic'},{t:rT('Déversement élastique','Elastic buckling'),c:cond(`M_u\\le ${dec('0.67')}\\,${M}`),on:lt.case==='elastic'}])});
 rows.push({s:`M<sub>u</sub>/${M.replace(/_(\w)/,'<sub>$1</sub>')}`,l:rT('décide du cas','decides the case'),n:ratio,d:2,x:rWhy(rT(`M<sub>u</sub> dépasse ${fmt(.67,2)} fois ${M.replace(/_(\w)/,'<sub>$1</sub>')} : formule a), plafonnée à φ<sub>s</sub>${M.replace(/_(\w)/,'<sub>$1</sub>')}. Le plafond est atteint dès que M<sub>u</sub> ≥ ${fmt(2.15,2)} fois ce moment. Sinon, formule b) M<sub>r</sub> = φ<sub>s</sub>M<sub>u</sub>.`,`When M<sub>u</sub> exceeds ${fmt(.67,2)} times ${M.replace(/_(\w)/,'<sub>$1</sub>')}: formula a), capped at φ<sub>s</sub>${M.replace(/_(\w)/,'<sub>$1</sub>')}. The cap is reached once M<sub>u</sub> ≥ ${fmt(2.15,2)} times that moment. Otherwise formula b) M<sub>r</sub> = φ<sub>s</sub>M<sub>u</sub>.`))});
 if(lt.L_plateau)rows.push({s:'L<sub>max</sub>',l:rT('sans aucune réduction (même ω₂)','without any reduction (same ω₂)'),n:lt.L_plateau,u:'mm',tag:lt.L<=lt.L_plateau?`<span class="res-tag ok">L ≤ L<sub>max</sub></span>`:`<span class="res-tag ng">L &gt; L<sub>max</sub></span>`,x:rWhy(rT('Plus grande longueur non retenue pour laquelle M<sub>r</sub> garde sa valeur maximale. Au-delà, le déversement commence à réduire M<sub>r</sub>.','Largest unbraced length for which M<sub>r</sub> keeps its full value. Beyond it, lateral buckling starts to reduce M<sub>r</sub>.'))});
 return rows;
}
function resLtbResult(lt,base,sym,phi){
 return lt.case==='elastic'?rEq('M_r','\\phi_s M_u',`${rn(phi,2)}\\times${rn(lt.Mu)}`,rn(lt.Mr0)+ru('kN\\cdot m'))
 :rEq('M_r',`${dec('1.15')}\\,\\phi_s ${sym}\\left(1-\\frac{${dec('0.28')}\\,${sym}}{M_u}\\right)\\le\\phi_s ${sym}`,`${dec('1.15')}\\times${rn(phi,2)}\\times${rn(base)}\\left(1-\\frac{${dec('0.28')}\\times${rn(base)}}{${rn(lt.Mu)}}\\right)=${rn(lt.Mr0)}`,(lt.case==='plateau'?`\\phi_s ${sym}=`:'')+rn(Math.min(lt.Mr0,phi*base))+ru('kN\\cdot m'));
}
function rTail(k){return [{s:'M<sub>f</sub>',l:rT('effort pondéré','factored effect'),n:k.Mf,u:'kN·m'},{s:'M<sub>f</sub>/M<sub>r</sub>',l:'D/C',v:resPct(k.ratio),n:k.ratio==null?undefined:k.ratio,tag:resTag(k.ratio),cls:`total ${resState(k.ratio)}`,k:'dc'}].map(o=>o.k==='dc'?{...o,v:resPct(k.ratio)}:o);}
function resSteelMoment(sign,d){
 const m=d[sign],k=d.check[sign],g=d.girder,phi=d.phi.s,plastic=m.rule==='10.10.2.3',sym=plastic?'M_p':'M_y',lt=m.ltb,rows=[],cl=d.classes,fl=Math.max(cl.top_flange.class,cl.bottom_flange.class);
 const S=Math.min(m.S_top,m.S_bot);
 rows.push({cases:rCases([{t:rT('Classe 1 ou 2','Class 1 or 2'),c:rTexIn('M_p=Z_xF_y'),on:plastic},{t:rT('Classe 3','Class 3'),c:rTexIn('M_y=S_xF_y'),on:!plastic&&m.class===3},{t:rT('Classe 4','Class 4'),c:rTexIn(fl===4?'M_y=S_eF_y':'M_y=S_xF_y,\\ F_{rd}'),on:m.class===4}])});
 if(plastic)rows.push({s:'M<sub>p</sub>',l:rT('moment plastique','plastic moment'),n:m.Mp,u:'kN·m',c:'10.10.2.2',x:rTex(rEq('M_p','Z_x F_y',`${rp(m.Zx,3,0)}\\times${rn(d.Fy)}`,rn(m.Mp)+ru('kN\\cdot m')))});
 else rows.push({s:'M<sub>y</sub>',l:rT('moment élastique','yield moment'),n:m.My,u:'kN·m',c:'10.10.3.2',x:rWhy(rT('Première plastification : le plus petit des modules haut et bas.','First yield: the smaller of the top and bottom moduli.'),m.effective_width?rT(`Semelle comprimée de classe 4 : module effectif S<sub>e</sub> avec une largeur de ${f0(m.effective_width)} mm (10.10.3.4 b).`,`Class 4 compression flange: effective modulus S<sub>e</sub> with a width of ${f0(m.effective_width)} mm (10.10.3.4 b).`):'')+rTex(rEq('M_y',m.effective_width?'S_e F_y':'S_x F_y',`${rp(S,3,0)}\\times${rn(d.Fy)}`,rn(m.My)+ru('kN\\cdot m')))});
 rows.push(...resLtbRows(m,lt,m.base,sym,phi));
 rows.push({s:'M<sub>r</sub>',l:rT(lt.case==='plateau'?'plafond φ<sub>s</sub>M, sans réduction':'réduit par le déversement',lt.case==='plateau'?'cap φ<sub>s</sub>M, no reduction':'reduced by lateral buckling'),n:m.Mr,u:'kN·m',c:m.rule,cls:'strong',x:rTex(resLtbResult(lt,m.base,sym,phi))});
 if(m.frd){
  const fr=m.frd,p=k.frd_parts,on=p&&k.Frd<1;
  rows.push({sub:rT('Âme élancée : le moment passe en partie de l’âme à la semelle','Slender web: part of the moment moves from the web to the flange')});
  if(p){
   rows.push({s:'σ<sub>f</sub>',l:rT('contrainte de la semelle comprimée, M<sub>f</sub>/(φ<sub>s</sub>S)','stress in the compression flange, M<sub>f</sub>/(φ<sub>s</sub>S)'),n:p.stress,d:1,u:'MPa',c:'10.10.4.4'},
   {s:'2d<sub>c</sub>/w',l:rT(`${on?'dépasse':'ne dépasse pas'} 1900/√σ<sub>f</sub> = ${f1(p.limit_stress)}`,`${on?'exceeds':'does not exceed'} 1900/√σ<sub>f</sub> = ${f1(p.limit_stress)}`),n:fr.slenderness,d:1,tag:`<span class="rn-note">${on?rT('F<sub>rd</sub> s’applique','F<sub>rd</sub> applies'):rT('F<sub>rd</sub> = 1','F<sub>rd</sub> = 1')}</span>`},
   {s:'A<sub>cf</sub>/A<sub>w</sub>',l:rT(d.section.built_up?'2 cornières comprimées / âme':'semelle comprimée / âme',d.section.built_up?'2 angles in compression / web':'compression flange / web'),n:fr.Acf/fr.Aw,d:3,x:rTex(rEq('\\frac{A_{cf}}{A_w}',`\\frac{${rn(fr.Acf)}}{${rn(fr.Aw)}}`,rn(fr.Acf/fr.Aw,3)))},
   {s:'F<sub>rd</sub>',l:rT('facteur de réduction','reduction factor'),n:k.Frd,d:3,c:'10.10.4.4',cls:'strong',x:rTex(rEq('F_{rd}','1-\\frac{\\dfrac{2d_c}{w}-\\dfrac{1900}{\\sqrt{M_f/(\\phi_s S)}}}{300+1200\\,\\dfrac{A_{cf}}{A_w}}\\le 1',`1-\\frac{${rn(fr.slenderness,1)}-${rn(p.limit_stress,1)}}{300+1200\\times${rn(fr.Acf/fr.Aw,3)}}=1-\\frac{${rn(fr.slenderness-p.limit_stress,1)}}{${rn(p.denominator,0)}}`,rn(k.Frd,3)))+rWhy(rT('F<sub>rd</sub> dépend du moment M<sub>f</sub> de la station : plus la semelle est sollicitée, plus il baisse.','F<sub>rd</sub> depends on the moment M<sub>f</sub> of the station: the more the flange is stressed, the lower it gets.'))});
  }else rows.push({s:'F<sub>rd</sub>',l:rT('aucun moment à cette station','no moment at this station'),v:'1',c:'10.10.4.4'});
  rows.push({s:'F<sub>rd</sub>M<sub>r</sub>',l:rT('résistance finale','final resistance'),n:k.Mr,u:'kN·m',cls:'strong',x:rTex(rEq('M_r\'','F_{rd}\\,M_r',`${rn(k.Frd??1,3)}\\times${rn(m.Mr)}`,rn(k.Mr)+ru('kN\\cdot m')))});
 }
 rows.push(...rTail(k));
 return rCard(sign,sign==='positive'?rT('Moment positif M+','Positive moment M+'):rT('Moment négatif M−','Negative moment M−'),m.rule,rows,{foot:sign==='positive'?rT('Semelle supérieure comprimée.','Top flange in compression.'):rT('Semelle inférieure comprimée.','Bottom flange in compression.')});
}
function resCompositePos(d){
 const m=d.positive,k=d.check.positive,e=m.e,c=d.section.composite,phi=d.phi,rows=[],fig=m.rule==='10.11.6.2.2',slab=m.pna==='slab';
 const Asc=d.girder.A;
 rows.push({s:'C<sub>c,max</sub>',l:rT('dalle entièrement comprimée','slab fully in compression'),n:m.Cc_full,u:'kN',c:'10.11.5.2.2',x:rTex(rEq('C_c',"\\alpha_1\\phi_c b_e t_c f'_c",`${rn(m.alpha1,3)}\\times${rn(phi.c,2)}\\times${rn(c.effective_width)}\\times${rn(c.slab_thickness)}\\times${rn(c.fc)}`,rn(m.Cc_full)+ru('kN')))},
 {s:'C<sub>r</sub>',l:rT('deux lits d’armatures','both bar layers'),n:m.Cr,u:'kN',x:rTex(rEq('C_r','\\phi_r A_r f_y',`${rn(phi.r,2)}\\times${rn(m.bars.reduce((s,b)=>s+b.area,0))}\\times${rn(d.fy_bar)}`,rn(m.Cr)+ru('kN')))},
 {s:'C<sub>1</sub>',l:'C<sub>c</sub> + C<sub>r</sub>',n:m.C1,u:'kN'},{s:'C<sub>2</sub>',l:rT('acier entièrement tendu','steel fully in tension'),n:m.C2,u:'kN',x:rTex(rEq('C_2','\\phi_s A_s F_y',`${rn(phi.s,2)}\\times${rn(Asc)}\\times${rn(d.Fy)}`,rn(m.C2)+ru('kN')))},
 {cases:rCases([{t:rT('Axe neutre dans la dalle','Neutral axis in the slab'),c:rTexIn('C_1\\ge C_2'),on:slab},{t:rT('Axe neutre dans l’acier','Neutral axis in the steel'),c:rTexIn('C_1<C_2'),on:!slab&&!fig},{t:rT('Âme comprimée limitée','Compressed web limited'),c:rTexIn('d_c>850\\,w/\\sqrt{F_y}'),on:fig}])});
 if(slab)rows.push({s:'a',l:rT('bloc comprimé','compression block'),n:m.a,d:1,u:'mm',c:'10.11.5.2.3',x:rTex(rEq('a',"\\frac{C_2-\\phi_r A_r f_y}{\\alpha_1\\phi_c b_e f'_c}",rn(m.a,1)+ru('mm')))},{s:'C<sub>c</sub>',l:rT('béton comprimé','concrete in compression'),n:m.Cc,u:'kN'});
 else rows.push({s:'d<sub>c</sub>',l:rT(`acier comprimé : semelle ${f1(m.dc_flange)} mm, âme ${f1(m.dc_web)} mm`,`steel in compression: flange ${f1(m.dc_flange)} mm, web ${f1(m.dc_web)} mm`),n:(m.dc_flange||0)+(m.dc_web||0),d:1,u:'mm',x:rWhy(rT(`Âme comprimée ${f1(m.dc_web)} mm, limite 850 w/√F<sub>y</sub> = ${f1(m.web_limit)} mm : ${fig?'dépassée, bloc de la figure 10.8 (10.11.6.2.2)':'respectée, répartition entièrement plastique'}.`,`Compressed web ${f1(m.dc_web)} mm, limit 850 w/√F<sub>y</sub> = ${f1(m.web_limit)} mm: ${fig?'exceeded, block of Figure 10.8 (10.11.6.2.2)':'met, fully plastic distribution'}.`))},{s:'C<sub>s</sub>',l:rT('acier comprimé','steel in compression'),n:m.Cs,u:'kN',c:m.rule,x:fig?'':rTex(rEq('C_s','\\frac{C_2-C_1}{2}',`\\frac{${rn(m.C2)}-${rn(m.C1)}}{2}`,rn(m.Cs)+ru('kN')))});
 rows.push({s:'e<sub>c</sub>',l:rT('bras de levier de la dalle','lever arm of the slab'),n:e.Cc,u:'mm',x:rWhy(rT(`Bras mesurés depuis le centre de l’acier tendu : armatures ${f0(e.Cr_top)} et ${f0(e.Cr_bottom)} mm${e.Cs!==undefined?`, acier comprimé ${f0(e.Cs)} mm`:''}.`,`Arms from the centre of the steel in tension: bars ${f0(e.Cr_top)} and ${f0(e.Cr_bottom)} mm${e.Cs!==undefined?`, steel in compression ${f0(e.Cs)} mm`:''}.`))},
 {s:'M<sub>r</sub>',l:rT('résistance','resistance'),n:m.Mr,u:'kN·m',c:m.rule,cls:'strong',x:rTex(rEq('M_r',e.Cs!==undefined?'C_c e_c+C_r e_r+C_s e_s':'C_c e_c+C_r e_r',`${rn(m.Cc)}\\times${rn(e.Cc)}+${m.bars.map(b=>`${rn(b.C,1)}\\times${rn(e['Cr_'+b.layer])}`).join('+')}${e.Cs!==undefined?`+${rn(m.Cs)}\\times${rn(e.Cs)}`:''}`,rn(m.Mr)+ru('kN\\cdot m')))},...rTail(k));
 return rCard('positive',rT('Moment positif M+','Positive moment M+'),m.rule,rows,{foot:[rT('Semelle comprimée retenue par la dalle : pas de déversement. F<sub>rd</sub> ne s’applique pas en section mixte.','Compression flange held by the slab: no lateral buckling. F<sub>rd</sub> does not apply to a composite section.'),m.class4?rT('Classe 4 : règles de la classe 3 appliquées, à confirmer.','Class 4: class 3 rules applied, to be confirmed.'):''].join(' ')});
}
function resCompositeNeg(d){
 const m=d.negative,k=d.check.negative,phi=d.phi,rows=[],plastic=m.method==='plastic',e=m.e;
 const area=m.bars.reduce((s,b)=>s+b.area,0);
 rows.push({cases:rCases([{t:rT('Classe 1 ou 2','Class 1 or 2'),c:rT('répartition plastique','plastic distribution'),on:plastic},{t:rT('Classe 3 ou 4','Class 3 or 4'),c:rT('contraintes élastiques','elastic stresses'),on:!plastic}])},
 {s:'T<sub>r</sub>',l:rT('armatures tendues','bars in tension'),n:m.Tr,u:'kN',x:rTex(rEq('T_r','\\phi_r A_r f_y',`${rn(phi.r,2)}\\times${rn(area)}\\times${rn(d.fy_bar)}`,rn(m.Tr)+ru('kN')))});
 if(plastic)rows.push({s:'T<sub>s</sub>',l:rT('acier tendu','steel in tension'),n:m.Ts,u:'kN',c:'10.11.5.3.1',x:rTex(rEq('T_s','\\frac{\\phi_s A_s F_y-T_r}{2}',`\\frac{${rn(phi.s,2)}\\times${rn(d.girder.A)}\\times${rn(d.Fy)}\\cdot 10^{-3}-${rn(m.Tr)}}{2}`,rn(m.Ts)+ru('kN')))},{s:'C<sub>s</sub>',l:rT('acier comprimé, T<sub>s</sub> + T<sub>r</sub>','steel in compression, T<sub>s</sub> + T<sub>r</sub>'),n:m.Cs,u:'kN'},{s:'e<sub>r</sub>',l:rT('bras des armatures (sup. / inf.)','bar arms (top / bottom)'),v:`${f0(e.Tr_top)} / ${f0(e.Tr_bottom)}`,u:'mm'},{s:'e<sub>s</sub>',l:rT('bras de l’acier tendu','arm of the steel in tension'),n:e.Ts,u:'mm'},{s:'M<sub>r</sub>',l:rT('résistance','resistance'),n:m.Mr,u:'kN·m',c:m.rule,cls:'strong',x:rTex(rEq('M_r','T_r e_r+T_s e_s',`${m.bars.map(b=>`${rn(b.T,1)}\\times${rn(e['Tr_'+b.layer])}`).join('+')}+${rn(m.Ts)}\\times${rn(e.Ts)}`,rn(m.Mr)+ru('kN\\cdot m')))});
 else{
  const S=m.S,lt=m.ltb;
  rows.push({s:'M<sub>y</sub>',l:rT('poutre seule, semelle inférieure','girder alone, bottom flange'),n:lt.My,u:'kN·m',x:rTex(rEq('M_y','S_{inf}F_y',`${rp(S.S_bot,3,0)}\\times${rn(d.Fy)}`,rn(lt.My)+ru('kN\\cdot m')))},...resLtbRows(m,lt,lt.My,'M_y',phi.s),
  {s:'F<sub>cr</sub>',l:rT('contrainte critique en bas','critical stress at the bottom'),n:m.Fcr,d:1,u:'MPa',c:'10.10.3.3',x:rTex(resLtbResult(lt,lt.My,'M_y',phi.s))+rTex(rEq('F_{cr}','\\frac{M_r}{\\phi_s S_{inf}}',rn(m.Fcr,1)+ru('MPa')))},
  {sub:rT('Contraintes cumulées (figure 10.9)','Accumulated stresses (Figure 10.9)')},
  {s:'M<sub>fd</sub> / M<sub>fc</sub>',l:rT('sur la poutre seule / sur acier + armatures','on the girder alone / on steel + bars'),v:`${f0(k.Mfd)} / ${f0(k.Mfc)}`,u:'kN·m'},
  ...(k.checks||[]).map(q=>({s:`${q.id})`,l:{a:rT('bas de l’acier ≤ φ<sub>s</sub>F<sub>cr</sub>','bottom of steel ≤ φ<sub>s</sub>F<sub>cr</sub>'),b:rT('haut de l’acier ≤ φ<sub>s</sub>F<sub>y</sub>','top of steel ≤ φ<sub>s</sub>F<sub>y</sub>'),c:rT('armatures sup. ≤ φ<sub>r</sub>f<sub>y</sub>','top bars ≤ φ<sub>r</sub>f<sub>y</sub>')}[q.id],n:q.stress,d:1,u:'MPa',tag:`<span class="rn-note">≤ ${f1(q.limit)} · ${resPct(q.ratio)}</span>`,k:'chk'+q.id,x:rTex(q.id==='c'?rEq('\\sigma_c',"\\frac{M_{fc}}{S'_{arm}}",`\\frac{${rn(k.Mfc)}\\cdot10^6}{${rp(S.S_bar,3,0)}}`,rn(q.stress,1)+ru('MPa')):rEq(`\\sigma_${q.id}`,q.id==='a'?"\\frac{M_{fd}}{S_{inf}}+\\frac{M_{fc}}{S'_{inf}}":"\\frac{M_{fd}}{S_{sup}}+\\frac{M_{fc}}{S'_{sup}}",`\\frac{${rn(k.Mfd)}\\cdot10^6}{${rp(q.id==='a'?S.S_bot:S.S_top,3,0)}}+\\frac{${rn(k.Mfc)}\\cdot10^6}{${rp(q.id==='a'?S.S_bot_c:S.S_top_c,3,0)}}`,rn(q.stress,1)+ru('MPa')))})),
  {s:'M<sub>r,éq</sub>',l:rT('M<sub>fd</sub> + plus grand moment qui respecte a), b), c)','M<sub>fd</sub> + largest moment meeting a), b), c)'),n:k.Mr,u:'kN·m',c:m.rule,cls:'strong'});
 }
 rows.push(...rTail(k));
 return rCard('negative',rT('Moment négatif M−','Negative moment M−'),m.rule,rows,{foot:[plastic?rT('Semelle comprimée retenue et armatures continues sur les appuis supposées; dalle fissurée.','Compression flange braced and bars continuous over the supports assumed; cracked slab.'):rT('Dalle fissurée : acier et armatures seulement.','Cracked slab: steel and bars only.'),m.class4?rT('Classe 4 : règles de la classe 3 appliquées, à confirmer.','Class 4: class 3 rules applied, to be confirmed.'):''].join(' ')});
}
function resShearCard(d){
 const v=d.shear,c=d.check.shear,phi=d.phi.s,bu=d.section.built_up,rows=[],kvs=`\\sqrt{k_v/F_y}`,[lo,hi]=v.limits,Fy=d.Fy;
 rows.push({s:'h',l:bu?rT('entre les lignes de rivets','between the rivet lines'):rT('libre entre les semelles','clear between the flanges'),n:v.h,d:1,u:'mm',c:'10.9.2.3',x:bu?rTex(rEq('h','d-2g',`${rn(d.section.depth,1)}-2\\times${rn(d.classes.gauge,2)}`,rn(v.h,1)+ru('mm'))):rTex(rEq('h','d-t_t-t_b',rn(v.h,1)+ru('mm')))},
 {s:'A<sub>w</sub>',l:'h w',n:v.Aw,u:'mm²',c:'10.10.5.1'},
 {s:'k<sub>v</sub>',l:v.a==null?rT('âme non raidie','unstiffened web'):`a/h = ${f2(v.a_h)} ${v.a_h<1?'<':'≥'} 1`,n:v.kv,d:2,c:'10.10.5.1',x:v.a==null?rWhy(rT('Sans raidisseurs, a/h est pris infini : k<sub>v</sub> = 5,34 et pas de champ de tension.','Without stiffeners a/h is taken as infinite: k<sub>v</sub> = 5.34 and no tension field.')):rTex(v.a_h<1?rEq('k_v',dec('4+\\frac{5.34}{(a/h)^2}'),dec(`4+\\frac{5.34}{`)+`${rn(v.a_h,3)}^2}`,rn(v.kv,2)):rEq('k_v',dec('5.34+\\frac{4}{(a/h)^2}'),dec('5.34+\\frac{4}{')+`${rn(v.a_h,3)}^2}`,rn(v.kv,2)))},
 {s:'h/w',l:rT(`limites ${f1(lo)} et ${f1(hi)}`,`limits ${f1(lo)} and ${f1(hi)}`),n:v.h_w,d:1,x:rTex(rEq(`502${kvs}`,`502\\sqrt{${rn(v.kv,2)}/${rn(Fy)}}`,rn(lo,1)))+rTex(rEq(`621${kvs}`,`621\\sqrt{${rn(v.kv,2)}/${rn(Fy)}}`,rn(hi,1)))},
 {cases:rCases([{t:rT('a) Plastification','a) Yielding'),c:`h/w ≤ ${f1(lo)}`,on:v.case==='a'},{t:rT('b) Voilement inélastique','b) Inelastic buckling'),c:`${f1(lo)} < h/w ≤ ${f1(hi)}`,on:v.case==='b'},{t:rT('c) Voilement élastique','c) Elastic buckling'),c:`h/w > ${f1(hi)}`,on:v.case==='c'}])},
 {s:'F<sub>cr</sub>',l:rT('contrainte critique','critical stress'),n:v.Fcr,d:1,u:'MPa',c:`10.10.5.1 ${v.case})`,x:rTex(v.case==='a'?rEq('F_{cr}',dec('0.577')+'\\,F_y',rn(v.Fcr,1)+ru('MPa')):v.case==='b'?rEq('F_{cr}','\\frac{290\\sqrt{F_y k_v}}{h/w}',`\\frac{290\\sqrt{${rn(Fy)}\\times${rn(v.kv,2)}}}{${rn(v.h_w,1)}}`,rn(v.Fcr,1)+ru('MPa')):rEq('F_{cr}','\\frac{180\\,000\\,k_v}{(h/w)^2}',`\\frac{180\\,000\\times${rn(v.kv,2)}}{${rn(v.h_w,1)}^2}`,rn(v.Fcr,1)+ru('MPa')))});
 if(v.a!=null&&v.case!=='a')rows.push(v.tension?{s:'F<sub>t</sub>',l:rT('champ de tension','tension field'),n:v.Ft,d:1,u:'MPa',c:`10.10.5.1 ${v.case})`,x:rTex(rEq('F_t',`\\frac{${dec('0.5')}F_y-${dec('0.866')}F_{cr}}{\\sqrt{1+(a/h)^2}}`,`\\frac{${dec('0.5')}\\times${rn(Fy)}-${dec('0.866')}\\times${rn(v.Fcr,1)}}{\\sqrt{1+${rn(v.a_h,3)}^2}}`,rn(v.Ft,1)+ru('MPa')))}:{s:'F<sub>t</sub>',l:rT('panneau d’extrémité non ancré','end panel not anchored'),v:'0',u:'MPa',c:'10.10.5.1',x:rWhy(rT('Le champ de tension du dernier panneau doit être ancré par le montant d’extrémité; sinon F<sub>t</sub> = 0.','The tension field of the last panel must be anchored by the end post; otherwise F<sub>t</sub> = 0.'))});
 rows.push({s:'F<sub>s</sub>',l:'F<sub>cr</sub> + F<sub>t</sub>',n:v.Fs,d:1,u:'MPa'},{s:'V<sub>r</sub>',l:rT('résistance','resistance'),n:v.Vr,u:'kN',c:'10.10.5.1',cls:'strong',x:rTex(rEq('V_r','\\phi_s A_w F_s',`${rn(phi,2)}\\times${rn(v.Aw)}\\times${rn(v.Fs,1)}\\cdot10^{-3}`,rn(v.Vr)+ru('kN')))});
 if(v.end_panel&&v.tension)rows.push({s:'V<sub>r</sub>',l:rT('si le panneau d’extrémité n’est pas ancré (F<sub>t</sub> = 0)','if the end panel is not anchored (F<sub>t</sub> = 0)'),n:v.Vr_no_tension,u:'kN',tag:c.Vf<=v.Vr_no_tension?`<span class="res-tag ok">V<sub>f</sub> ${resPct(c.Vf/v.Vr_no_tension)}</span>`:`<span class="res-tag ng">V<sub>f</sub> ${resPct(c.Vf/v.Vr_no_tension)}</span>`,k:'vrend'});
 rows.push({s:'V<sub>f</sub>',l:rT('effort pondéré','factored effect'),n:c.Vf,u:'kN'},{s:'V<sub>f</sub>/V<sub>r</sub>',l:'D/C',v:resPct(c.ratio),n:c.ratio,tag:resTag(c.ratio),cls:`total ${resState(c.ratio)}`},{sub:rT('Raidisseurs transversaux','Transverse stiffeners')});
 if(v.needs_stiffeners)rows.push({s:'h/w',l:rT(v.a==null?'> 150 : raidisseurs obligatoires':'> 150 : raidisseurs obligatoires, prévus',v.a==null?'> 150: stiffeners required':'> 150: stiffeners required, provided'),n:v.h_w,d:1,tag:v.a==null?resTag(2):resTag(0),k:'req',c:'10.10.3.4'});
 else rows.push({s:'h/w',l:rT('≤ 150 : non obligatoires si V<sub>r</sub> non raidi suffit','≤ 150: not required if the unstiffened V<sub>r</sub> is enough'),n:v.h_w,d:1,c:'10.10.6.1',k:'req'});
 if(v.end_post){
  const p=v.end_post,need=rT('Montant d’extrémité rigide','Rigid end post');
  rows.push({sub:rT('Double raidisseur à l’appui','Double stiffener at the bearing')},{s:'e',l:rT(`minimum 0,1 h = ${f0(p.e_min)} mm`,`minimum 0.1 h = ${f0(p.e_min)} mm`),n:p.e,u:'mm',tag:resTag(p.e>p.e_min?0:2),c:'EN 1993-1-5'},
  {s:'A<sub>st</sub>',l:rT(`une paire, minimum ${f0(p.area_min)} mm²`,`one pair, minimum ${f0(p.area_min)} mm²`),n:p.area,u:'mm²',tag:resTag(p.area_min!=null&&p.area>=p.area_min?0:2),c:'9.3.1 (3)',k:'post',x:rWhy(rT('La S6 garde F<sub>t</sub> au panneau d’extrémité si le champ de tension est ancré (10.10.5.1), sans donner de critère. Celui de l’EN 1993-1-5, 9.3.1, est utilisé : deux paires de raidisseurs plats de part et d’autre de l’âme forment une poutre courte.','S6 keeps F<sub>t</sub> in the end panel when the tension field is anchored (10.10.5.1), without a criterion. The one of EN 1993-1-5, 9.3.1, is used: two pairs of flat stiffeners, on both faces of the web, make a short beam.'))+(p.area_min==null?'':rTex(rEq('A_{min}','\\frac{4\\,h\\,w^2}{e}',`\\frac{4\\times${rn(v.h,1)}\\times${rn(v.w,2)}^2}{${rn(p.e)}}`,rn(p.area_min)+ru('mm^2'))))},
  {s:'F<sub>t</sub>',l:p.rigid?`${need} : ${rT('champ de tension compté','tension field counted')}`:!p.e||!p.area?rT('Saisir e et l’aire : F<sub>t</sub> = 0 en attendant','Enter e and the area: F<sub>t</sub> = 0 meanwhile'):rT('Montant insuffisant : F<sub>t</sub> = 0 aux abouts','End post too weak: F<sub>t</sub> = 0 at the ends'),v:p.rigid?rT('ancré','anchored'):'0',k:'postv'});
 }
 if(v.a!=null)rows.push({s:'a',l:rT(`espacement, maximum ${f0(v.a_max)} mm`,`spacing, maximum ${f0(v.a_max)} mm`),n:v.a,u:'mm',tag:resTag(v.a<=v.a_max?0:2),c:'10.10.6.1',x:rTex(v.h_w>150?rEq('a_{max}','\\frac{67\\,500\\,h}{(h/w)^2}',`\\frac{67\\,500\\times${rn(v.h,1)}}{${rn(v.h_w,1)}^2}`,rn(v.a_max)+ru('mm')):rEq('a_{max}','3h',rn(v.a_max)+ru('mm')))});
 return rCard('shear',t('resShear'),'10.10.5.1',rows);
}
function resInterCard(d){
 const q=d.check.interaction,title=rT('Interaction moment et cisaillement','Combined moment and shear');
 if(!q)return `<section class="rn-card"><header><h4>${title}</h4><span>10.10.5.2</span></header><p class="rn-foot">${d.shear.a==null?rT('Ne s’applique pas : âme non raidie, sans champ de tension.','Not applicable: unstiffened web, no tension field.'):d.shear.case==='a'?rT('Ne s’applique pas : h/w ≤ 502 √(k<sub>v</sub>/F<sub>y</sub>), l’âme travaille sans champ de tension.','Not applicable: h/w ≤ 502 √(k<sub>v</sub>/F<sub>y</sub>), the web works without a tension field.'):rT('Ne s’applique pas : champ de tension non compté dans ce panneau.','Not applicable: tension field not counted in this panel.')}</p></section>`;
 const rows=[{s:'V<sub>f</sub>/V<sub>r</sub>',l:rT('condition a) ≤ 1','condition a) ≤ 1'),n:q.Vf_Vr,d:3,tag:resTag(q.Vf_Vr)},{s:'M<sub>f</sub>/M<sub>r</sub>',l:rT(d.check.negative?'condition b) ≤ 1, le plus grand de M+ et M−':'condition b) ≤ 1',d.check.negative?'condition b) ≤ 1, the larger of M+ and M−':'condition b) ≤ 1'),n:q.Mf_Mr,d:3,tag:resTag(q.Mf_Mr)},{s:'c)',l:'0,727 M<sub>f</sub>/M<sub>r</sub> + 0,455 V<sub>f</sub>/V<sub>r</sub>'.replace(/,/g,lang==='fr'?',':'.'),n:q.value,d:3,tag:resTag(q.value),cls:`total ${resState(q.value)}`,x:rTex(rEq(dec('0.727\\,\\frac{M_f}{M_r}+0.455\\,\\frac{V_f}{V_r}'),`${dec('0.727')}\\times${rn(q.Mf_Mr,3)}+${dec('0.455')}\\times${rn(q.Vf_Vr,3)}`,rn(q.value,3)))}];
 return rCard('inter',title,'10.10.5.2',rows,{foot:rT('S’applique parce que l’âme raidie compte sur le champ de tension (h/w > 502 √(k<sub>v</sub>/F<sub>y</sub>)).','Applies because the stiffened web relies on the tension field (h/w > 502 √(k<sub>v</sub>/F<sub>y</sub>)).')});
}
function resChecksHtml(d){
 const mom=k=>d.kind==='steel'?resSteelMoment(k,d):k==='positive'?resCompositePos(d):resCompositeNeg(d),neg=d.negative&&d.check.negative;
 // The moment that governs comes first.
 const order=neg&&(d.check.negative.ratio||0)>(d.check.positive.ratio||0)?['negative','positive']:neg?['positive','negative']:['positive'];
 const cards=order.map(mom);
 return `${resSummaryCard(d)}<div class="rn-tools"><button type="button" class="text-button" data-res-expand>${t('resExpand')}</button></div><div class="rn-cols"><div>${cards[0]}${cards.length>1?resInterCard(d):''}</div><div>${cards[1]||''}${resShearCard(d)}${cards.length>1?'':resInterCard(d)}</div></div>`;
}
// Governing check of the station in one sentence, with the reason.
function resVerdict(d){
 const c=d.check,list=[['positive','M+'],['negative','M−'],['shear','V'],['interaction','V-M']].map(([k,l])=>{const r=k==='interaction'?c[k]?.value:c[k]?.ratio;return r==null?null:{k,l,r};}).filter(Boolean).sort((a,b)=>b.r-a.r),g=list[0];
 if(!g)return '';
 const why=[];
 if(g.k==='positive'||g.k==='negative'){
  const m=d[g.k],k=c[g.k];
  if(m.ltb&&m.ltb.case!=='plateau')why.push(rT(`le déversement (L = ${f0(m.ltb.L)} mm) réduit M<sub>r</sub>`,`lateral buckling (L = ${f0(m.ltb.L)} mm) reduces M<sub>r</sub>`));
  if(k.Frd<1)why.push(rT(`l’âme élancée réduit M<sub>r</sub> de ${fmt(100*(1-k.Frd),0)} % (F<sub>rd</sub> = ${f2(k.Frd)})`,`the slender web reduces M<sub>r</sub> by ${fmt(100*(1-k.Frd),0)} % (F<sub>rd</sub> = ${f2(k.Frd)})`));
 }else if(g.k==='shear'&&!d.shear.tension)why.push(rT('sans champ de tension','no tension field'));
 const name={positive:rT('Le moment positif','Positive moment'),negative:rT('Le moment négatif','Negative moment'),shear:rT('Le cisaillement','Shear'),interaction:rT('L’interaction V-M','The V-M interaction')}[g.k];
 return `<i class="${resState(g.r)}" aria-hidden="true"></i><span>${rT(`${name} gouverne à cette station : <b>${resPct(g.r)}</b>, ${g.r<=1?'résistance suffisante':'résistance dépassée'}`,`${name} governs at this station: <b>${resPct(g.r)}</b>, ${g.r<=1?'adequate':'resistance exceeded'}`)}${why.length?`; ${why.join(rT(' et ',' and '))}`:''}.</span>`;
}
// --- 4 · formulas and assumptions --------------------------------------------------------
// Only the themes of the present sheet; the branch that applies here is marked.
function resFormsHtml(d){
 const steel=d.kind==='steel',cl=d.classes,bu=d.section.built_up,comp=!steel,neg=d.negative,v=d.shear,ltbs=[d.positive?.ltb,neg?.ltb].filter(Boolean),cases=new Set(ltbs.map(l=>l.case)),root='\\sqrt{F_y}';
 const F=(c,tex,note='',on=false)=>`<div class="rn-f ${on?'on':''}"><span class="rn-f-c">${c}</span>${rTex(tex)}${note?`<small>${note}</small>`:''}</div>`;
 const G=(title,items)=>`<section class="rn-fg"><h4>${title}</h4>${items.filter(Boolean).join('')}</section>`,D=dec,groups=[];
 const T=(fr,en)=>`\\text{${rT(fr,en)}}`;
 groups.push(G(rT('Classe de la section','Section class'),[
  F('10.9.2.2',bu?`\\frac{a}{t}\\le\\frac{145}{${root}},\\ \\frac{170}{${root}},\\ \\frac{250}{${root}}`:`\\frac{b}{2t}\\le\\frac{145}{${root}},\\ \\frac{170}{${root}},\\ \\frac{250}{${root}}`,rT(bu?'aile horizontale des cornières, classes 1, 2, 3':'semelle comprimée, classes 1, 2, 3',bu?'outstanding leg of the angles, classes 1, 2, 3':'compression flange, classes 1, 2, 3')),
  F('10.9.2.1',`\\frac{${cl.web_basis==='h/w'?'h':'2d_c'}}{w}\\le\\frac{1100}{${root}},\\ \\frac{1700}{${root}},\\ \\frac{1900}{${root}}`,rT('âme en flexion, sans effort axial','web in flexure, no axial load'))]));
 if(ltbs.length){
  const plastic=[d.positive,neg].some(m=>m&&m.rule==='10.10.2.3'),elastic=[d.positive,neg].some(m=>m&&m.ltb&&m.rule!=='10.10.2.3'),M=plastic&&!elastic?'M_p':elastic&&!plastic?'M_y':'M';
  groups.push(G(rT('Moment et déversement','Moment and lateral buckling'),[
   plastic?F('10.10.2.2','M_p=Z_x F_y',rT('classes 1 et 2','classes 1 and 2')):'',elastic?F('10.10.3.2','M_y=S_x F_y',rT('classes 3 et 4 (S<sub>e</sub> si la semelle est de classe 4)','classes 3 and 4 (S<sub>e</sub> if the flange is class 4)')):'',
   F(plastic?'10.10.2.3 a)':'10.10.3.3 a)',`M_r=${D('1.15')}\\,\\phi_s ${M}\\left[1-\\frac{${D('0.28')}\\,${M}}{M_u}\\right]\\le\\phi_s ${M}`,rT(`si M<sub>u</sub> > 0,67 M`,`if M<sub>u</sub> > 0.67 M`),cases.has('plateau')||cases.has('inelastic')),
   F(plastic?'10.10.2.3 b)':'10.10.3.3 b)','M_r=\\phi_s M_u',rT('si M<sub>u</sub> ≤ 0,67 M','if M<sub>u</sub> ≤ 0.67 M'),cases.has('elastic')),
   F('10.10.2.3',`M_u=\\frac{\\omega_2\\pi}{L}\\sqrt{E_s I_y G_s J}\\left[B_1+\\sqrt{1+B_2+B_1^2}\\right]`),
   F('10.10.2.3','B_1=\\frac{\\pi\\beta_x}{2L}\\sqrt{\\frac{E_s I_y}{G_s J}},\\quad B_2=\\frac{\\pi^2E_sC_w}{L^2G_sJ}'),
   F('10.10.2.3',`\\omega_2=\\frac{4M_{max}}{\\sqrt{M_{max}^2+4M_a^2+7M_b^2+4M_c^2}}\\le ${D('2.5')}`,ltbs[0].segment?'':rT('pris égal à 1 dans cette note','taken as 1 in this sheet')),
   bu?'':F('C10.10.2.3',`\\beta_x=${D('0.9')}\\,h_o\\left[\\frac{2I_{yc}}{I_y}-1\\right]\\left[1-\\left(\\frac{I_y}{I_x}\\right)^2\\right]`,rT('nul pour une section doublement symétrique','zero for a doubly symmetric section'))]));
 }
 const frd=[d.positive,neg].some(m=>m&&m.frd);
 if(frd)groups.push(G(rT('Âme élancée en flexion','Slender web in flexure'),[F('10.10.4.4','F_{rd}=1-\\frac{\\dfrac{2d_c}{w}-\\dfrac{1900}{\\sqrt{M_f/(\\phi_s S)}}}{300+1200\\,\\dfrac{A_{cf}}{A_w}}',rT('si 2d<sub>c</sub>/w > 1900/√(M<sub>f</sub>/(φ<sub>s</sub>S)); F<sub>rd</sub> = 1 sinon','if 2d<sub>c</sub>/w > 1900/√(M<sub>f</sub>/(φ<sub>s</sub>S)); F<sub>rd</sub> = 1 otherwise')),F('10.10.4.4','M_r\'=F_{rd}\\,M_r')]));
 groups.push(G(t('resShear'),[F('10.10.5.1','V_r=\\phi_s A_w F_s,\\quad F_s=F_{cr}+F_t,\\quad A_w=h\\,w'),
  F('10.10.5.1',`k_v=${v.a_h!=null&&v.a_h<1?D('4+\\frac{5.34}{(a/h)^2}\\ \\ (a/h<1)'):D('5.34+\\frac{4}{(a/h)^2}\\ \\ (a/h\\ge 1)')}`,v.a==null?rT('sans raidisseurs : a/h infini, k<sub>v</sub> = 5,34','unstiffened: a/h infinite, k<sub>v</sub> = 5.34'):''),
  F('a)',`F_{cr}=${D('0.577')}F_y,\\ F_t=0`,'h/w ≤ 502 √(k<sub>v</sub>/F<sub>y</sub>)',v.case==='a'),F('b)','F_{cr}=\\frac{290\\sqrt{F_yk_v}}{h/w}',rT('jusqu’à 621 √(k<sub>v</sub>/F<sub>y</sub>)','up to 621 √(k<sub>v</sub>/F<sub>y</sub>)'),v.case==='b'),F('c)','F_{cr}=\\frac{180\\,000\\,k_v}{(h/w)^2}',rT('au-delà','beyond'),v.case==='c'),
  F('b) c)',`F_t=\\frac{${D('0.5')}F_y-${D('0.866')}F_{cr}}{\\sqrt{1+(a/h)^2}}`,rT('champ de tension, âme raidie; 0 dans un panneau d’extrémité non ancré','tension field, stiffened web; 0 in an end panel that is not anchored')),
  F('10.10.6.1','a\\le\\frac{67\\,500\\,h}{(h/w)^2}\\ \\ (h/w>150),\\quad a\\le 3h\\ \\ (h/w\\le150)',rT('espacement maximal des raidisseurs','largest stiffener spacing'))]));
 if(v.tension)groups.push(G(rT('Interaction moment et cisaillement','Combined moment and shear'),[F('10.10.5.2',D('0.727\\,\\frac{M_f}{M_r}+0.455\\,\\frac{V_f}{V_r}\\le 1')),F('10.10.5.2','\\frac{V_f}{V_r}\\le1,\\quad\\frac{M_f}{M_r}\\le1')]));
 if(comp){
  const p=d.positive;
  groups.push(G(rT('Section mixte, moment positif','Composite section, positive moment'),[F('10.11.5.2.2',"C_1=C_c+C_r=\\alpha_1\\phi_c b_e t_c f'_c+\\phi_r A_r f_y,\\quad C_2=\\phi_s A_s F_y"),
   F('10.11.5.2.3',"a=\\frac{C_2-\\phi_r A_r f_y}{\\alpha_1\\phi_c b_e f'_c},\\quad M_r=C_c e_c+C_r e_r",rT('axe neutre dans la dalle, C<sub>1</sub> ≥ C<sub>2</sub>','neutral axis in the slab, C<sub>1</sub> ≥ C<sub>2</sub>'),p.pna==='slab'),
   F('10.11.5.2.4','C_s=\\frac{C_2-C_1}{2},\\quad M_r=C_c e_c+C_r e_r+C_s e_s',rT('axe neutre dans l’acier','neutral axis in the steel'),p.pna!=='slab'&&p.rule!=='10.11.6.2.2'),
   p.class>2?F('10.11.6.2','d_c\\le\\frac{850\\,w}{\\sqrt{F_y}}',rT('sinon, bloc d’âme de la figure 10.8 (10.11.6.2.2)','otherwise, web block of Figure 10.8 (10.11.6.2.2)'),p.rule==='10.11.6.2.2'):'']));
  if(neg)groups.push(G(rT('Section mixte, moment négatif','Composite section, negative moment'),neg.method==='plastic'?[F('10.11.5.3.1','T_r=\\phi_rA_rf_y,\\quad T_s=\\frac{\\phi_sA_sF_y-T_r}{2},\\quad M_r=T_re_r+T_se_s')]:[F('10.11.6.3.1 a)',"\\frac{M_{fd}}{S_{inf}}+\\frac{M_{fc}}{S'_{inf}}\\le\\phi_sF_{cr}"),F('10.11.6.3.1 b)',"\\frac{M_{fd}}{S_{sup}}+\\frac{M_{fc}}{S'_{sup}}\\le\\phi_sF_y"),F('10.11.6.3.1 c)',"\\frac{M_{fc}}{S'_{arm}}\\le\\phi_rf_y")]));
 }
 const L=ltbs[0]?.L,hyp=[
  rT(`φ<sub>s</sub> = ${f2(d.phi.s)} (10.5.7)${comp?`; φ<sub>c</sub> = ${f2(d.phi.c)} et φ<sub>r</sub> = ${f2(d.phi.r)} (8.4.6)`:''}.`,`φ<sub>s</sub> = ${f2(d.phi.s)} (10.5.7)${comp?`; φ<sub>c</sub> = ${f2(d.phi.c)} and φ<sub>r</sub> = ${f2(d.phi.r)} (8.4.6)`:''}.`),
  rT(`F<sub>y</sub> = ${f0(d.Fy)} MPa pour toutes les pièces, saisi dans « Propriétés de section ».${bu?' Pour un acier d’origine inconnue, le tableau 14.1 donne une valeur selon l’année de construction.':''}`,`F<sub>y</sub> = ${f0(d.Fy)} MPa for every part, entered in “Section properties”.${bu?' For steel of unknown grade, Table 14.1 gives a value from the year of construction.':''}`),
  bu?rT('Section brute : les trous remplis par leurs rivets ou boulons ne sont pas déduits (10.10.1.1). Les trous ouverts ou de plus de 15 % de la semelle ne sont pas vérifiés.','Gross section: holes filled by their rivets or bolts are not deducted (10.10.1.1). Open holes, or holes above 15 % of the flange, are not checked.'):rT('Section brute, sans déduction de trous (10.10.1.1).','Gross section, no holes deducted (10.10.1.1).'),
  rT('Aucune perte par corrosion : réduisez les épaisseurs saisies au besoin.','No corrosion loss: reduce the thicknesses entered if needed.'),
  bu?rT('Cornières reliées à l’âme de façon continue; J additionne les pièces séparées (borne inférieure).','Angles connected to the web continuously; J adds the separate parts (lower bound).'):'',
  ltbs.length?rT(`L = ${f0(L)} mm : plus grande distance entre deux points où la semelle comprimée est retenue latéralement (contreventements, diaphragmes).`,`L = ${f0(L)} mm: largest distance between two points where the compression flange is held laterally (bracing, diaphragms).`):rT('Semelle comprimée retenue par la dalle et ses connecteurs.','Compression flange held by the slab and its connectors.'),
  ltbs.length?(ltbs[0].segment?rT('ω₂ calculé sur l’enveloppe des moments pondérés : les moments d’un segment ne sont pas forcément simultanés.','ω₂ computed on the envelope of factored moments: the moments of a segment are not necessarily concurrent.'):rT('ω₂ = 1 : diagramme uniforme, prudent.','ω₂ = 1: uniform moment, on the safe side.')):'',
  comp?rT('Action mixte complète : connecteurs suffisants, non vérifiés.','Full composite action: adequate shear connectors, not checked.'):rT('Dalle ignorée : la poutre d’acier reprend tout.','Slab ignored: the steel girder carries everything.'),
  rT('M<sub>f</sub> et V<sub>f</sub> viennent des enveloppes d’analyse, avec les facteurs de charge saisis; supposés simultanés dans l’interaction.','M<sub>f</sub> and V<sub>f</sub> come from the analysis envelopes, with the load factors entered; assumed concurrent in the interaction.'),
  v.a!=null?(resSettings().end_panel==='free'?rT('Panneaux d’extrémité non ancrés : F<sub>t</sub> = 0 sur la longueur a aux abouts.','End panels not anchored: F<sub>t</sub> = 0 over the length a at the girder ends.'):resSettings().end_panel==='post'?rT('Panneaux d’extrémité : double raidisseur à l’appui, montant rigide selon l’EN 1993-1-5 (9.3.1); la résistance des raidisseurs à la réaction (10.10.8) n’est pas vérifiée.','End panels: double stiffener at the bearing, rigid end post to EN 1993-1-5 (9.3.1); the bearing resistance of the stiffeners (10.10.8) is not checked.'):rT('Panneaux d’extrémité ancrés : le montant d’about doit reprendre le champ de tension.','End panels anchored: the end post must carry the tension field.')):rT('Âme sans raidisseurs transversaux intermédiaires.','Web without intermediate transverse stiffeners.')].filter(Boolean),
 not=[rT('Élancement maximal de l’âme sans raidisseur longitudinal (10.17.2.5).','Largest web slenderness without a longitudinal stiffener (10.17.2.5).'),rT('Dimensions des raidisseurs, stabilité et fléchissement de l’âme sous charge concentrée, raidisseurs d’appui.','Stiffener sizes, web crippling and yielding under concentrated loads, bearing stiffeners.'),bu?rT('Rivets, joints d’âme et couvre-joints.','Rivets, web splices and cover plates.'):rT('Soudures et joints.','Welds and splices.'),rT('Fatigue et états limites d’utilisation.','Fatigue and serviceability limit states.'),rT('Facteurs U du tableau 14.10 (évaluation de ponts existants) : non appliqués à la résistance.','U factors of Table 14.10 (evaluation of existing bridges): not applied to the resistance.')];
 return `<div class="rn-fgs">${groups.join('')}</div><div class="rn-hyps"><section class="rn-card"><header><h4>${rT('Hypothèses','Assumptions')}</h4></header><ul>${hyp.map(x=>`<li>${x}</li>`).join('')}</ul></section><section class="rn-card"><header><h4>${rT('Non vérifié ici','Not checked here')}</h4></header><ul>${not.map(x=>`<li>${x}</li>`).join('')}</ul></section></div><p class="rn-foot">${rT('Le trait vert marque la formule qui s’applique à cette station.','The green line marks the formula that applies at this station.')} CSA S6-25.</p>`;
}
function resSums(d){
 const set=(k,h)=>{const el=$(`#res-sum-${k}`);if(el)el.innerHTML=h;};
 if(!d){['geo','loads','res','forms'].forEach(k=>set(k,''));return;}
 const c=d.check,cl=d.classes;
 set('geo',`${esc(d.section.name)} · d ${f0(d.section.depth)} mm · ${t('resClass')} ${cl.positive}${cl.negative&&cl.negative!==cl.positive?` / ${cl.negative}`:''} · F<sub>y</sub> ${f0(d.Fy)} MPa`);
 set('loads',`M<sub>f</sub> ${f0(c.positive.Mf)}${c.negative?` / ${f0(c.negative.Mf)}`:''} kN·m · V<sub>f</sub> ${f0(c.shear.Vf)} kN`);
 set('res',`M<sub>r</sub> ${f0(c.positive.Mr)}${c.negative?` / ${f0(c.negative.Mr)}`:''} kN·m · V<sub>r</sub> ${f0(c.shear.Vr)} kN`);
 set('forms',rT('formules utiles à cette note','formulas used by this sheet'));
}
function resBodyRender(){
 const main=$('#res-main');if(!main)return;main.classList.remove('res-stale');
 const d=resDetail,put=(id,h)=>{const el=$(id);if(el)el.innerHTML=h;},title=$('#res-title'),sub=$('#res-sub');
 if(!d||d.error){
  const h=!d?`<p class="help res-wait">${t('resComputing')}</p>`:`<p class="note res-error">${d.error.includes('resistance.girder')?t('resNoSteelHere'):`${t('resError')} · ${esc(d.error)}`}</p>`;
  resTables=new Map();resFormsKey='';put('#res-geo',h);put('#res-loads','');put('#res-checks',h);put('#res-forms','');put('#res-verdict','');title.textContent=t('resNoteTitle');sub.textContent='CSA S6-25';resSums(null);return;
 }
 resTables=new Map();
 title.textContent=t('resNoteTitle');sub.innerHTML=`${esc(d.section.name)} · ${t(d.section.built_up?'resInRiveted':'resInI')} · ${t(d.kind==='composite'?'resTypeComposite':'resTypeSteel').toLowerCase()} · CSA S6-25`;
 put('#res-verdict',resVerdict(d));resSums(d);
 put('#res-geo',resGeoHtml(d));put('#res-loads',resLoadsHtml(d));put('#res-checks',resChecksHtml(d));
 const forms=resFormsHtml(d);if(forms!==resFormsKey){resFormsKey=forms;put('#res-forms',forms);}
 resExpandLabel();resTexDraw(main);
}
// --- copy and print ------------------------------------------------------------------------
async function resCopy(btn,id){
 const list=id==='all'?['dims','props','class','loads','checks','positive','negative','shear','inter'].map(k=>resTables.get(k)).filter(Boolean):[resTables.get(id)].filter(Boolean);if(!list.length)return;
 const d=resDetail,top=id==='all'&&d&&!d.error?[`${t('resNoteTitle')} · ${d.section.name} · x = ${fmt(d.x,2)} m · CSA S6-25`,'']:[];
 const text=top.concat(list.map(q=>[q.title,q.head.join('\t'),...q.rows.map(r=>r.map(c=>String(c??'')).join('\t'))].join('\n')+(id==='all'?'\n':''))).join('\n');
 const td='border:1px solid #c9d6de;padding:3px 8px',html=(top[0]?`<h2>${esc(top[0])}</h2>`:'')+list.map(q=>`<h3>${esc(q.title)}</h3><table style="border-collapse:collapse;font-family:Arial;font-size:10pt"><tr>${q.head.map(h=>`<th style="${td};background:#e8f3f2;text-align:left">${esc(h)}</th>`).join('')}</tr>${q.rows.map(r=>`<tr>${r.map(c=>`<td style="${td}">${esc(String(c??''))}</td>`).join('')}</tr>`).join('')}</table>`).join('');
 try{
  if(window.ClipboardItem&&navigator.clipboard?.write)await navigator.clipboard.write([new ClipboardItem({'text/plain':new Blob([text],{type:'text/plain'}),'text/html':new Blob([html],{type:'text/html'})})]);
  else await navigator.clipboard.writeText(text);
 }catch{const a=document.createElement('textarea');a.value=text;$('#res-dialog').append(a);a.select();document.execCommand('copy');a.remove();}
 const s=btn.querySelector('span')||btn,old=id==='all'?t('resCopyAll'):t('resCopy');s.textContent=t('resCopied');btn.classList.add('done');setTimeout(()=>{if(btn.isConnected){s.textContent=old;btn.classList.remove('done');}},1600);
}
// The four parts are opened for the paper, then put back as they were.
function resPrint(){
 const dlg=$('#res-dialog');if(!dlg)return;
 const parts=[...dlg.querySelectorAll('.rn-part')],shut=parts.filter(p=>!p.open);
 shut.forEach(p=>{p.dataset.quiet='1';p.open=true;});resTexDraw(dlg);resDiagrams();document.body.classList.add('res-printing');
 const back=()=>{document.body.classList.remove('res-printing');shut.forEach(p=>{p.open=false;setTimeout(()=>delete p.dataset.quiet,50);});window.removeEventListener('afterprint',back);};
 window.addEventListener('afterprint',back);setTimeout(()=>window.print(),120);
}
function resExpandLabel(){const b=$('[data-res-expand]');if(!b)return;const rows=$$('#res-checks details[data-rk]');b.textContent=t(rows.length&&[...rows].every(r=>r.open)?'resCollapse':'resExpand');}
// --- events ----------------------------------------------------------------------------
document.addEventListener('click',e=>{
 if(!model||!e.target.closest)return;const at=s=>e.target.closest(s);let b;
 if(at('#res-note-open')){resOpenNote(null);return;}
 if(b=at('[data-res-open]')){const i=Number(b.dataset.resOpen);if(resNoteOpen())resGo(i);else resOpenNote(i);return;}
 if(!at('#res-dialog'))return;
 if(at('[data-res-close]')){$('#res-dialog').close();return;}
 if(b=at('[data-res-copy]')){resCopy(b,b.dataset.resCopy);return;}
 if(at('[data-res-print]')){resPrint();return;}
 if(at('[data-res-expand]')){const rows=[...$$('#res-checks details[data-rk]')],open=!rows.every(r=>r.open);rows.forEach(r=>{r.open=open;});setTimeout(resExpandLabel,0);return;}
 if((b=at('[data-res-step]'))&&resIndex!==null){resGo(resIndex+Number(b.dataset.resStep));return;}
 if(b=at('[data-res-effects]')){const r=resSettings();if(r.effects!==b.dataset.resEffects){r.effects=b.dataset.resEffects;updateProjectState();resNoteRender();resPanelRefresh();resLoad().then(resAfterLoad);}return;}
 if(b=at('[data-res-omega]')){const r=resSettings(),on=b.dataset.resOmega==='true';if(!!r.omega2_auto!==on){r.omega2_auto=on;updateProjectState();resParamsRender();resRefresh(0);}return;}
 if(b=at('[data-res-kind]')){resSetType(Number(b.dataset.sec),b.dataset.resKind);updateProjectState();resPanelRefresh();resRefresh(0);return;}
 if((b=at('[data-res-slab]'))&&typeof openSectionProps==='function')openSectionProps(Number(b.dataset.resSlab));
});
document.addEventListener('change',e=>{if(model&&e.target.id==='res-x'&&resIndex!==null&&e.target.validity.valid&&e.target.value!==''){resGo(nearest(numValue(e.target)));e.target.blur();}});
document.addEventListener('toggle',e=>{
 const el=e.target;if(!el.closest?.('#res-dialog'))return;
 if(el.dataset.rk){if(el.open){resOpenRows.add(el.dataset.rk);resTexDraw(el);}else resOpenRows.delete(el.dataset.rk);resExpandLabel();}
 else if(el.dataset.resPart&&!el.dataset.quiet){const k=el.dataset.resPart;if(el.open)resFolded.delete(k);else resFolded.add(k);qbStore(s=>s.setItem('qb-res-folded',[...resFolded].join(',')));if(el.open){resTexDraw(el);if(k==='loads')resDiagrams();}}
},true);
// The Résistance tab renders its own panel; the other tabs are unchanged.
{const ri=renderInputs;renderInputs=function(){
 // Undo, redo: the fields of the sheet follow the project.
 if(model&&resNoteOpen()&&!document.activeElement?.closest?.('#res-params'))resParamsRender();
 if(model&&inputPanel==='resistance'){resSettings();$('#input-content').innerHTML=resistancePanel();if(typeof qbEnhance==='function')qbEnhance($('#input-content'));if(!resReady())resRefresh(0);return;}
 return ri.apply(this,arguments);};}
document.addEventListener('click',e=>{if(e.target.closest('[data-panel="resistance"]'))resRefresh(0);});
// A new analysis: new effects at every station.
{const rr=renderResults;renderResults=function(){const out=rr.apply(this,arguments);if(model&&result&&resWanted()&&!resReady())resRefresh(0);if(resNoteOpen()&&resUsable())resDetailRequest(0);return out;};}
// Section and slab edits change the resistance (display only).
{const sc=typeof sectionPropsChanged==='function'?sectionPropsChanged:null;if(sc)sectionPropsChanged=function(){const r=sc.apply(this,arguments);if(resWanted())resRefresh(300);return r;};}
{const tr=translate;translate=function(){const r=tr.apply(this,arguments);if(resNoteOpen()){const dlg=$('#res-dialog');dlg.innerHTML='';resNoteShell();resNoteRender();}return r;};}
// A new project (or example) starts the module again from its own settings.
{const ap=typeof applyProject==='function'?applyProject:null;if(ap)applyProject=function(){resAll={key:null,data:null,promise:null,error:null};resDetail=null;$('#res-dialog')?.close();return ap.apply(this,arguments);};}
