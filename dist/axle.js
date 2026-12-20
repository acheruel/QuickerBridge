"use strict";
// v0.9.1 — CSA S6-25 truck load fraction FT ("facteur d'essieu"), slab-on-girder
// bridges (art. 5.6.4, tables 5.3 to 5.7), computed by quickerbridge/distribution.py.
// Applied, it multiplies the axle effects on M and V by the moment and shear FT
// of each zone (M+ span zones and M− support zones of Figure 5.1).
Object.assign(words.fr,{axleTab:'FT · S6-25',axleTitle:'Facteur d’essieu FT',axleSub:'Pont à dalle sur poutres · CSA S6-25, art. 5.6.4',axleEnable:'Calculer la fraction de charge de camion',axleApply:'Appliquer FT à M et V (par zone)',axleOpen:'Données et tableaux ↗',axleData:'Données du tablier',axleZones:'FT appliqué par zone',girdersN:'Poutres N',spacingS:'Espacement S (m)',overhangSc:'Porte-à-faux Sc (m)',carriagewayWc:'Largeur carrossable Wc (m)',roadClass:'Classe de route',classAB:'A ou B',skewPsi:'Biais ψ (°)',hLeft:'Culée intégrale h₁ (m)',hRight:'Culée intégrale h₂ (m)',girderType:'Poutre',interiorGirder:'Intérieure',exteriorGirder:'Extérieure',limitState:'État limite',ulsState:'ÉLUL / ÉLUT1',flsState:'ÉLF / ÉLUT2',axleComputing:'Calcul…',axleOnlyCanadian:'Disponible pour les camions CL-625 et CL-750-QC.',axleWarn_vehicle:'Prévu pour les camions CL-625 et CL-750-QC (essieux CL-W, voies de roues à 1,8 m).',axleWarn_overhang:'Sc > 0,6 S : hors du domaine du tableau 5.5, γc extrapolé.',axleWarn_width:'B = (N − 1) S + 2 Sc est inférieure à Wc : vérifiez S, Sc et Wc.',axleWarn_le_clamped:'Le borné entre 3 et 60 m (art. 5.6.4.6).',axleWarn_dve_capped:'DVE limité à 3,0 m.',axleSpan:'Travée',axleSupport:'Appui',axleMomInt:'Moment · poutre int.',axleMomExt:'Moment · poutre ext.',axleShear:'Cisaillement',axleShearInt:'FT poutre int.',axleShearExt:'FT poutre ext. × Fs',axleMinNote:'min : FT gouverné par la borne 1,05 n RL / N (ÉLUL) ou 1,05 / N (ÉLF).',axleMethod:'Méthode et hypothèses',axleMethodBody:'FT = S / (DT γc (1 + μλ + γe)) avec DT, λ, γc et γe des tableaux 5.3 à 5.7 (classes A et B), μ = (We − 3,3)/0,6 ≤ 1,0 et We = Wc/n (tableau 3.5). Le suit la figure 5.1 : L pour une travée simple; 0,75 L (travée de rive), 0,5 L (travée intérieure) et 0,20 (L1 + L2) sur pile (S6-25, au lieu de 0,25) pour une poutre continue; culée intégrale (appui encastré ou ressort) : 0,6 L, 0,15 L + h à la culée et 0,25 (L1 + L2) sur pile (figure 5.1 d). Une travée isostatique sépare le pont en parties indépendantes. DVE (figure 5.2) : camion centré dans la voie de rive, roues à ± 0,9 m, DVE ≤ 3,0 m, avec B = (N − 1) S + 2 Sc. Fs (art. 5.6.6.2) majore le cisaillement de la poutre extérieure.',axleInterpret:'Lecture des tableaux',axleInterpretBody:'γe (tableau 5.7) s’ajoute dans la parenthèse : 1 + μλ + γe. Pour le moment extérieur à l’ÉLF avec n ≥ 3 voies, λ = 0,0 (tableau 5.3). Le cisaillement sur pile d’une poutre continue utilise γc = (S/4,5)^0,15 ≤ 0,9 (tableau 5.6), les autres régions (S/2,0)^0,25 ≤ 1,0.',axleApplyBody:'Appliqué, FT multiplie les effets des essieux (CMD et facteurs inclus) : M par le FT moment de sa zone, V par le FT cisaillement de la même zone. Les zones M− s’étendent sur 0,20 L de part et d’autre d’une pile (0,15 L à une culée intégrale), comme Le à la figure 5.1. La charge de voie, la flèche et les réactions restent celles d’une voie complète. FT remplace alors le facteur d’essieu saisi.',axleReplaces:'Remplacé par FT S6-25 par zone pour M et V',axleCaption:'FT S6-25',axleNotes:'Méthode, lecture des tableaux et application'});
Object.assign(words.en,{axleTab:'FT · S6-25',axleTitle:'Truck load fraction FT',axleSub:'Slab-on-girder bridge · CSA S6-25, cl. 5.6.4',axleEnable:'Compute the truck load fraction',axleApply:'Apply FT to M and V (by zone)',axleOpen:'Inputs and tables ↗',axleData:'Deck data',axleZones:'FT applied by zone',girdersN:'Girders N',spacingS:'Spacing S (m)',overhangSc:'Overhang Sc (m)',carriagewayWc:'Carriageway Wc (m)',roadClass:'Highway class',classAB:'A or B',skewPsi:'Skew ψ (°)',hLeft:'Integral abutment h₁ (m)',hRight:'Integral abutment h₂ (m)',girderType:'Girder',interiorGirder:'Interior',exteriorGirder:'Exterior',limitState:'Limit state',ulsState:'ULS / SLS1',flsState:'FLS / SLS2',axleComputing:'Computing…',axleOnlyCanadian:'Available for the CL-625 and CL-750-QC trucks.',axleWarn_vehicle:'Intended for the CL-625 and CL-750-QC trucks (CL-W axles, 1.8 m wheel lines).',axleWarn_overhang:'Sc > 0.6 S: outside Table 5.5, γc extrapolated.',axleWarn_width:'B = (N − 1) S + 2 Sc is less than Wc: check S, Sc and Wc.',axleWarn_le_clamped:'Le limited to 3–60 m (cl. 5.6.4.6).',axleWarn_dve_capped:'DVE limited to 3.0 m.',axleSpan:'Span',axleSupport:'Support',axleMomInt:'Moment · int. girder',axleMomExt:'Moment · ext. girder',axleShear:'Shear',axleShearInt:'FT int. girder',axleShearExt:'FT ext. girder × Fs',axleMinNote:'min: FT governed by the 1.05 n RL / N (ULS) or 1.05 / N (FLS) floor.',axleMethod:'Method and assumptions',axleMethodBody:'FT = S / (DT γc (1 + μλ + γe)) with DT, λ, γc and γe from Tables 5.3 to 5.7 (classes A and B), μ = (We − 3.3)/0.6 ≤ 1.0 and We = Wc/n (Table 3.5). Le follows Figure 5.1: L for a simple span; 0.75 L (end span), 0.5 L (interior span) and 0.20 (L1 + L2) over a pier (S6-25, instead of 0.25) for a continuous girder; integral abutment (fixed or spring support): 0.6 L, 0.15 L + h at the abutment and 0.25 (L1 + L2) over the pier (Figure 5.1 d). A simple span splits the bridge into independent parts. DVE (Figure 5.2): truck centred in the edge lane, wheels at ± 0.9 m, DVE ≤ 3.0 m, with B = (N − 1) S + 2 Sc. Fs (cl. 5.6.6.2) increases exterior-girder shear.',axleInterpret:'Reading of the tables',axleInterpretBody:'γe (Table 5.7) is added inside the bracket: 1 + μλ + γe. For the exterior moment at FLS with n ≥ 3 lanes, λ = 0.0 (Table 5.3). Shear over a pier of a continuous girder uses γc = (S/4.5)^0.15 ≤ 0.9 (Table 5.6), other regions (S/2.0)^0.25 ≤ 1.0.',axleApplyBody:'When applied, FT multiplies the axle effects (DLA and factors included): M by the moment FT of its zone, V by the shear FT of the same zone. M− zones extend 0.20 L on each side of a pier (0.15 L at an integral abutment), as Le in Figure 5.1. The lane load, deflection and reactions keep one full lane. FT then replaces the entered axle factor.',axleReplaces:'Replaced by S6-25 FT per zone for M and V',axleCaption:'S6-25 FT',axleNotes:'Method, reading of the tables and application'});
let axleData=null,axleTimer=null,axleToken=0;
function axleSettings(){
 model.distribution??={enabled:false,apply:false,girders:6,spacing:3.25,overhang:1.73,carriageway:18.8,road_class:'AB',skew:0,h_left:3,h_right:3,girder:'interior',state:'ULS'};
 return model.distribution;
}
function axleApplied(){const d=axleSettings();return d.enabled&&d.apply;}
function axleCanadian(){return ['CL625','CL750QC'].includes(model.live.vehicle);}
function axleIntegral(){const s=model.supports,n=model.spans.length;return [['fixed','spring'].includes(s[0])&&!model.spans[0].simple,['fixed','spring'].includes(s[n])&&!model.spans[n-1].simple];}
function axleWhere(where){const [kind,k]=where.split(':');return `${t(kind==='span'?'axleSpan':'axleSupport')} ${k}`;}
function axleChoice(){
 const d=axleSettings();
 return `<div class="field-row">${select(axleSlab()?'portionType':'girderType','distribution.girder',d.girder,[['interior',t('interiorGirder')],['exterior',t('exteriorGirder')]])}${select('limitState','distribution.state',d.state,[['ULS',t('ulsState')],['FLS',t('flsState')]])}</div>${d.girder==='exterior'&&!axleDeck()?`<label class="toggle-row"><input type="checkbox" data-path="distribution.fs_dead" ${d.fs_dead!==false?'checked':''}>${t('fsDead')}</label>`:''}`;
}
// Left panel: switch, the two choices and a link; the deck data live in the tab.
function axleGroupMeta(){
 const d=axleSettings();if(!axleApplied())return t('offShort');
 return `✓ ${t(d.girder==='interior'?'interiorGirder':'exteriorGirder')} · ${t(d.state==='ULS'?'ulsState':'flsState')}`;
}
// v0.9.6: one place for the FT settings, the FT tab. The left panel only
// shows the state (off, computed, applied) and opens the tab.
function axleCard(){
 const d=axleSettings(),on=axleApplied();
 let html=`<section class="axle-card${on?' on':''}"><label class="toggle-row axle-switch"><input type="checkbox" id="ft-apply" ${on?'checked':''}>${t('axleApplySwitch')}</label>`;
 if(on)html+=`<p class="axle-choice-summary">${t(d.girder==='interior'?'interiorGirder':'exteriorGirder')} · ${t(d.state==='ULS'?'ulsState':'flsState')}</p><div class="axle-mini" id="axle-mini">${axleMiniHtml()}</div>`;
 else if(!axleCanadian())html+=`<p class="help">${t('axleOnlyCanadian')}</p>`;
 return html+`<button type="button" class="axle-open-button" id="axle-open">${t('axleSettingsOpen')}</button></section>`;
}
function axleRange(values){const lo=Math.min(...values),hi=Math.max(...values);return Math.abs(hi-lo)<5e-4?fmt(lo,3):`${fmt(lo,3)}–${fmt(hi,3)}`;}
function axleMiniHtml(){
 if(!axleData)return `<span>${t('axleComputing')}</span>`;
 const z=axleData.zones;return `<span>FT M <b>${axleRange(z.map(v=>v.FT_M))}</b></span><span>FT V <b>${axleRange(z.map(v=>v.FT_V_raw??v.FT_V))}</b></span>`;
}
function axleDerivedHtml(){
 if(!axleData)return `<span>${t('axleComputing')}</span>`;
 const v=axleData.derived,slabType=v.Be!==undefined;
 if(v.deck)return [[`${t('overallWidth')} B = (N−1)·S + 2·Sc`,fmt(v.B,2)+' m','hl'],[t('curbWidth'),fmt(v.curb,2)+' m'],['n',v.n],['RL',fmt(v.RL,2)],['We',fmt(v.We,2)+' m'],['μ',fmt(v.mu,3)],[t('axleTables'),v.table],[t('axleWheels'),v.wheels.map(x=>fmt(x,2)).join(' / ')+' m'],[t('axleLever'),fmt(v.lever,3)],['Fs','1,0']].map(([k,x,cls])=>`<span${cls?' class="axle-hl"':''}>${k} <b>${x}</b></span>`).join('');
 const items=slabType?[['B',fmt(v.B,2)+' m'],['Be',fmt(v.Be,2)+' m'],['n',v.n],['RL',fmt(v.RL,2)],['We',fmt(v.We,2)+' m'],['μ',fmt(v.mu,3)],['Fs',v.spans.map(s=>fmt(s.Fs,3)).join(' / ')],[t('perMetre'),'✓']]:[[`${t('overallWidth')} B = (N−1)·S + 2·Sc`,fmt(v.B,2)+' m','hl'],[t('curbWidth'),fmt(v.curb,2)+' m'],['n',v.n],['RL',fmt(v.RL,2)],['We',fmt(v.We,2)+' m'],['μ',fmt(v.mu,3)],['DVE',fmt(v.DVE,3)+' m'],['Fs',v.spans.map(s=>fmt(s.Fs,3)).join(' / ')]];
 return items.map(([k,x,cls])=>`<span${cls?' class="axle-hl"':''}>${k} <b>${x}</b></span>`).join('');
}
function axleWarningsHtml(){return (axleData?.warnings||[]).filter(w=>w!=='dve_capped').map(w=>`<p class="axle-warning">⚠ ${t('axleWarn_'+w)}</p>`).join('');}
function axleRefresh(){
 const d=axleSettings();
 // v0.9.6: the FT tab is always shown; FT stays off until the user enables it.
 $('#axle-tab')?.classList.remove('hidden');
 const mini=$('#axle-mini');if(mini)mini.innerHTML=axleMiniHtml();
 if(axleDialogOpen())renderAxleResults();
}
function axleChanged(){
 const d=axleSettings();clearTimeout(axleTimer);
 if(!axleApplied()&&!axleDialogOpen()){axleData=null;axleRefresh();return;}
 if($$('input[data-path^="distribution."]').some(el=>!el.validity.valid||el.value===''))return;
 const token=++axleToken;
 axleTimer=setTimeout(async()=>{
  try{const m=clone(model);m.distribution.enabled=true;const data=await solver.request('axle_factor',{model:m});if(token!==axleToken)return;axleData=data;}
  catch(e){console.error(e);if(token!==axleToken)return;axleData=null;}
  axleRefresh();
 },180);
}
// Tab: the inputs are drawn once (typing keeps the focus); results refresh below.
function renderAxleView(){
 if(typeof axleDialogHead==='function')axleDialogHead();
 const host=$('#axle-body');if(!host)return;const d=axleSettings(),[left,right]=axleIntegral();
 // Bridge type first: slab-on-girder now, slab / voided slab prepared (5.6.5).
 const type=select('bridgeType','distribution.bridge_type',d.bridge_type,[['slab_on_girder',t('slabOnGirder')],['slab',t('slabSolid')],['voided_slab',t('slabVoided')],...AXLE_DECKS.map(k=>[k,t('deck_'+k)])]);
 const cls=select('roadClass','distribution.road_class',d.road_class,[['AB',t('classAB')],['CD',t('classCD')]]);
 const common=[field('carriagewayWc','distribution.carriageway',d.carriageway,'',{min:1.01,max:60}),field('skewPsi','distribution.skew',d.skew,'',{min:0,max:45})];
 // Slab bridges: B and the equivalent width Be (5.5.2, B by default); voided slabs also S.
 const inputs=axleSlab()?[type,cls,field('slabWidthB','distribution.slab_width',d.slab_width,'',{min:1.01,max:60}),field('equivalentWidthBe','distribution.equivalent_width',d.equivalent_width??d.slab_width,'',{min:1.01,max:60}),...(d.bridge_type==='voided_slab'?[field('voidSpacingS','distribution.spacing',d.spacing,'',{min:.31,max:10})]:[]),...common]:[type,cls,field('girdersN','distribution.girders',d.girders,'',{min:1,max:40,step:1}),field('spacingS','distribution.spacing',d.spacing,'',{min:.31,max:10}),field('overhangSc','distribution.overhang',d.overhang,'',{min:0,max:6}),...common];
 // v1.01: grid, aluminum and wood decks on steel girders: no skew (Fs = 1),
 // deck thickness (grid, laminated wood) and the lever-rule wheel distance.
 if(axleDeck()){inputs.splice(inputs.indexOf(common[1]),1);
  if(['steel_grid','wood_laminated'].includes(d.bridge_type))inputs.push(field('deckThickness','distribution.deck_thickness',d.deck_thickness??150,'',{min:10,max:600}));
  inputs.push(field('wheelEdge','distribution.wheel_edge',d.wheel_edge??0.6,'',{min:0,max:3}));}
 // v1.04: fixed or spring ends: integral abutment (Fig. 5.1 d) or rigid frame (Fig. C5.7).
 const frame=d.le_method==='frame';
 if(left||right)inputs.push(select('leMethod','distribution.le_method',d.le_method||'integral',[['integral',t('leIntegral')],['frame',t('leFrame')]]));
 if(left)inputs.push(field(frame?'hLeftFrame':'hLeft','distribution.h_left',d.h_left,'',{min:0,max:30}));
 if(right)inputs.push(field(frame?'hRightFrame':'hRight','distribution.h_right',d.h_right,'',{min:0,max:30}));
 host.innerHTML=`<div class="axle-view"><div class="axle-inputs"><div class="axle-grid">${inputs.join('')}</div><div class="axle-choice">${axleChoice()}</div>${left||right?'':`<p class="help axle-frame-hint">${t('leFrameHint')}</p>`}<details class="axle-le" id="axle-le"${Object.keys(d.le_override||{}).length?' open':''}><summary>${t('leManualTitle')}</summary><div id="axle-le-grid"></div></details></div><div id="axle-results"></div><details class="axle-notes"><summary>${t('axleNotes')}</summary><div class="method-content"><h3>${t('axleDefsTitle')}</h3><dl class="axle-defs">${axleDefinitions().map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl><h3>${t('axleMethod')}</h3><p>${t('axleMethodBody')}</p>${axleSlab()?`<p>${t('axleSlabNote')}</p>`:''}${axleDeck()?`<p>${t('axleDeckNote')}</p>`:''}<h3>${t('axleInterpret')}</h3><p>${t('axleInterpretBody')}</p><p>${t('axleApplyBody')}</p></div></details></div>`;
 renderAxleResults();
}
function renderAxleResults(){
 const host=$('#axle-results');if(!host)return;
 if(!axleData){host.innerHTML=`<p class="help">${t('axleComputing')}</p>`;return;}
 axleLeGrid();
 const a=axleData,dv=a.derived,nspan=dv.spans.length,d=axleSettings();
 const cols=[];
 for(let s=1;s<=nspan+1;s++){
  const neg=dv.negative.find(x=>x.support===s);if(neg)cols.push({where:`support:${s}`,sign:'-',label:`${t('axleSupport')} ${s}`,Le:neg.Le,rule:neg.rule});
  if(s<=nspan){const pos=dv.positive.find(x=>x.span===s);cols.push({where:`span:${s}`,sign:'+',label:`${t('axleSpan')} ${s}`,Le:pos.Le,rule:pos.rule});}
 }
 const head=`<colgroup><col class="axle-labelcol">${cols.map(()=>'<col>').join('')}</colgroup><thead><tr><th></th>${cols.map(c=>`<th>${c.label} <small>${c.sign==='+'?'M+':'M−'}</small></th>`).join('')}</tr></thead>`;
 // Applied FT by zone, for the selected girder and limit state.
 // v1.03: FT V is shown without the skew factor; Fs has its own row and the
 // analysis applies FT V × Fs to the exterior-girder shear.
 const zones=a.zones.map(z=>`<td><b>${fmt(z.FT_M,3)}</b></td>`),zonesV=a.zones.map(z=>`<td><b>${fmt(z.FT_V_raw??z.FT_V,3)}</b></td>`);
 let html=`<div class="axle-derived">${axleDerivedHtml()}</div>${axleWarningsHtml()}`;
 html+=`<h3>${t('axleZones')} · ${t(d.girder==='interior'?'interiorGirder':'exteriorGirder')} · ${t(d.state==='ULS'?'ulsState':'flsState')}</h3><table class="axle-table-view axle-zones"><colgroup><col class="axle-labelcol">${a.zones.map(()=>'<col>').join('')}</colgroup><thead><tr><th></th>${a.zones.map(z=>`<th>${axleWhere(z.where)} <small>${z.sign==='+'?'M+':'M−'} · ${fmt(z.x0,2)}–${fmt(z.x1,2)} m</small></th>`).join('')}</tr></thead><tbody><tr class="axle-ftrow"><th>FT M</th>${zones.join('')}</tr><tr class="axle-ftrow"><th>FT V</th>${zonesV.join('')}</tr><tr class="axle-fsrow"><th>Fs</th>${a.zones.map(z=>`<td>${Number.isFinite(z.Fs)?fmt(z.Fs,3):'·'}</td>`).join('')}</tr></tbody></table>`;
 if(a.zones.some(z=>Math.abs(z.FT_V-(z.FT_V_raw??z.FT_V))>5e-4))html+=`<p class="help">${t('axleFsNote')}</p>`;
 const cell=(state,girder,effect,c,key)=>{const r=a.rows.find(r=>r.state===state&&r.girder===girder&&r.effect===effect&&r.where===c.where&&r.sign===c.sign);if(!r)return '<td class="axle-empty">·</td>';const ft=key==='FT'||key==='FT_Fs';return `<td class="${ft?'axle-ftcell':''}">${fmt(r[key],3)}${ft&&r.minimum_governs?'<sup>min</sup>':''}</td>`;};
 const row=(label,fn,cls='')=>`<tr class="${cls}"><th>${label}</th>${cols.map(fn).join('')}</tr>`;
 const group=label=>`<tr class="axle-group"><th colspan="${cols.length+1}">${label}</th></tr>`;
 const block=state=>{
  let h=`<h3>${t(state==='ULS'?'ulsState':'flsState')}</h3><table class="axle-table-view${state===d.state?' selected':''}">${head}<tbody>`;
  // v0.9.96: general expression, then its numeric application (two rows).
  h+=row(t('axleLeRule'),c=>`<td>Le = ${c.rule==='manual'?`<em>${t('leManual')}</em>`:esc(c.rule)}</td>`)+row('Le (m)',c=>`<td>${axleLeApplied(c)}</td>`);
  // Slab bridges: same tables for both portions, no γc / γe (Tables 5.1 / 5.2).
  if(dv.Be!==undefined){
   h+=group(t('axleMoment'))+row('DT',c=>cell(state,'interior','moment',c,'DT'))+row('λ',c=>cell(state,'interior','moment',c,'lambda'))+row('FT',c=>cell(state,'interior','moment',c,'FT'),'axle-ftrow');
   h+=group(t('axleShear'))+row('DT',c=>cell(state,'interior','shear',c,'DT'))+row(t('axleSlabShearInt'),c=>cell(state,'interior','shear',c,'FT'),'axle-ftrow')+row(t('axleSlabShearExtRaw'),c=>cell(state,'exterior','shear',c,'FT'))+row(t('axleSlabShearExt'),c=>cell(state,'exterior','shear',c,'FT_Fs'),'axle-ftrow');
   return h+`</tbody></table>`;
  }
  if(dv.deck){
   for(const girder of ['interior','exterior'])h+=group(t(girder==='interior'?'axleMomInt':'axleMomExt'))+row('DT',c=>cell(state,girder,'moment',c,'DT'))+row('λ',c=>cell(state,girder,'moment',c,'lambda'))+row('γc',c=>cell(state,girder,'moment',c,'gamma_c'))+row('FT',c=>cell(state,girder,'moment',c,'FT'),'axle-ftrow');
   h+=group(t('axleShear'))+row('DT',c=>cell(state,'interior','shear',c,'DT'))+row('γc',c=>cell(state,'interior','shear',c,'gamma_c'))+row(t('axleShearInt'),c=>cell(state,'interior','shear',c,'FT'),'axle-ftrow')+row(t('axleLever'),c=>cell(state,'exterior','shear',c,'lever'))+row(t('axleShearExtDeck'),c=>cell(state,'exterior','shear',c,'FT'),'axle-ftrow');
   return h+`</tbody></table>`;
  }
  h+=group(t('axleMomInt'))+row('DT',c=>cell(state,'interior','moment',c,'DT'))+row('λ',c=>cell(state,'interior','moment',c,'lambda'))+row('γc',c=>cell(state,'interior','moment',c,'gamma_c'))+row('FT',c=>cell(state,'interior','moment',c,'FT'),'axle-ftrow');
  h+=group(t('axleMomExt'))+row('DT',c=>cell(state,'exterior','moment',c,'DT'))+row('λ',c=>cell(state,'exterior','moment',c,'lambda'))+row('γc',c=>cell(state,'exterior','moment',c,'gamma_c'));
  if(state==='FLS')h+=row('γe',c=>cell(state,'exterior','moment',c,'gamma_e'));
  h+=row('FT',c=>cell(state,'exterior','moment',c,'FT'),'axle-ftrow');
  h+=group(t('axleShear'))+row('DT',c=>cell(state,'interior','shear',c,'DT'))+row('γc',c=>cell(state,'interior','shear',c,'gamma_c'))+row(t('axleShearInt'),c=>cell(state,'interior','shear',c,'FT'),'axle-ftrow')+row(t('axleShearExtRaw'),c=>cell(state,'exterior','shear',c,'FT'))+row(t('axleShearExt'),c=>cell(state,'exterior','shear',c,'FT_Fs'),'axle-ftrow');
  return h+`</tbody></table>`;
 };
 host.innerHTML=html+`<div class="axle-blocks">${block('ULS')}${block('FLS')}</div><p class="help">${t('axleMinNote')}</p>`;
}
// Thin markers of the applied zones on the M and V diagrams.
function axleChartMarks(key,X,G){
 const ft=result?.ft;if(!ft||!['V','M','D'].includes(key))return '';
 let svg='';ft.zones.forEach((z,i)=>{
  if(i)svg+=`<line x1="${X(z.x0)}" x2="${X(z.x0)}" y1="${G.top-G.u(12)}" y2="${G.bot+G.u(6)}" stroke="#c9a24f" stroke-dasharray="1.5 2.5"/>`;
  svg+=`<text class="axle-mark" x="${X((z.x0+z.x1)/2)}" y="${G.top-G.u(4)}" text-anchor="middle">${key==='V'&&Math.abs(z.FT_V-(z.FT_V_raw??z.FT_V))>5e-4?'FT·Fs':'FT'} ${fmt(key==='V'?z.FT_V:z.FT_M,3)}</text>`;
 });
 return svg;
}
// v0.9.2: own subsection, bridge type, classes C/D, text definitions, FT on the
// whole live load (M, V, δ, R) and Fs on the exterior-girder dead-load shear.
Object.assign(words.fr,{axleGroup:'Facteur d’essieu FT',bridgeType:'Type de pont',slabOnGirder:'Dalle sur poutres',slabBridge:'Dalle ou dalle évidée (à venir)',classCD:'C ou D',axleWarn_cd_lanes:'Classes C et D : le tableau A5.3.3 s’arrête à 3 voies; la ligne n = 3 est utilisée.',axleApply:'Appliquer FT (M, V, δ, R par zone)',axleReplaces:'Remplacé par FT S6-25 par zone (toute la surcharge)',axleDefsTitle:'Définition des paramètres',
 axleMethodBody:'FT découle du rapport entre l’espacement des poutres et une largeur de répartition du camion, corrigée par des coefficients des tableaux 5.3 (classes A et B) ou A5.3.3 (classes C et D), 5.4 à 5.7 de la S6-25, puis il est borné vers le bas par une valeur minimale. Le suit la figure 5.1 : toute la travée pour une travée simple; 75 % de la travée de rive, 50 % d’une travée intérieure et 20 % de la somme des deux travées sur une pile (S6-25) pour une poutre continue; avec une culée intégrale, 60 % de la travée, 15 % de la travée plus la hauteur de culée à la culée et 25 % de la somme des travées sur pile. Une travée isostatique sépare le pont en parties indépendantes.',
 axleApplyBody:'Appliqué, FT s’applique à toute la surcharge d’une voie (camions et charge de voie, ML et VL), zone par zone : M et la flèche par le FT moment de la zone, V et la réaction d’appui par le FT cisaillement de la zone qui contient l’appui (Me d’un encastrement : FT moment). Les zones M− s’étendent sur 20 % de chaque travée de part et d’autre d’une pile (25 % avec culées intégrales, 15 % à une culée intégrale). Pour une poutre extérieure, le cisaillement et les réactions des charges permanentes sont majorés par le coefficient de biais Fs. FT remplace alors le facteur d’essieu saisi.'});
Object.assign(words.en,{axleGroup:'Truck load fraction FT',bridgeType:'Bridge type',slabOnGirder:'Slab on girders',slabBridge:'Slab or voided slab (coming)',classCD:'C or D',axleWarn_cd_lanes:'Classes C and D: Table A5.3.3 stops at 3 lanes; the n = 3 row is used.',axleApply:'Apply FT (M, V, δ, R by zone)',axleReplaces:'Replaced by S6-25 FT by zone (whole live load)',axleDefsTitle:'Definition of the parameters',
 axleMethodBody:'FT comes from the ratio of the girder spacing to a truck load distribution width, corrected by the factors of Tables 5.3 (classes A and B) or A5.3.3 (classes C and D) and 5.4 to 5.7 of S6-25, then bounded below by a minimum value. Le follows Figure 5.1: the whole span for a simple span; 75% of an end span, 50% of an interior span and 20% of the sum of both spans over a pier (S6-25) for a continuous girder; with an integral abutment, 60% of the span, 15% of the span plus the abutment height at the abutment and 25% of the sum of the spans over the pier. A simple span splits the bridge into independent parts.',
 axleApplyBody:'When applied, FT applies to the whole live load of one lane (trucks and lane load, ML and VL), zone by zone: M and deflection by the moment FT of the zone, V and the support reaction by the shear FT of the zone holding the support (Me of a fixed support: moment FT). M− zones extend over 20% of each span on both sides of a pier (25% with integral abutments, 15% at an integral abutment). For an exterior girder, the dead-load shear and reactions are increased by the skew factor Fs. FT then replaces the entered axle factor.'});
function axleDefinitions(){
 const fr=lang==='fr';
 return fr?[
  ['FT','Fraction de charge de camion : part de l’effet d’une voie de circulation reprise par une poutre.'],
  ['N','Nombre de poutres longitudinales sur la largeur du tablier.'],
  ['S','Espacement entre les axes de deux poutres voisines.'],
  ['Sc','Porte-à-faux : distance entre la rive libre de la dalle et l’axe de l’âme de la poutre de rive.'],
  ['Wc','Largeur carrossable : largeur de la chaussée entre les bordures ou glissières.'],
  ['B','Largeur du pont, déduite du nombre de poutres, de leur espacement et des porte-à-faux.'],
  ['n','Nombre de voies de calcul, selon la largeur carrossable (tableau 3.5).'],
  ['RL','Facteur de modification qui réduit les charges quand plusieurs voies sont chargées en même temps (tableau 3.6).'],
  ['We','Largeur d’une voie de calcul : largeur carrossable partagée entre les voies.'],
  ['μ','Coefficient de modification de la largeur de voie : tient compte d’une voie plus large que la voie de référence, plafonné à 1.'],
  ['λ','Paramètre de largeur de voie : sensibilité de la répartition à la largeur de voie.'],
  ['DT','Largeur de répartition de la charge de camion : largeur de tablier sur laquelle le camion est réparti, selon l’effet, l’état limite et Le.'],
  ['γc','Coefficient de correction de la répartition selon la poutre (intérieure, extérieure, cisaillement) et la géométrie.'],
  ['γe','Coefficient d’effet de rive pour la poutre extérieure à l’ÉLF et à l’ÉLUT2, selon DVE et Le.'],
  ['DVE','Distance entre la rive du tablier et la roue du camion le plus proche, camion centré dans la voie de rive (au plus 3,0 m).'],
  ['Le','Portée équivalente entre les points d’inflexion de l’effet considéré (figure 5.1).'],
  ['ψ','Angle de biais des lignes d’appui.'],
  ['Fs','Coefficient de biais : majore le cisaillement de la poutre extérieure près du coin obtus.'],
  [t('roadClass'),'Classe de la route selon le débit de camions; A et B : tableau 5.3, C et D : tableau A5.3.3.'],
  ['ÉLUL / ÉLUT1, ÉLF / ÉLUT2','États limites ultimes et d’utilisation 1, puis fatigue et utilisation 2 (dont la flèche statique).']
 ]:[
  ['FT','Truck load fraction: share of the effect of one traffic lane carried by one girder.'],
  ['N','Number of longitudinal girders across the deck.'],
  ['S','Centre-to-centre spacing of two adjacent girders.'],
  ['Sc','Overhang: distance from the free edge of the slab to the web centreline of the exterior girder.'],
  ['Wc','Carriageway width: roadway width between curbs or barriers.'],
  ['B','Bridge width, derived from the number of girders, their spacing and the overhangs.'],
  ['n','Number of design lanes, from the carriageway width (Table 3.5).'],
  ['RL','Modification factor reducing the loads when several lanes are loaded together (Table 3.6).'],
  ['We','Width of a design lane: carriageway width shared between the lanes.'],
  ['μ','Lane width modification factor: accounts for a lane wider than the reference lane, capped at 1.'],
  ['λ','Lane width parameter: sensitivity of the distribution to the lane width.'],
  ['DT','Truck load distribution width: deck width over which the truck is distributed, by effect, limit state and Le.'],
  ['γc','Correction factor of the distribution by girder (interior, exterior, shear) and geometry.'],
  ['γe','Edge factor for the exterior girder at FLS and SLS2, from DVE and Le.'],
  ['DVE','Distance from the deck edge to the nearest truck wheel, truck centred in the edge lane (3.0 m at most).'],
  ['Le','Equivalent span between the inflection points of the effect considered (Figure 5.1).'],
  ['ψ','Skew angle of the support lines.'],
  ['Fs','Skew factor: increases the exterior-girder shear near the obtuse corner.'],
  [t('roadClass'),'Highway class by truck traffic; A and B: Table 5.3, C and D: Table A5.3.3.'],
  ['ULS / SLS1, FLS / SLS2','Ultimate and serviceability 1 limit states, then fatigue and serviceability 2 (including static deflection).']
 ];
}
// v0.9.3: slab and voided-slab bridges (5.6.4.2, 5.6.5), effects per metre of width.
function axleSlab(){return ['slab','voided_slab'].includes(axleSettings().bridge_type);}
Object.assign(words.fr,{slabSolid:'Dalle pleine',slabVoided:'Dalle évidée',slabWidthB:'Largeur de la dalle B (m)',equivalentWidthBe:'Largeur équivalente Be (m)',voidSpacingS:'Espacement des évidements S (m)',portionType:'Portion',perMetre:'par mètre de largeur',axleMoment:'Moment',axleWarn_slab_width:'B est inférieure à Wc : vérifiez la largeur de la dalle.',axleWarn_equivalent_width:'Be dépasse B : Be ne peut que réduire B (bords amincis, art. 5.5.2).',axleSlabNote:'Dalle : FT = B / (Be DT (1 + μλ)) par mètre de largeur (art. 5.6.4.2), tableaux 5.1 et 5.2 (A, B) ou A5.3.1 et A5.3.2 (C, D), identiques pour les portions intérieure et extérieure. Les effets appliqués sont par mètre de largeur : saisissez les charges permanentes par mètre. Fs des dalles (1 + sin(2ψ − 10°), ou 1 + 0,5 sin(…) en continu, ≥ 1) majore le cisaillement de la portion extérieure : surcharge et charges permanentes. Évidements espacés de moins de 2,0 m : DT de cisaillement × (S/2,0)^0,25. Cisaillement ÉLF/ÉLUT2, dalle pleine, n ≥ 2 : 3,20 + 0,10 Le retenu pour toutes les classes.'});
Object.assign(words.en,{slabSolid:'Solid slab',slabVoided:'Voided slab',slabWidthB:'Slab width B (m)',equivalentWidthBe:'Equivalent width Be (m)',voidSpacingS:'Void spacing S (m)',portionType:'Portion',perMetre:'per metre of width',axleMoment:'Moment',axleWarn_slab_width:'B is less than Wc: check the slab width.',axleWarn_equivalent_width:'Be exceeds B: Be can only reduce B (tapered edges, cl. 5.5.2).',axleSlabNote:'Slab: FT = B / (Be DT (1 + μλ)) per metre of width (cl. 5.6.4.2), Tables 5.1 and 5.2 (A, B) or A5.3.1 and A5.3.2 (C, D), the same for the interior and exterior portions. Applied effects are per metre of width: enter the dead loads per metre. The slab Fs (1 + sin(2ψ − 10°), or 1 + 0.5 sin(…) when continuous, ≥ 1) increases the exterior-portion shear: live and dead loads. Web lines closer than 2.0 m: shear DT × (S/2.0)^0.25. FLS/SLS2 shear, solid slab, n ≥ 2: 3.20 + 0.10 Le used for all classes.'});
(function(){
 const base=axleDefinitions;
 axleDefinitions=function(){
  const list=base(),fr=lang==='fr';
  if(!axleSlab())return list;
  return [...list.filter(([k])=>!['N','S','Sc','B','DVE','γc','γe'].includes(k)),
   ['B',fr?'Largeur réelle de la dalle.':'Actual slab width.'],
   ['Be',fr?'Largeur équivalente d’une dalle à bords amincis : largeur d’une dalle pleine de même aire (art. 5.5.2); égale à B si les bords ne sont pas amincis.':'Equivalent width of a slab with tapered edges: width of a full-depth slab of the same area (cl. 5.5.2); equal to B when the edges are not tapered.'],
   ...(axleSettings().bridge_type==='voided_slab'?[['S',fr?'Espacement entre les axes des évidements.':'Centre-to-centre spacing of the voids.']]:[])];
 };
})();
Object.assign(words.fr,{axleSlabShearInt:'FT portion int.',axleSlabShearExt:'FT portion ext. × Fs'});
Object.assign(words.en,{axleSlabShearInt:'FT interior portion',axleSlabShearExt:'FT exterior portion × Fs'});
Object.assign(words.fr,{axleOffHint:'Aucun facteur d’essieu par défaut : cochez « Calculer la fraction de charge de camion » pour le calculer, puis « Appliquer » pour l’appliquer aux enveloppes.'});
Object.assign(words.en,{axleOffHint:'No axle factor by default: tick “Compute the truck load fraction” to compute it, then “Apply” to apply it to the envelopes.'});
Object.assign(words.fr,{axleStateOff:'Non activé : aucun facteur d’essieu sur les résultats.',axleStateComputed:'Calculé, non appliqué aux enveloppes.',axleStateApplied:'Appliqué aux enveloppes.',axleSettingsOpen:'Régler le FT dans l’onglet FT · S6-25 ↗'});
Object.assign(words.en,{axleStateOff:'Off: no axle factor on the results.',axleStateComputed:'Computed, not applied to the envelopes.',axleStateApplied:'Applied to the envelopes.',axleSettingsOpen:'Set FT in the FT · S6-25 tab ↗'});

// v0.9.8: overall deck width shown first among the derived values.
Object.assign(words.fr,{overallWidth:'Largeur hors-tout',curbWidth:'Bordure (B − Wc)/2'});
Object.assign(words.en,{overallWidth:'Overall width',curbWidth:'Curb (B − Wc)/2'});

// v0.9.95: FT in its own floating window (like the stresses), opened from the
// Loads panel. The switch in the panel applies FT (off by default); the
// window always computes it.
Object.assign(words.fr,{axleApplySwitch:'Appliquer le FT S6-25 aux enveloppes',axleSettingsOpen:'Régler le FT…',axleWindowTitle:'Facteur d’essieu FT · S6-25'});
Object.assign(words.en,{axleApplySwitch:'Apply S6-25 FT to the envelopes',axleSettingsOpen:'Set FT…',axleWindowTitle:'Truck load fraction FT · S6-25'});
function axleDialogOpen(){return !!$('#axle-dialog')?.open;}
function axleDialogHead(){const dlg=$('#axle-dialog');if(!dlg)return;const h=dlg.querySelector('.sp-head');if(h)h.innerHTML=`<div><b>${t('axleWindowTitle')}</b><small>${t(axleDeck()?'axleSubDeck':'axleSub')}</small></div><button type="button" class="icon-button sp-close" data-axle-close title="${t('spClose')}">×</button>`;}
function axleOpenWindow(){
 if(!model)return;let dlg=$('#axle-dialog');
 if(!dlg){dlg=document.createElement('dialog');dlg.id='axle-dialog';dlg.className='section-dialog axle-dialog';dlg.innerHTML='<div class="sp-head"></div><div id="axle-body"></div>';document.body.appendChild(dlg);dlg.addEventListener('close',()=>{if(!axleApplied())axleData=null;});}
 axleDialogHead();qbFloat(dlg);renderAxleView();axleChanged();
}
document.addEventListener('click',e=>{
 if(e.target.closest('#axle-open')){axleOpenWindow();return;}
 if(e.target.closest('[data-axle-close]'))$('#axle-dialog')?.close();
});
// The switch sets both flags: applied = enabled and apply, as in the project file.
document.addEventListener('change',e=>{
 if(e.target.id!=='ft-apply'||!model)return;const d=axleSettings();d.enabled=d.apply=e.target.checked;
 renderInputs();changed();if(axleDialogOpen())renderAxleResults();
});
{const tr=translate;translate=function(){const r=tr.apply(this,arguments);axleDialogHead();if(axleDialogOpen())renderAxleView();return r;};}

// FT window: docked on the right so the model panel (and its switch) stays in view.
{const ow=axleOpenWindow;axleOpenWindow=function(){ow.apply(this,arguments);const dl=$('#axle-dialog');if(!dl)return;const w=Math.min(dl.offsetWidth,innerWidth-16);dl.style.left=`${Math.max(8,innerWidth-w-16)}px`;};}

// v0.9.96 (feedback 0.9.95): exterior-girder shear FT before and after Fs,
// and Le as a general expression then its numeric application.
Object.assign(words.fr,{axleShearExtRaw:'FT poutre ext.',axleSlabShearExtRaw:'FT portion ext.',axleLeRule:'Le (formule)'});
Object.assign(words.en,{axleShearExtRaw:'FT ext. girder',axleSlabShearExtRaw:'FT exterior portion',axleLeRule:'Le (expression)'});
function axleLeApplied(c){
 const L=model?.spans?.map(x=>x.length)||[],d=axleSettings(),f=(v,n=2)=>fmt(v,n),rule=String(c.rule||'');
 const [kind,num]=String(c.where).split(':'),k=Number(num);let expr='';
 const coef=Number((rule.match(/^([0-9]+,[0-9]+)/)||[])[1]?.replace(',','.'));
 if(kind==='span'){const l=L[k-1];expr=rule==='L'?`${f(l)}`:Number.isFinite(coef)?`${fmt(coef,2)} × ${f(l)}`:'';}
 else if(rule.includes('L1+L2')){const l1=L[k-2],l2=L[k-1];if(Number.isFinite(l1)&&Number.isFinite(l2))expr=`${fmt(coef,2)} × (${f(l1)} + ${f(l2)})`;}
 else if(rule.includes('+ h')){const left=k===1,l=left?L[0]:L.at(-1),h=left?d.h_left:d.h_right;expr=`${fmt(coef,2)} × ${f(l)} + ${f(h)}`;}
 return `${expr?expr+' = ':''}<b>${fmt(c.Le,3)}</b>`;
}

// ---- v1.01: steel grid, aluminum and transverse wood decks on steel girders ----
// (S6-25 5.6.7, Tables 5.8 to 5.12; classes C and D: A5.3.4, Tables A5.3.4,
// 5.9 and A5.3.5). Non-skewed bridges only (Fs = 1.0); exterior-girder shear by
// the lever rule, never below the interior-girder shear.
const AXLE_DECKS=['steel_grid','aluminum','wood_laminated','wood_plank'];
function axleDeck(){return AXLE_DECKS.includes(axleSettings().bridge_type);}
Object.assign(words.fr,{deck_steel_grid:'Grille d’acier sur poutres d’acier',deck_aluminum:'Aluminium sur poutres d’acier',deck_wood_laminated:'Bois lamellé transversal sur poutres d’acier',deck_wood_plank:'Madriers de bois sur poutres d’acier',deckThickness:'Épaisseur du tablier (mm)',axleSubDeck:'Tablier sur poutres d’acier · CSA S6-25, art. 5.6.7',wheelEdge:'Roue–chasse-roue (m)',axleLever:'R levier',axleShearExtDeck:'FT poutre ext.',axleTables:'Tableaux S6',axleWheels:'Roues (m du bord)',
 axleDeckNote:'Grille d’acier, aluminium ou bois sur poutres d’acier (art. 5.6.7; classes C et D : A5.3.4) : FT = S / (DT γc (1 + μλ)), DT et λ des tableaux 5.8 à 5.12 (A5.3.4 et A5.3.5 pour C et D), γc = 1 sauf l’aluminium (tableaux 5.10 et 5.11), sans γe. Grille : la ligne « moins de 100 mm » s’applique sous 100 mm. Bois lamellé : interpolation linéaire entre 140 et 290 mm. Ponts sans biais seulement (Fs = 1,0). Cisaillement de la poutre extérieure : statique simple, le tablier étant une poutre simple entre la poutre de rive et la première poutre intérieure (porte-à-faux inclus); un camion, deux lignes de roues de 1,8 m, roue extérieure à la distance saisie du chasse-roue; jamais moins que le cisaillement de la poutre intérieure.',
 axleWarn_wood_thickness:'Bois lamellé : épaisseur hors de 140–290 mm; la valeur limite du tableau 5.12 est utilisée.',axleWarn_alu_range:'Aluminium : le tableau 5.10 s’arrête à Le = 30 m et S = 3 m; γc est calculé avec ces limites.'});
Object.assign(words.en,{deck_steel_grid:'Steel grid deck on steel girders',deck_aluminum:'Aluminum deck on steel girders',deck_wood_laminated:'Transverse laminated wood deck on steel girders',deck_wood_plank:'Wood plank deck on steel girders',deckThickness:'Deck thickness (mm)',axleSubDeck:'Deck on steel girders · CSA S6-25, cl. 5.6.7',wheelEdge:'Wheel to curb (m)',axleLever:'Lever R',axleShearExtDeck:'FT ext. girder',axleTables:'S6 tables',axleWheels:'Wheels (m from edge)',
 axleDeckNote:'Steel grid, aluminum or wood deck on steel girders (cl. 5.6.7; classes C and D: A5.3.4): FT = S / (DT γc (1 + μλ)), DT and λ from Tables 5.8 to 5.12 (A5.3.4 and A5.3.5 for C and D), γc = 1 except aluminum (Tables 5.10 and 5.11), no γe. Grid: the “thinner than 100 mm” row applies below 100 mm. Laminated wood: linear interpolation between 140 and 290 mm. Non-skewed bridges only (Fs = 1.0). Exterior-girder shear: simple statics, the deck acting as a simple beam between the exterior girder and the first interior girder (overhang included); one truck, two wheel lines 1.8 m apart, outer wheel at the entered distance from the curb; never less than the interior-girder shear.',
 axleWarn_wood_thickness:'Laminated wood: thickness outside 140–290 mm; the Table 5.12 limit is used.',axleWarn_alu_range:'Aluminum: Table 5.10 stops at Le = 30 m and S = 3 m; γc uses these limits.'});
// Definitions of a deck: the lever-rule terms replace DVE, γe, ψ and Fs.
(function(){
 const base=axleDefinitions;
 axleDefinitions=function(){
  const list=base(),fr=lang==='fr';
  if(!axleDeck())return list;
  return [...list.filter(([k])=>!['DVE','γe','ψ','Fs'].includes(k)),
   [fr?'Épaisseur':'Thickness',fr?'Épaisseur du tablier : seuil de 100 mm pour la grille d’acier, interpolation entre 140 et 290 mm pour le bois lamellé.':'Deck thickness: 100 mm threshold for steel grids, interpolation between 140 and 290 mm for laminated wood.'],
   [fr?'Roue–chasse-roue':'Wheel to curb',fr?'Distance entre la face du chasse-roue (ou de la glissière) et la ligne de roues extérieure du camion de la règle du levier.':'Distance from the curb (or barrier) face to the outer wheel line of the lever-rule truck.'],
   [fr?'R levier':'Lever R',fr?'Part d’un camion reprise par la poutre extérieure par la statique (règle du levier).':'Share of one truck carried by the exterior girder by statics (lever rule).']];
 };
})();

// ---- v1.03: the summary table shows FT V without the skew factor ----
Object.assign(words.fr,{axleFsNote:'FT V est affiché sans le coefficient de biais. Le calcul applique FT V × Fs au cisaillement de la poutre (ou portion) extérieure.'});
Object.assign(words.en,{axleFsNote:'FT V is shown without the skew factor. The analysis applies FT V × Fs to the shear of the exterior girder (or portion).'});

// ---- v1.04: rigid frames (S6-25 Fig. C5.7) and Le entered by hand ----
// The grid is rebuilt only when the list of sub-parts changes, so typing keeps
// the focus; an empty cell takes the Le of the figure (shown as placeholder).
let axleLeKeys='';
function axleLeOrder(k){const [kind,n]=k.split(':');return 2*Number(n)-(kind==='support'?1:0);}
function axleLeGrid(){
 const host=$('#axle-le-grid'),fig=axleData?.derived?.le_figure;if(!host||!fig)return;
 const man=axleSettings().le_override||{},keys=Object.keys(fig).sort((a,b)=>axleLeOrder(a)-axleLeOrder(b));
 const sig=keys.join()+'|'+lang;
 if(sig!==axleLeKeys||!host.firstChild){
  axleLeKeys=sig;
  host.innerHTML=`<div class="axle-le-grid">${keys.map(k=>`<label class="field"><span>${axleWhere(k)} <small>${k.startsWith('span')?'M+':'M−'}</small></span><input type="text" inputmode="decimal" autocomplete="off" spellcheck="false" data-le="${k}" value="${qbFmtInput(man[k])}"><small class="axle-le-auto" data-le-auto="${k}"></small></label>`).join('')}</div><p class="help">${t('leManualHelp')}</p><button type="button" class="axle-le-reset" id="axle-le-reset">${t('leManualReset')}</button>`;
 }
 for(const k of keys){
  const inp=host.querySelector(`[data-le="${k}"]`),note=host.querySelector(`[data-le-auto="${k}"]`);
  if(inp){inp.placeholder=fmt(fig[k][0],2);if(document.activeElement!==inp)inp.value=qbFmtInput(man[k]);}
  if(note)note.textContent=`${t('leFigure')}${lang==='fr'?' :':':'} ${fig[k][1]} = ${fmt(fig[k][0],2)} m`;
 }
}
function axleLeCommit(){if(axleApplied())changed();else{updateProjectState();axleChanged();}}
document.addEventListener('change',e=>{
 const el=e.target,k=el.dataset?.le;if(!k||!model)return;
 const d=axleSettings();d.le_override={...(d.le_override||{})};
 // Free text like the other fields (comma in French, simple expressions).
 const v=qbParse(el.value),bad=v!==null&&!(v>0&&v<=200);el.classList.toggle('num-err',bad);
 if(bad)return;
 if(v===null)delete d.le_override[k];else d.le_override[k]=+v.toPrecision(12);
 axleLeCommit();
});
document.addEventListener('click',e=>{
 if(e.target.id!=='axle-le-reset'||!model)return;
 axleSettings().le_override={};$$('#axle-le-grid [data-le]').forEach(el=>el.value='');axleLeCommit();
});
Object.assign(words.fr,{leMethod:'Extrémités encastrées (Le)',leIntegral:'Culée intégrale (5.1 d)',leFrame:'Portique (C5.7)',hLeftFrame:'Hauteur du portique h₁ (m)',hRightFrame:'Hauteur du portique h₂ (m)',
 leFrameHint:'Portique ou pont intégral : encastrez les culées ou donnez-leur un ressort (onglet Structure) pour obtenir les Le de la figure C5.7.',
 leManualTitle:'Ajuster Le à la main',leManual:'manuel',leFigure:'Figure',leManualReset:'Revenir aux Le des figures',
 leManualHelp:'Une case vide prend le Le de la figure. Une valeur saisie remplace Le pour cette travée (M+) ou cet appui (M−); les limites de 3 et 60 m (art. 5.6.4.6) s’appliquent toujours et l’étendue des zones ne change pas.'});
Object.assign(words.en,{leMethod:'Fixed ends (Le)',leIntegral:'Integral (5.1 d)',leFrame:'Rigid frame (C5.7)',hLeftFrame:'Frame height h₁ (m)',hRightFrame:'Frame height h₂ (m)',
 leFrameHint:'Rigid frame or integral bridge: fix the abutments or give them a spring (Structure tab) to get the Le of Figure C5.7.',
 leManualTitle:'Adjust Le by hand',leManual:'manual',leFigure:'Figure',leManualReset:'Back to the Le of the figures',
 leManualHelp:'An empty cell takes the Le of the figure. A value replaces Le for that span (M+) or support (M−); the 3 m and 60 m limits (cl. 5.6.4.6) still apply and the zone extents do not change.'});
// v1.04: a project opened while the FT window is open redraws its inputs.
{const ap=applyProject;applyProject=function(){const r=ap.apply(this,arguments);axleLeKeys='';if(axleDialogOpen())renderAxleView();return r;};}
// v1.05: the group also holds the manual axle factor (single or per span).
{const gm=axleGroupMeta;axleGroupMeta=function(){if(axleApplied()||model?.live?.source==='pedestrian')return gm.apply(this,arguments);const l=model.live;if(l.axle_per_span)return `${t('axlePerSpan')} ×${qbAxleFactors().map(f=>fmt(f,2)).join(' / ')}`;return (l.axle_factor??1)!==1?`×${fmt(l.axle_factor,2)}`:gm.apply(this,arguments);};}
document.addEventListener('input',e=>{const path=e.target.dataset?.path;if(!model||!path||!path.startsWith('live.axle_factor'))return;setTimeout(()=>{const m=document.querySelector('details[data-group="loads-ft"] .group-meta');if(m)m.innerHTML=axleGroupMeta();});});
Object.assign(words.fr,{axleGroup:'Facteur d’essieu'});
Object.assign(words.en,{axleGroup:'Axle factor'});
