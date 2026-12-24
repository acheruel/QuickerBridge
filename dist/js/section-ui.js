"use strict";
// Section cards: properties, drawings, stiffness, inertia, self-weight, haunches.

Object.assign(words.fr,{girder:'Poutre en I (3 plaques)',riveted:'Âme + 4 cornières (rivetée)',buPlate:'Hauteur de la plaque d’âme (mm)',buLegOut:'Aile horizontale a (mm)',buLegWeb:'Aile rivetée à l’âme b (mm)',buThickness:'Épaisseur t des cornières (mm)',buGapTop:'Dépassement en haut (mm)',buGapBottom:'Dépassement en bas (mm)',buDepth:'Hauteur totale, dos à dos (mm)',buGaugeMode:'Ligne de rivets (gauge)',buGaugeAuto:'Auto : {g} mm du talon',buGaugeManual:'Entrée à la main',buGauge:'Talon à la ligne de rivets (mm)',buHelp:'Quatre cornières identiques, dos à dos de chaque côté de l’âme. Le dépassement est la distance entre le dos des cornières et le bord de la plaque. La ligne de rivets fixe la hauteur d’âme h de la classe, de Frd et du cisaillement (S6-25 10.9.2.3).',buTopLeg:'Aile horizontale sup. a/t',buBottomLeg:'Aile horizontale inf. a/t',buWeb:'Âme entre rivets h/w',usedOn:'Utilisée par',usedOnHelp:'Cliquez une travée pour lui donner cette section.',chipAll:'Toutes',chipKeep:'Une travée a toujours une section : cliquez-la sur la carte d’une autre section pour la changer.',chipZones:'Cette travée a des sections variables : changez ses zones dans « Section par travée ».',chipZonesShort:'zones',chipOne:'Une charge s’applique à au moins une travée. Pour l’enlever, utilisez ×.',chipDeadHelp:'Cliquez une ou plusieurs travées.','geometry.angles':'Cornières impossibles : l’épaisseur doit être plus petite que les ailes, le dépassement et la ligne de rivets doivent rester dans l’aile rivetée.',pickOn:'Choisir sur le croquis',pickOff:'Terminer le choix sur le croquis',pickLoad:'Cliquez les travées qui portent « {n} »',pickSection:'Cliquez les travées qui prennent « {n} »'});
Object.assign(words.en,{girder:'I-girder (3 plates)',riveted:'Web + 4 angles (riveted)',buPlate:'Web plate height (mm)',buLegOut:'Horizontal leg a (mm)',buLegWeb:'Leg riveted to the web b (mm)',buThickness:'Angle thickness t (mm)',buGapTop:'Projection at the top (mm)',buGapBottom:'Projection at the bottom (mm)',buDepth:'Overall depth, back to back (mm)',buGaugeMode:'Rivet line (gauge)',buGaugeAuto:'Auto: {g} mm from the heel',buGaugeManual:'Entered by hand',buGauge:'Heel to rivet line (mm)',buHelp:'Four identical angles, back to back on both sides of the web. The projection is the distance from the backs of the angles to the edge of the plate. The rivet line sets the web depth h of the class, Frd and shear (S6-25 10.9.2.3).',buTopLeg:'Top horizontal leg a/t',buBottomLeg:'Bottom horizontal leg a/t',buWeb:'Web between rivets h/w',usedOn:'Used by',usedOnHelp:'Click a span to give it this section.',chipAll:'All',chipKeep:'A span always has a section: click it on the card of another section to change it.',chipZones:'This span has variable sections: change its zones in “Section per span”.',chipZonesShort:'zones',chipOne:'A load is applied to at least one span. To remove it, use ×.',chipDeadHelp:'Click one or several spans.','geometry.angles':'Impossible angles: the thickness must be smaller than the legs, and the projection and the rivet line must stay within the riveted leg.',pickOn:'Choose on the sketch',pickOff:'Finish choosing on the sketch',pickLoad:'Click the spans that carry “{n}”',pickSection:'Click the spans that take “{n}”'});
// --- web plate + 4 angles (v1.07) ---------------------------------------------
// ``built_up`` of a steel girder: outstanding leg, leg on the web, thickness,
// backs of the angles beyond the plate edges, rivet line. ``depth`` is back to
// back; the flange fields of the section follow (2 legs + web, thickness).
const USUAL_GAUGES=[[203,114.3],[178,101.6],[152,88.9],[127,76.2],[102,63.5],[89,50.8],[76,44.45],[64,34.9],[51,28.6]];
function usualGauge(leg){return USUAL_GAUGES.find(([size])=>leg>=size-1)?.[1]??.55*leg;}
const mm6=v=>Math.round(v*1e6)/1e6;
function builtUp(s){return s&&(s.kind||'girder')==='girder'&&s.built_up?s.built_up:null;}
function defaultBuiltUp(s){const b={leg_out:127,leg_web:76.2,thickness:9.525,gap_top:6.35,gap_bottom:6.35,gauge:null};if(s.kind!=='girder')s.depth=1200;return b;}
function builtUpPlate(s){const b=builtUp(s);return mm6(s.depth-b.gap_top-b.gap_bottom);}
function syncBuiltUp(s){const b=builtUp(s);if(!b)return;s.top_width=s.bottom_width=mm6(2*b.leg_out+s.web_thickness);s.top_thickness=s.bottom_thickness=b.thickness;}
// The plate height is entered; a new projection keeps it and moves the depth.
function setBuiltUp(s,key,value){
 const b=builtUp(s);if(!b)return;
 if(key==='plate'){s.depth=mm6(value+b.gap_top+b.gap_bottom);return;}
 if(key==='gauge_mode'){b.gauge=value==='manual'?mm6(usualGauge(b.leg_web)):null;return;}
 const plate=builtUpPlate(s);b[key]=value;s.depth=mm6(plate+b.gap_top+b.gap_bottom);
}
// Rectangles of the true section, mm: [x0, x1, y0, y1], y up from the bottom.
function builtUpRects(s){
 const b=builtUp(s),w=s.web_thickness/2,d=s.depth,t=b.thickness,out=[[-w,w,b.gap_bottom,d-b.gap_top]];
 [-1,1].forEach(side=>[y=>y,y=>d-y].forEach(Y=>[[w,w+b.leg_out,0,t],[w,w+t,t,b.leg_web]].forEach(([x0,x1,y0,y1])=>{const x=[side*x0,side*x1].sort((p,q)=>p-q),y=[Y(y0),Y(y1)].sort((p,q)=>p-q);out.push([...x,...y]);})));
 return out;
}
// The same section as outlines for the drawings: X, Y map mm to the drawing;
// thin parts keep at least ``min`` units so that the angles stay visible.
function builtUpShapes(s,X,Y,min=0,minWeb=min){
 const b=builtUp(s),cx=X(0),sx=X(1)-cx,sy=Y(0)-Y(1),w=Math.max(s.web_thickness*sx,minWeb)/2,tx=Math.max(b.thickness*sx,min),ty=Math.max(b.thickness*sy,min),a=Math.max(b.leg_out*sx,2*tx),h=Math.max(b.leg_web*sy,2*ty),top=Y(s.depth),bottom=Y(0),f=v=>v.toFixed(2),pts=list=>list.map(([x,y])=>`${f(x)},${f(y)}`).join(' ');
 const web=pts([[cx-w,Y(s.depth-b.gap_top)],[cx+w,Y(s.depth-b.gap_top)],[cx+w,Y(b.gap_bottom)],[cx-w,Y(b.gap_bottom)]]);
 const angles=[-1,1].flatMap(m=>[[top,1],[bottom,-1]].map(([y,v])=>pts([[cx+m*w,y],[cx+m*(w+a),y],[cx+m*(w+a),y+v*ty],[cx+m*(w+tx),y+v*ty],[cx+m*(w+tx),y+v*h],[cx+m*w,y+v*h]])));
 const g=b.gauge??usualGauge(b.leg_web),rivets=[Y(s.depth-g),Y(g)].map(y=>({y,x0:cx-w-tx,x1:cx+w+tx}));
 return {web,angles,rivets};
}
function builtUpFields(s,i){
 const b=builtUp(s),f=(key,sub,value,opts)=>field(key,`sections.${i}.${sub}`,value,'',opts),leg={min:1,max:2000};
 return `<div class="field-row dimensions built-up">${f('buPlate','built_up.plate',builtUpPlate(s),{min:1,max:15000})}${f('web_thickness','web_thickness',s.web_thickness,{min:.1,max:2000})}${f('buLegOut','built_up.leg_out',b.leg_out,leg)}${f('buLegWeb','built_up.leg_web',b.leg_web,leg)}${f('buThickness','built_up.thickness',b.thickness,{min:.1,max:200})}<div class="field computed-field"><span>${t('buDepth')}</span><output data-bu="${i}">${fmt(s.depth,1)}</output></div>${f('buGapTop','built_up.gap_top',b.gap_top,{min:0,max:500})}${f('buGapBottom','built_up.gap_bottom',b.gap_bottom,{min:0,max:500})}</div>${select('buGaugeMode',`sections.${i}.built_up.gauge_mode`,b.gauge==null?'auto':'manual',[['auto',t('buGaugeAuto').replace('{g}',fmt(usualGauge(b.leg_web),1))],['manual',t('buGaugeManual')]])}${b.gauge==null?'':f('buGauge','built_up.gauge',b.gauge,leg)}<p class="help">${t('buHelp')}</p>`;
}
// Read-outs that follow the numbers as they are typed.
function refreshBuiltUp(i){const s=model.sections[i],b=builtUp(s);if(!b)return;$$(`[data-bu="${i}"]`).forEach(el=>el.textContent=fmt(s.depth,1));$$(`[data-path="sections.${i}.built_up.gauge_mode"] option[value="auto"]`).forEach(el=>el.textContent=t('buGaugeAuto').replace('{g}',fmt(usualGauge(b.leg_web),1)));}

// --- spans as clickable chips: permanent loads and sections (v1.07) ------------
function spanChip(attr,j,on,title,cls=''){return `<button type="button" class="span-chip${on?' on':''}${cls}" ${attr} aria-pressed="${on}" title="${esc(title)}">${j==='all'?t('chipAll'):`T${j+1}`}${cls.includes('zones')?`<small>${t('chipZonesShort')}</small>`:''}</button>`;}
function chipRow(label,chips,kind,i){const on=spanPick&&spanPick.kind===kind&&spanPick.i===i;return `<div class="field chip-field"><span>${t(label)}</span><div class="span-chips" role="group" aria-label="${esc(t(label))}">${chips}<button type="button" class="span-pick-button${on?' on':''}" data-span-pick="${kind},${i}" aria-pressed="${!!on}" title="${esc(t(on?'pickOff':'pickOn'))}" aria-label="${esc(t(on?'pickOff':'pickOn'))}">⌖</button></div></div>`;}
function deadSpans(load){return Array.isArray(load.spans)?load.spans:load.span===-1||load.span===undefined?null:[load.span];}
function deadOnSpan(load,i){const list=deadSpans(load);return !list||list.includes(i);}
function setDeadSpans(load,list){load.span=list?list[0]:-1;load.spans=list&&list.length>1?list:null;}
function deadSpanChips(load,i){
 const list=deadSpans(load),every=model.spans.every((_,j)=>deadOnSpan(load,j));
 return chipRow('applyTo',spanChip(`data-dead-span="${i},all"`,'all',every,t('allSpans'))+model.spans.map((s,j)=>spanChip(`data-dead-span="${i},${j}"`,j,!!list&&list.includes(j),`${t('span')} ${j+1} · ${fmt(s.length)} m`,list?'':' implied')).join(''),'dead',i);
}
// From « all spans », a click starts a new choice with that span only.
function toggleDeadSpan(i,j){
 const load=model.dead[i];if(!load)return;const list=deadSpans(load);
 if(j==='all')setDeadSpans(load,null);
 else{const n=Number(j);if(!list)setDeadSpans(load,[n]);else if(!list.includes(n))setDeadSpans(load,[...list,n].sort((a,b)=>a-b));else if(list.length>1)setDeadSpans(load,list.filter(k=>k!==n));else{showError(t('chipOne'),true);return;}}
 chipsChanged(`[data-dead-span="${i},${j}"]`);
}
// Fewer spans: the loads leave the removed spans (a load without span is removed).
function trimDeadSpans(n){model.dead=model.dead.filter(load=>{const list=deadSpans(load);if(!list)return true;const kept=list.filter(k=>k<n);if(!kept.length)return false;setDeadSpans(load,kept);return true;});spanPick=null;}
function spanVariable(s){return model.nonprismatic&&s.zones.length>0&&s.zones.some(z=>z.section!==s.zones[0].section||(z.profile!=='constant'&&(z.end_section??z.section)!==z.section));}
function spanUses(s,i){return model.nonprismatic&&s.zones.length?s.zones.some(z=>z.section===i||(z.profile!=='constant'&&(z.end_section??z.section)===i)):s.section===i;}
function sectionSpanChips(i){
 const every=model.spans.every(s=>spanUses(s,i)&&!spanVariable(s));
 return chipRow('usedOn',spanChip(`data-section-span="${i},all"`,'all',every,t('usedOnHelp'))+model.spans.map((s,j)=>{const zones=spanVariable(s);return spanChip(`data-section-span="${i},${j}"`,j,spanUses(s,i),zones?t('chipZones'):`${t('span')} ${j+1} · ${fmt(s.length)} m · ${model.sections[s.section]?.name??''}`,zones?' zones':'');}).join(''),'section',i);
}
// A span with variable sections keeps its zones: they are never replaced here.
function assignSectionSpan(i,j){
 const list=(j==='all'?model.spans:[model.spans[Number(j)]]).filter(Boolean),free=list.filter(s=>!spanVariable(s)),todo=free.filter(s=>!spanUses(s,i));
 if(!todo.length){showError(t(free.length?'chipKeep':'chipZones'),true);return;}
 todo.forEach(s=>{s.section=i;if(model.nonprismatic)s.zones.forEach(z=>{z.section=i;if(z.end_section!=null)z.end_section=i;z.profile='constant';});});
 chipsChanged(`[data-section-span="${i},${j}"]`);
 if(free.length<list.length)showError(t('chipZones'),true);
}
function chipsChanged(focus){renderInputs();changed();document.querySelector(`#input-content ${focus}`)?.focus({preventScroll:true});}
// Choice on the sketch: the spans of the beam become clickable.
let spanPick=null;
function spanPickTarget(){return !spanPick||!model?null:spanPick.kind==='dead'?(inputPanel==='loads'&&model.load_mode!=='thermal'?model.dead[spanPick.i]:null):inputPanel==='sections'?model.sections[spanPick.i]:null;}
function toggleSpanPick(kind,i){spanPick=spanPick&&spanPick.kind===kind&&spanPick.i===i?null:{kind,i};renderInputs();renderBeam();}
function spanPickOverlay(starts,xp){
 const target=spanPickTarget();if(!target){spanPick=null;return '';}
 const {kind,i}=spanPick;
 return `<g class="span-picks">${model.spans.map((s,j)=>{const on=kind==='dead'?deadOnSpan(target,j):spanUses(s,i);return `<rect class="span-pick${on?' on':''}" data-pick-span="${j}" x="${xp(starts[j])+2}" y="24" width="${Math.max(4,xp(starts[j+1])-xp(starts[j])-4)}" height="116" rx="5"><title>${t('span')} ${j+1}</title></rect>`;}).join('')}</g>`;
}
document.addEventListener('click',e=>{const r=e.target.closest?.('[data-pick-span]');if(!r||!spanPickTarget())return;if(spanPick.kind==='dead')toggleDeadSpan(spanPick.i,r.dataset.pickSpan);else assignSectionSpan(spanPick.i,r.dataset.pickSpan);});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&spanPick){spanPick=null;renderInputs();renderBeam();}});

function sectionProps(s) {
 if(s.kind==='ei')return {A:null,I:(s.stiffness_input||'EI')==='EI'?null:s.I_direct,EI:sectionEI(s),w:null};
 if(s.kind==='nebt'){const d=NEBT_DATA[s.nebt]||NEBT_DATA.NEBT1400,I=d.I/1e6;return {A:d.A/1e6,I,EI:I*sectionE(s)*1e6*sectionM(s),w:d.w*(s.unit_weight??24.5)/24.5};}
 if(builtUp(s)){const r=builtUpRects(s).map(([x0,x1,y0,y1])=>[(x1-x0)*(y1-y0),(y0+y1)/2,y1-y0]),A=r.reduce((v,q)=>v+q[0],0),c=r.reduce((v,q)=>v+q[0]*q[1],0)/A,I=r.reduce((v,q)=>v+q[0]*(q[2]**2/12+(q[1]-c)**2),0);return {A:A/1e6,I:I/1e12,EI:I*s.E/1e6*sectionM(s),w:A/1e6*STEEL_UNIT_WEIGHT};}
 const hw=s.depth-s.top_thickness-s.bottom_thickness;
 const a=[s.bottom_width*s.bottom_thickness,s.web_thickness*hw,s.top_width*s.top_thickness];
 const y=[s.bottom_thickness/2,s.bottom_thickness+hw/2,s.depth-s.top_thickness/2];
 const A=a.reduce((v,w)=>v+w,0), c=a.reduce((v,w,i)=>v+w*y[i],0)/A;
 const I=(s.bottom_width*s.bottom_thickness**3+s.web_thickness*hw**3+s.top_width*s.top_thickness**3)/12+a.reduce((v,w,i)=>v+w*(y[i]-c)**2,0);
 return {A:A/1e6,I:I/1e12,EI:I*s.E/1e6*sectionM(s),w:A/1e6*STEEL_UNIT_WEIGHT};
}
function sectionPropsHtml(s){
 const p=sectionProps(s);
 return s.kind==='ei'?`${p.I?`<span>E ${fmt(sectionE(s)*1000,0)} MPa</span><span>I ${fmt(p.I,5)} m⁴</span>`:''}<span>EI ${fmt(p.EI,0)} kN·m²</span>`:s.kind==='nebt'?`<span>E ${fmt(sectionE(s)*1000,0)} MPa</span><span>A ${fmt(p.A,4)} m²</span><span>I ${fmt(p.I,5)} m⁴</span><span>EI ${fmt(p.EI,0)} kN·m²</span><span>${t('selfWeightShort')} ${fmt(p.w,2)} kN/m</span>`:`<span>A ${fmt(p.A,4)} m²</span><span>I ${fmt(p.I,5)} m⁴</span><span>EI ${fmt(p.EI,0)} kN·m²</span><span>${t('selfWeightShort')} ${fmt(p.w,2)} kN/m</span>`;
}
function sectionDepth(s){return s.kind==='ei'?1800:s.kind==='nebt'?(NEBT_DATA[s.nebt]||NEBT_DATA.NEBT1400).h:s.depth;}
// Self-weight intervals per span, mirroring quickerbridge.sections/loads (for display).
function selfWeightIntervals(){
 const sw=model.self_weight;if(!sw||!sw.apply)return [];
 const out=[];let start=0;
 const weight=s=>{const w=sectionProps(s).w;return w?w*(1+(s.kind==='nebt'?sw.nebt_increase:sw.steel_increase)/100):0;};
 model.spans.forEach((span,i)=>{
  const L=span.length;
  if(!model.nonprismatic||!span.zones.length)out.push({span:i,start,end:start+L,w:weight(model.sections[span.section]||model.sections[0])});
  else{let previous=0;span.zones.forEach(z=>{const a=model.sections[z.section]||model.sections[0],b=model.sections[z.end_section??z.section]||a,src=z.plates==='end'?b:z.plates==='deep'&&b.depth>a.depth?b:a;
   if(z.profile==='constant'||a===b)out.push({span:i,start:start+previous*L,end:start+z.end*L,w:weight(a)});
   else for(let k=0;k<6;k++){const u=(k+.5)/6,f=z.profile==='parabolic'?(a.depth>b.depth?1-(1-u)**2:u*u):u;out.push({span:i,start:start+L*(previous+(z.end-previous)*k/6),end:start+L*(previous+(z.end-previous)*(k+1)/6),w:weight({...src,depth:a.depth*(1-f)+b.depth*f})});}
   previous=z.end;});}
  start+=L;
 });
 return out.filter(v=>v.w>0);
}
function nebtSvg(s){
 const d=NEBT_DATA[s.nebt]||NEBT_DATA.NEBT1400,h=d.h,scale=Math.min(100/1800,190/1200),top=12,x=v=>125+v*scale,y=v=>top+v*scale;
 // Right half (mm): top flange 1200 × 85, 50 mm taper to the 180 web, 220 mm bulb taper, 810 × 100 bottom flange.
 const right=[[600,0],[600,85],[90,135],[90,h-320],[405,h-100],[405,h]];
 const pts=[...right,...right.slice().reverse().map(([u,v])=>[-u,v])].map(([u,v])=>`${x(u).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
 return `<svg class="section-svg" viewBox="0 0 250 125" role="img" aria-label="${esc(s.name)} · ${s.nebt}"><line x1="125" y1="3" x2="125" y2="120" stroke="#a4c5c9" stroke-dasharray="3 3"/><polygon points="${pts}" fill="#e6e1d6" stroke="#8a7a5c" stroke-width="1.5"/><text x="${x(620)}" y="${y(h/2)}" font-size="12" fill="#56798b">${s.nebt.replace('NEBT','NEBT ')}</text></svg>`;
}
function sectionSvg(s) {
 if(s.kind==='ei')return `<div class="section-svg ei-symbol">EI <small>kN·m²</small></div>`;
 if(s.kind==='nebt')return nebtSvg(s);
 const scale=Math.min(95/s.depth,190/Math.max(s.top_width,s.bottom_width));
 const h=s.depth*scale,bt=s.top_width*scale,bb=s.bottom_width*scale,tt=Math.max(3,s.top_thickness*scale),tb=Math.max(3,s.bottom_thickness*scale),tw=Math.max(2,s.web_thickness*scale),top=12;
 if(builtUp(s)){
  // Widths drawn 2.2 times wider than the depth: the angles stay readable.
  const kx=Math.min(scale*2.2,150/s.top_width),half=s.top_width*kx/2,q=builtUpShapes(s,v=>125+v*kx,v=>top+(s.depth-v)*scale,3,2.6);
  return `<svg class="section-svg" viewBox="0 0 250 125" role="img" aria-label="${esc(s.name)} · ${esc(t('riveted'))}"><line x1="125" y1="3" x2="125" y2="120" stroke="#a4c5c9" stroke-dasharray="3 3"/><polygon points="${q.web}" fill="#ceeae2" stroke="#007f78" stroke-width="1"/>${q.angles.map(p=>`<polygon points="${p}" fill="#8fcabb" stroke="#007f78" stroke-width="1"/>`).join('')}<path d="M${130+half} ${top}h9m-4 0v${h}m-5 0h9" fill="none" stroke="#748f9e"/><text x="${145+half}" y="${top+h/2}" font-size="12" fill="#56798b">h</text></svg>`;
 }
 return `<svg class="section-svg" viewBox="0 0 250 125" role="img" aria-label="${esc(s.name)}"><line x1="125" y1="3" x2="125" y2="120" stroke="#a4c5c9" stroke-dasharray="3 3"/><path d="M${125-bt/2} ${top}h${bt}v${tt}H${125+tw/2}v${h-tt-tb}H${125+bb/2}v${tb}H${125-bb/2}v-${tb}H${125-tw/2}V${top+tt}H${125-bt/2}Z" fill="#ceeae2" stroke="#007f78" stroke-width="1.5"/><path d="M${130+Math.max(bt,bb)/2} ${top}h9m-4 0v${h}m-5 0h9" fill="none" stroke="#748f9e"/><text x="${145+Math.max(bt,bb)/2}" y="${top+h/2}" font-size="12" fill="#56798b">h</text></svg>`;
}
// Default non-prismatic layout: parabolic haunches to the deeper section over
// 20 % of each span next to an interior support only (mirrors models.apply_default_haunches).
function defaultHaunches(n,deep=1,len=.2){return Array.from({length:n},(_,i)=>{const z=[];if(i>0)z.push({end:len,section:deep,end_section:0,profile:'parabolic',plates:'deep'});if(i<n-1){z.push({end:1-len,section:0,end_section:null,profile:'constant',plates:'start'});z.push({end:1,section:0,end_section:deep,profile:'parabolic',plates:'deep'});}else z.push({end:1,section:0,end_section:null,profile:'constant',plates:'start'});return z;});}
function zoneSignature(spans){return JSON.stringify(spans.map(s=>s.zones.map(z=>[z.end,z.section,z.end_section??z.section,z.profile,z.plates||'start'])));}
function isDefaultHaunches(n){return zoneSignature(model.spans)===zoneSignature(defaultHaunches(n).map(zones=>({zones})));}
function weightedSections(){
 const used=[...new Set(model.spans.flatMap(s=>model.nonprismatic&&s.zones.length?s.zones.flatMap(z=>[z.section,z.end_section??z.section]):[s.section]))].map(i=>model.sections[i]).filter(Boolean);
 return used.filter(s=>s.kind!=='ei');
}
function selfWeightBreakdown(){
 const sw=model.self_weight;
 return weightedSections().map(s=>{const w=sectionProps(s).w,inc=s.kind==='nebt'?sw.nebt_increase:sw.steel_increase;return `${esc(s.name)} · ${s.kind==='nebt'?s.nebt.replace('NEBT','NEBT '):t('steelShort')} · ${fmt(w,2)} × ${fmt(1+inc/100,2)} = <b>${fmt(w*(1+inc/100),2)} kN/m</b>`;}).join('<br>');
}
function selfWeightCard(){
 const sw=model.self_weight,weighted=weightedSections(),steel=weighted.some(s=>s.kind==='girder'),nebt=weighted.some(s=>s.kind==='nebt');
 let html=`<div class="load-card self-weight-card"><label class="toggle-row"><input type="checkbox" data-path="self_weight.apply" ${sw.apply?'checked':''}>${t('selfWeightApply')}</label>`;
 if(!weighted.length)return html+`<p class="help">${t('selfWeightNone')}</p></div>`;
 if(sw.apply)html+=`<div class="field-row">${steel?field('steelIncrease','self_weight.steel_increase',sw.steel_increase,'',{min:0,max:200}):''}${nebt?field('nebtIncrease','self_weight.nebt_increase',sw.nebt_increase,'',{min:0,max:200}):''}${field('loadFactor','self_weight.factor',sw.factor??1)}</div><div class="case-breakdown">${selfWeightBreakdown()}</div>`;
 return html+`<p class="help">${t('selfWeightHelp')}</p></div>`;
}
function sectionE(s){return (s.kind==='ei'||s.kind==='nebt')&&s.stiffness_input==='concrete'?concreteModulus({fc:s.fc??(s.kind==='nebt'?50:35),unit_weight:s.unit_weight??(s.kind==='nebt'?24.5:24)})/1000:s.E;}
function autoM(i){const s=model.sections[i],r=result?.model?.sections?.[i];return s&&r&&r.inertia_source===s.inertia_source&&JSON.stringify(r.composite)===JSON.stringify(s.composite)?r.inertia_modifier:null;}
function inertiaAuto(s){return ['girder','nebt'].includes(s.kind)&&!!s.composite?.enabled&&!['manual','steel'].includes(s.inertia_source||'steel');}
// v0.9.99: M is never entered; girder alone = 1, composite = I config / I girder.
function sectionM(s){if(['girder','nebt'].includes(s.kind)){const src=s.inertia_source||'steel';if(src==='steel'||(src!=='manual'&&!s.composite?.enabled))return 1;if(inertiaAuto(s)){const m=autoM(model.sections.indexOf(s));if(m!==null)return m;}}return s.inertia_modifier??1;}
function sectionEI(s){const mode=s.stiffness_input||'EI';return mode==='EI'?s.EI:sectionE(s)*1e6*(s.I_direct??.25);}
function syncSectionDerived(s){
 if(!s)return;if(s.kind==='nebt'&&(s.stiffness_input||'EI')==='EI')s.stiffness_input='concrete';
 if((s.kind==='ei'||s.kind==='nebt')&&s.stiffness_input==='concrete')s.E=Math.round(sectionE(s)*1e6)/1e6;
 if(s.kind==='ei'&&s.stiffness_input!=='EI')s.EI=s.E*1e6*(s.I_direct??.25);
}
function sectionInUse(i){return model.spans.some(s=>s.section===i||(model.nonprismatic&&s.zones.some(z=>z.section===i||(z.end_section??z.section)===i)));}
function computedE(s){return `<div class="field computed-field"><span>${t('modulusComputed')}</span><output>${fmt(sectionE(s)*1000,0)}</output></div>`;}
function sectionCard(s,i){
 const used=sectionInUse(i),props=['girder','nebt'].includes(s.kind),comp=props&&!!s.composite?.enabled;
 const inertiaSel=props?inertiaChoice(s,i):'';
 const fc=k=>field('fcConcrete',`sections.${i}.fc`,s.fc??(k==='nebt'?50:35),'',{min:1,max:150}),gamma=k=>field('gammaConcrete',`sections.${i}.unit_weight`,s.unit_weight??(k==='nebt'?24.5:24),'',{min:10.01,max:40}),inertia=field('inertiaM4',`sections.${i}.I_direct`,s.I_direct??.25,'',{min:1e-9,max:1e6});
 let body='';
 if(s.kind==='ei'){
  const mode=s.stiffness_input||'EI';
  body+=select('eiInput',`sections.${i}.stiffness_input`,mode,[['EI',t('eiModeEI')],['concrete',t('eiModeConcrete')],['modulus',t('eiModeModulus')]]);
  if(mode==='EI')body+=field('directEI',`sections.${i}.EI`,s.EI,'',{min:0.000001,max:1e15});
  else if(mode==='concrete')body+=`<div class="field-row">${fc('ei')}${gamma('ei')}</div><div class="field-row">${inertia}${computedE(s)}</div><p class="help">${t('eiConcreteHelp')}</p>`;
  else body+=`<div class="field-row">${field('modulusMPa',`sections.${i}.E`,s.E,'',{min:100,max:1e6,scale:.001})}${inertia}</div>`;
 }else if(s.kind==='nebt'){
  const mode=s.stiffness_input==='modulus'?'modulus':'concrete';
  body+=select('nebtEInput',`sections.${i}.stiffness_input`,mode,[['concrete',t('nebtEConcrete')],['modulus',t('nebtEModulus')]]);
  body+=mode==='concrete'?`<div class="field-row">${fc('nebt')}${gamma('nebt')}</div><div class="field-row">${computedE(s)}</div>`:`<div class="field-row">${field('E',`sections.${i}.E`,s.E,'',{min:.1,max:1000})}${gamma('nebt')}</div>`;
  body+=inertiaSel+`<p class="help">${t('nebtHelp')}</p>`;
 }else body+=`<div class="field-row">${field('E',`sections.${i}.E`,s.E,'',{min:.1,max:1000})}</div>${inertiaSel}${builtUp(s)?builtUpFields(s,i):`<div class="field-row dimensions">${['depth','web_thickness','top_width','top_thickness','bottom_width','bottom_thickness'].map(key=>field(key,`sections.${i}.${key}`,s[key],'',{min:.1,max:20000})).join('')}</div>`}`;
 const spBtn=props?`<button type="button" class="sp-open-main" data-section-props="${i}"><span class="sp-ico" aria-hidden="true">⌶</span><span class="sp-txt"><b>${t('spOpenMain')}</b><small>${t(comp?'spOpenSubSlab':'spOpenSub')}</small></span><span class="sp-go" aria-hidden="true">↗</span></button>`:'';
 return `<section class="section-card" data-sec="${i}"><div class="card-head"><input aria-label="${t('name')}" data-path="sections.${i}.name" value="${esc(s.name)}" maxlength="60"><button data-remove-section="${i}" class="icon-button" title="${esc(t(used?'sectionUsedBy':'remove'))}" aria-label="${esc(t('remove'))} ${esc(s.name)}" ${model.sections.length===1||used?'disabled':''}>×</button></div>${select('sectionType',`sections.${i}.kind`,builtUp(s)?'riveted':s.kind||'girder',[['girder',t('girder')],['riveted',t('riveted')],['nebt',t('nebt')],['ei',t('directEI')]])}${s.kind==='nebt'?select('nebtType',`sections.${i}.nebt`,s.nebt||'NEBT1400',Object.keys(NEBT_DATA).map(k=>[k,`${k.replace('NEBT','NEBT ')} · h ${NEBT_DATA[k].h} mm`])):''}${sectionSvg(s)}<div class="section-props">${sectionPropsHtml(s)}</div>${sectionSpanChips(i)}${spBtn}${body}</section>`;
}
function refreshAutoM(){
 $$('[data-auto-m]').forEach(el=>{const s=model.sections[Number(el.dataset.autoM)];if(s)el.innerHTML=inertiaReadout(s);});
 if(inputPanel==='sections')$$("#input-content [data-sec]").forEach(card=>{const s=model.sections[Number(card.dataset.sec)],box=card.querySelector(".section-props");if(s&&box)box.innerHTML=sectionPropsHtml(s);});
}
// --- section inertia ---------------------------------------------------------
function inertiaReadout(s){
 const src=s.inertia_source||'steel',slab=!!s.composite?.enabled,eff=src==='manual'?'manual':slab?src:'steel';
 const m=eff==='steel'?1:eff==='manual'?(s.inertia_modifier??1):autoM(model.sections.indexOf(s));
 return `${t('inertiaRatio')} <b>${m==null?t('inertiaPending'):fmt(m,3)}</b>`;
}
function inertiaChoice(s,i){
 const slab=!!s.composite?.enabled,src=s.inertia_source||'steel',eff=src==='manual'?'manual':slab?src:'steel';
 const opts=[['steel','inertiaSteel','inertiaSteelSub',true],['3n','inertia3n','inertia3nSub',slab],['1n','inertia1n','inertia1nSub',slab],['negative','inertiaNeg','inertiaNegSub',slab]];
 let h=`<fieldset class="inertia-choice"><legend>${t('inertiaSource')}</legend><div class="ic-grid" role="radiogroup">`;
 h+=opts.map(([v,label,sub,ok])=>`<label class="ic-opt${eff===v?' on':''}${ok?'':' off'}"><input type="radio" name="inertia-${i}" data-path="sections.${i}.inertia_source" value="${v}" ${eff===v?'checked':''} ${ok?'':'disabled'}><span><b>${t(label)}</b><small>${t(sub)}</small></span></label>`).join('');
 h+=`</div><p class="ic-read" data-auto-m="${i}">${inertiaReadout(s)}</p>`;
 if(src==='manual')h+=`<p class="note ic-legacy">${t('inertiaLegacy').replace('{m}',fmt(s.inertia_modifier??1,3))}</p>`;
 else if(!slab)h+=`<p class="help ic-noslab">${t('inertiaNoSlab')} <button type="button" class="text-button" data-section-props="${i}">${t('inertiaDefineSlab')}</button></p>`;
 return h+`</fieldset>`;
}
// v1.01: zones of one span as a compact table under a bar drawn to scale
// (one row per zone: end, variation, start and target sections, plates from).
function spanZonesCard(s,i){
 const opts=sectionOptions(),name=k=>esc(model.sections[k]?.name??'');
 const sel=(path,value,options,label)=>`<select data-path="${path}" aria-label="${esc(label)}">${options.map(([v,l])=>`<option value="${v}" ${String(v)===String(value)?'selected':''}>${esc(l)}</option>`).join('')}</select>`;
 let start=0;
 const bar=s.zones.map((z,j)=>{const w=Math.max(z.end-start,0);start=z.end;const variable=z.profile!=='constant';
  return `<span class="zb-seg${variable?' variable':''}" style="flex-basis:${(100*w).toFixed(3)}%" title="${t('zone')} ${j+1}">${name(z.section)}${variable?`→${name(z.end_section??z.section)}`:''}</span>`;}).join('');
 const rows=s.zones.map((z,j)=>{
  const where=`${t('span')} ${i+1} · ${t('zone')} ${j+1}`,base=`spans.${i}.zones.${j}`,variable=z.profile!=='constant';
  const profiles=['ei','nebt'].includes(model.sections[z.section].kind)?[['constant',t('zbConstant')]]:[['constant',t('zbConstant')],['linear',t('zbLinear')],['parabolic',t('zbParabolic')]];
  return `<tr><td><input data-path="${base}.end" data-scale=".01" type="number" step="any" min="0.1" max="100" value="${+(z.end/.01).toPrecision(12)}" aria-label="${esc(t('zoneEnd'))} · ${where}"></td>`
   +`<td>${sel(`${base}.profile`,z.profile,profiles,`${t('profile')} · ${where}`)}</td>`
   +`<td>${sel(`${base}.section`,z.section,opts,`${t('startSection')} · ${where}`)}</td>`
   +`<td>${variable?sel(`${base}.end_section`,z.end_section??z.section,opts,`${t('endSection')} · ${where}`):'<span class="zt-none">—</span>'}</td>`
   +`<td>${variable?sel(`${base}.plates`,z.plates||'start',[['start',t('zbPlatesStart')],['end',t('zbPlatesEnd')],['deep',t('zbPlatesDeep')]],`${t('platesFrom')} · ${where}`):'<span class="zt-none">—</span>'}</td>`
   +`<td><button class="icon-button" data-remove-zone="${i},${j}" ${s.zones.length===1?'disabled':''} title="${t('remove')}" aria-label="${t('remove')} · ${where}">×</button></td></tr>`;
 }).join('');
 return `<section class="section-card span-zones"><b>${t('span')} ${i+1} · ${fmt(s.length)} m</b><div class="zone-bar" aria-hidden="true">${bar}</div>`
  +`<table class="zone-table"><thead><tr><th>${t('zbEnd')}</th><th>${t('zbProfile')}</th><th>${t('zbStart')}</th><th>${t('zbTarget')}</th><th>${t('zbPlates')}</th><th></th></tr></thead><tbody>${rows}</tbody></table>`
  +`<button class="add-button" data-add-zone="${i}" ${s.zones.length>=12?'disabled':''}>${t('addZone')}</button></section>`;
}
