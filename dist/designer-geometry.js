"use strict";
// v1.06 — geometry of the section designer, without any interface: outlines of
// the parts (mm), ready-made examples, conversion to polygons. Also loaded by
// the Python tests through Node.
//
// A part: {type, x, y, rotation, mirror, dims, points, void, material, E, nu,
// gamma}. (x, y) is the reference point of the part: middle of the bottom edge
// for the symmetric shapes, centre for the round ones, outer corner for the
// angle and the channel, origin of the points for a polygon.
const DS_MATERIALS={steel:{E:200000,nu:.3,gamma:77},concrete:{E:28000,nu:.2,gamma:24},aluminium:{E:70000,nu:.33,gamma:27},custom:{E:200000,nu:.3,gamma:77}};
const DS_DIMS={
 rect:{b:200,h:20},
 circle:{d:100},
 tube:{d:300,t:12},
 isection:{h:900,tw:12,bt:300,tt:20,bb:300,tb:20,r:0},
 tee:{h:200,tw:12,b:200,t:16,r:0},
 channel:{h:300,b:90,tw:10,t:16,r:0},
 angle:{a:150,b:150,t:12,r:0},
 box:{h:900,b:500,tw:12,tt:20,tb:20},
 riveted:{hw:1200,tw:10,a:150,b:150,t:12,ot:12,ob:12},
 polygon:{}
};
const dsRect=(x0,y0,x1,y1)=>[[x0,y0],[x1,y0],[x1,y1],[x0,y1]];
// Circle as a polygon of the same area as the true circle.
function dsCircle(d,n=72){const r=d/2*Math.sqrt(2*Math.PI/(n*Math.sin(2*Math.PI/n)));return Array.from({length:n},(_,k)=>{const a=2*Math.PI*(k+.5)/n;return [r*Math.cos(a),r*Math.sin(a)];});}
// Rounds the corners listed in ``at`` (indices) with the radius r.
function dsFillet(points,at,r,n=8){
 if(!(r>0))return points;
 return points.flatMap((p,i)=>{
  if(!at.includes(i))return [p];
  const m=points.length,q=points[(i+m-1)%m],s=points[(i+1)%m],u=[q[0]-p[0],q[1]-p[1]],v=[s[0]-p[0],s[1]-p[1]],lu=Math.hypot(...u),lv=Math.hypot(...v);
  const cos=(u[0]*v[0]+u[1]*v[1])/lu/lv,half=Math.acos(Math.max(-1,Math.min(1,cos)))/2,cut=Math.min(r/Math.tan(half),lu*.999,lv*.999),R=cut*Math.tan(half);
  const a=[p[0]+u[0]/lu*cut,p[1]+u[1]/lu*cut],b=[p[0]+v[0]/lv*cut,p[1]+v[1]/lv*cut],w=[u[0]/lu+v[0]/lv,u[1]/lu+v[1]/lv],lw=Math.hypot(...w),c=[p[0]+w[0]/lw*R/Math.sin(half),p[1]+w[1]/lw*R/Math.sin(half)];
  const a0=Math.atan2(a[1]-c[1],a[0]-c[0]);let da=Math.atan2(b[1]-c[1],b[0]-c[0])-a0;while(da>Math.PI)da-=2*Math.PI;while(da<-Math.PI)da+=2*Math.PI;
  return Array.from({length:n+1},(_,k)=>k===0?a:k===n?b:[c[0]+R*Math.cos(a0+da*k/n),c[1]+R*Math.sin(a0+da*k/n)]);
 });
}
const dsAngle=(a,b,t,r=0)=>dsFillet([[0,0],[a,0],[a,t],[t,t],[t,b],[0,b]],[3],r);
// Outlines of a part in its own axes (even-odd rule).
function dsLocalRings(part){
 const d=part.dims||{};
 switch(part.type){
  case 'rect':return [dsRect(-d.b/2,0,d.b/2,d.h)];
  case 'circle':return [dsCircle(d.d)];
  case 'tube':return [dsCircle(d.d),dsCircle(d.d-2*d.t)];
  case 'isection':{const w=d.tw/2,y=d.h-d.tt;return [dsFillet([[-d.bb/2,0],[d.bb/2,0],[d.bb/2,d.tb],[w,d.tb],[w,y],[d.bt/2,y],[d.bt/2,d.h],[-d.bt/2,d.h],[-d.bt/2,y],[-w,y],[-w,d.tb],[-d.bb/2,d.tb]],[3,4,9,10],d.r)];}
  case 'tee':{const w=d.tw/2,y=d.h-d.t;return [dsFillet([[-w,0],[w,0],[w,y],[d.b/2,y],[d.b/2,d.h],[-d.b/2,d.h],[-d.b/2,y],[-w,y]],[2,7],d.r)];}
  case 'channel':return [dsFillet([[0,0],[d.b,0],[d.b,d.t],[d.tw,d.t],[d.tw,d.h-d.t],[d.b,d.h-d.t],[d.b,d.h],[0,d.h]],[3,4],d.r)];
  case 'angle':return [dsAngle(d.a,d.b,d.t,d.r)];
  case 'box':return [dsRect(-d.b/2,0,d.b/2,d.h),dsRect(-d.b/2+d.tw,d.tb,d.b/2-d.tw,d.h-d.tt)];
  // Web plate and four angles; the angles stand ot / ob beyond the plate.
  case 'riveted':{const w=d.tw/2,L=(sx,y0,sy)=>dsAngle(d.a,d.b,d.t).map(([x,y])=>[sx*(w+x),y0+sy*y]);return [dsRect(-w,0,w,d.hw),L(1,d.hw+d.ot,-1),L(-1,d.hw+d.ot,-1),L(1,-d.ob,1),L(-1,-d.ob,1)];}
  default:return [part.points||[]];
 }
}
function dsPlace(part,[x,y]){
 const a=(part.rotation||0)*Math.PI/180,u=part.mirror?-x:x;let c=Math.cos(a),s=Math.sin(a);
 if(Math.abs(c)<1e-12)c=0;if(Math.abs(s)<1e-12)s=0;
 return [part.x+u*c-y*s,part.y+u*s+y*c];
}
const dsRings=part=>dsLocalRings(part).map(ring=>ring.map(p=>dsPlace(part,p)));
// Why the dimensions of a part make no sense, or null.
function dsPartError(part){
 const d=part.dims||{};
 if(part.type==='polygon')return (part.points||[]).length<3?'points':null;
 if(Object.entries(d).some(([k,v])=>!Number.isFinite(v)||v<0||(v===0&&!['r','ot','ob'].includes(k))))return 'dims';
 if(part.type==='isection'&&(d.tt+d.tb>=d.h||d.tw>Math.min(d.bt,d.bb)||2*d.r>d.h-d.tt-d.tb||2*d.r>Math.min(d.bt,d.bb)-d.tw))return 'dims';
 if(part.type==='tee'&&(d.t>=d.h||d.tw>d.b||d.r>d.h-d.t||2*d.r>d.b-d.tw))return 'dims';
 if(part.type==='channel'&&(2*d.t>=d.h||d.tw>=d.b||2*d.r>d.h-2*d.t||d.r>d.b-d.tw))return 'dims';
 if(part.type==='angle'&&(d.t>=Math.min(d.a,d.b)||d.r>Math.min(d.a,d.b)-d.t))return 'dims';
 if(part.type==='box'&&(d.tt+d.tb>=d.h||2*d.tw>=d.b))return 'dims';
 if(part.type==='tube'&&2*d.t>=d.d)return 'dims';
 if(part.type==='riveted'&&(d.t>=Math.min(d.a,d.b)||2*d.b>=d.hw+d.ot+d.ob||Math.max(d.ot,d.ob)>=d.b))return 'dims';
 return null;
}
function dsPart(type,over={}){
 const {dims,material='steel',...rest}=over;
 return {type,x:0,y:0,rotation:0,mirror:false,void:false,dims:{...DS_DIMS[type],...dims},points:[],material,...DS_MATERIALS[material],...rest};
}
// A shape as separate parts (plates, angles), to edit them one by one.
function dsExplode(part){
 const d=part.dims,plate=(b,h,x,y)=>['rect',{b,h},x,y,0,false];let list=null;
 if(d.r>0)list=null;
 else if(part.type==='isection')list=[plate(d.bb,d.tb,0,0),plate(d.tw,d.h-d.tt-d.tb,0,d.tb),plate(d.bt,d.tt,0,d.h-d.tt)];
 else if(part.type==='tee')list=[plate(d.tw,d.h-d.t,0,0),plate(d.b,d.t,0,d.h-d.t)];
 else if(part.type==='channel')list=[plate(d.b,d.t,d.b/2,0),plate(d.tw,d.h-2*d.t,d.tw/2,d.t),plate(d.b,d.t,d.b/2,d.h-d.t)];
 else if(part.type==='box')list=[plate(d.b,d.tb,0,0),plate(d.tw,d.h-d.tt-d.tb,-(d.b-d.tw)/2,d.tb),plate(d.tw,d.h-d.tt-d.tb,(d.b-d.tw)/2,d.tb),plate(d.b,d.tt,0,d.h-d.tt)];
 else if(part.type==='riveted'){const L=(x,y,rotation,mirror)=>['angle',{a:d.a,b:d.b,t:d.t,r:0},x,y,rotation,mirror],w=d.tw/2,top=d.hw+d.ot;list=[plate(d.tw,d.hw,0,0),L(w,top,180,true),L(-w,top,180,false),L(w,-d.ob,0,false),L(-w,-d.ob,0,true)];}
 if(!list)return null;
 return list.map(([type,dims,x,y,rotation,mirror])=>{
  const [px,py]=dsPlace(part,[x,y]);
  // Mirror of the whole = mirror of the piece, turning the other way.
  return {...part,type,dims,points:[],x:dsTidy(px),y:dsTidy(py),mirror:mirror!==part.mirror,rotation:dsTurn(part.rotation+(part.mirror?-rotation:rotation))};
 });
}
const dsTidy=v=>{const r=Math.round(v*1e4)/1e4;return r===0?0:r;};
const dsTurn=a=>{const r=((a%360)+360)%360;return r>180?r-360:r;};
function dsToPolygon(part){
 const rings=dsRings(part);if(rings.length!==1)return null;
 const [x,y]=rings[0][0];return {...part,type:'polygon',dims:{},rotation:0,mirror:false,x:dsTidy(x),y:dsTidy(y),points:rings[0].map(p=>[dsTidy(p[0]-x),dsTidy(p[1]-y)])};
}
// --- v1.07: alignment, contact, slab on girders, bridge section ----------------
const dsBoxOf=parts=>parts.flatMap(p=>dsRings(p).flat()).reduce((a,[x,y])=>[Math.min(a[0],x),Math.min(a[1],y),Math.max(a[2],x),Math.max(a[3],y)],[Infinity,Infinity,-Infinity,-Infinity]);
const dsShift=(p,dx,dy)=>{p.x=dsTidy(p.x+dx);p.y=dsTidy(p.y+dy);};
// Moves each part listed in ``moving`` to the same face or centre as the box of
// the parts listed in ``refs``. mode: left, cx, right (x), bottom, cy, top (y).
function dsAlignParts(parts,moving,refs,mode){
 const at={left:b=>b[0],cx:b=>(b[0]+b[2])/2,right:b=>b[2],bottom:b=>b[1],cy:b=>(b[1]+b[3])/2,top:b=>b[3]}[mode],goal=at(dsBoxOf(refs.map(i=>parts[i]))),x=['left','cx','right'].includes(mode);
 for(const i of moving){const d=goal-at(dsBoxOf([parts[i]]));dsShift(parts[i],x?d:0,x?0:d);}
}
// Slides the block ``moving`` against the block ``refs`` until the first exact
// contact. side: where the block ends up (left, right, top, bottom of the
// reference). Its position along the face is kept, unless ``centre`` is asked
// or the two blocks do not face each other.
function dsGlueParts(parts,moving,refs,side,centre=false){
 const x=side==='left'||side==='right',sign=side==='right'||side==='top'?1:-1,box=list=>dsBoxOf(list.map(i=>parts[i]));
 const a=box(refs),b=box(moving),k=x?1:0,facing=Math.min(a[k+2],b[k+2])-Math.max(a[k],b[k])>1e-3;
 if(centre||!facing){const d=(a[k]+a[k+2]-b[k]-b[k+2])/2;for(const i of moving)dsShift(parts[i],x?0:d,x?d:0);}
 // Edges as [v0, u0, v1, u1]: u along the movement, v along the face.
 const edges=(list,s)=>list.flatMap(i=>dsRings(parts[i]).flatMap(r=>r.map((p,n)=>{const q=r[(n+1)%r.length],e=[p,q].map(z=>x?[z[1],s*z[0]]:[z[0],s*z[1]]);if(e[0][0]>e[1][0])e.reverse();return [...e[0],...e[1]];}))).filter(e=>e[2]-e[0]>1e-6);
 const fixed=edges(refs,sign),own=edges(moving,sign),cuts=[...new Set([...fixed,...own].flatMap(e=>[e[0],e[2]]))].sort((p,q)=>p-q);let d=-Infinity;
 const face=(list,v0,v1,pick)=>{const on=list.filter(e=>e[0]<=v0+1e-9&&e[2]>=v1-1e-9);return on.length?[v0,v1].map(v=>pick(...on.map(e=>e[1]+(e[3]-e[1])*(v-e[0])/(e[2]-e[0])))):null;};
 for(let n=1;n<cuts.length;n++){
  const v0=cuts[n-1],v1=cuts[n];if(v1-v0<1e-6)continue;const f=face(fixed,v0,v1,Math.max),o=face(own,v0,v1,Math.min);
  if(f&&o)d=Math.max(d,f[0]-o[0],f[1]-o[1]);
 }
 if(!Number.isFinite(d))return false;
 for(const i of moving)dsShift(parts[i],x?sign*d:0,x?0:sign*d);
 return true;
}
// Slab on girders. slab: {n, spacings: [mm…], left, right, t, haunch, E, same}.
const DS_SLAB={n:4,spacings:[2500],left:1250,right:1250,t:200,haunch:50,E:28000,same:true};
const DS_GIRDER={h:1200,tw:14,bt:350,tt:25,bb:600,tb:50,r:0};
const dsGirderTop=p=>p.type==='riveted'?p.dims.hw+p.dims.ot:p.dims.h;
const dsGirderBottom=p=>p.type==='riveted'?-p.dims.ob:0;
const dsGirderWidth=p=>p.type==='riveted'?2*p.dims.a+p.dims.tw:p.dims.bt;
const dsIsGirder=p=>!p.void&&['isection','riveted'].includes(p.type)&&p.material!=='concrete';
// The n − 1 spacings: the last value typed is repeated.
const dsSpacings=s=>Array.from({length:s.n-1},(_,i)=>s.spacings[Math.min(i,s.spacings.length-1)]);
// Redraws the girders (tops at the same level), haunches and slab. The girders
// already drawn keep their dimensions; other steel parts are left alone.
function dsSlabParts(slab,parts=[]){
 const s={...DS_SLAB,...slab},old=parts.filter(dsIsGirder).sort((a,b)=>a.x-b.x),first=old[0]||dsPart('isection',{dims:DS_GIRDER});
 const girders=Array.from({length:s.n},(_,i)=>({...JSON.parse(JSON.stringify(s.same?first:old[i]||old.at(-1)||first)),rotation:0,mirror:false}));
 const base=Math.max(...girders.map(p=>dsGirderTop(p)-dsGirderBottom(p))),at=dsSpacings(s),total=at.reduce((a,v)=>a+v,0);let x=-total/2;
 girders.forEach((p,i)=>{p.x=dsTidy(x);p.y=dsTidy(base-dsGirderTop(p));x+=at[i]||0;});
 const concrete=(X,y,b,h)=>dsPart('rect',{material:'concrete',E:s.E,x:dsTidy(X),y:dsTidy(y),dims:{b:dsTidy(b),h:dsTidy(h)}});
 const others=parts.filter(p=>!dsIsGirder(p)&&(p.material!=='concrete'||p.void)),b=total+s.left+s.right;
 return [...girders,...(s.haunch>0?girders.map(p=>concrete(p.x,base,dsGirderWidth(p),s.haunch)):[]),concrete((s.right-s.left)/2,base+s.haunch,b,s.t),...others];
}
// --- drawing -> bridge section
const dsSame=(a,b,tol=.01)=>Math.abs(a-b)<=tol;
function dsSameRings(a,b){
 const key=r=>{const c=dsBoxOf([{type:'polygon',x:0,y:0,points:r}]);return c;},left=b.map(r=>[key(r),r]);
 return a.length===b.length&&a.every(r=>{const k=key(r),i=left.findIndex(([q,s])=>q.every((v,n)=>dsSame(v,k[n]))&&s.length===r.length&&r.every(p=>s.some(z=>dsSame(p[0],z[0])&&dsSame(p[1],z[1]))));if(i<0)return false;left.splice(i,1);return true;});
}
// The steel parts read as one upright I-girder or one web plate with four equal
// angles; null when they are anything else.
function dsReadGirder(parts){
 if(!parts.length||parts.some(p=>p.void||dsPartError(p)))return null;
 const one=parts[0],turn=Math.abs(one.rotation||0);
 if(parts.length===1&&one.type==='isection'&&(turn<1e-9||dsSame(turn,180,1e-9))){
  const d=one.dims,up=turn<1e-9;return {type:'isection',x:one.x,y:up?one.y:one.y-d.h,fillet:d.r>0,dims:up?{...d,r:0}:{...d,r:0,bt:d.bb,tt:d.tb,bb:d.bt,tb:d.tt}};
 }
 if(parts.length===1&&one.type==='riveted'&&(turn<1e-9||dsSame(turn,180,1e-9))){
  const d=one.dims,up=turn<1e-9;return {type:'riveted',x:one.x,y:up?one.y:one.y-d.hw,dims:up?{...d}:{...d,ot:d.ob,ob:d.ot}};
 }
 const rings=parts.flatMap(dsRings),boxes=parts.map(p=>dsBoxOf([p])),mid=b=>(b[0]+b[2])/2,all=dsBoxOf(parts);let dims=null,type='',web=null;
 if(parts.length===3&&parts.every(p=>p.type==='rect')){
  const [b,w,t]=[...boxes].sort((p,q)=>p[1]+p[3]-q[1]-q[3]);
  if([b,t].every(q=>dsSame(mid(q),mid(w)))&&dsSame(b[3],w[1])&&dsSame(w[3],t[1])){
   dims={h:t[3]-b[1],tw:w[2]-w[0],bt:t[2]-t[0],tt:t[3]-t[1],bb:b[2]-b[0],tb:b[3]-b[1],r:0};web=w;
   if(rings.every(r=>r.length===4&&r.every(p=>boxes.some(q=>(dsSame(p[0],q[0])||dsSame(p[0],q[2]))&&(dsSame(p[1],q[1])||dsSame(p[1],q[3]))))))type='isection';
  }
 }else if(parts.length===5&&parts.filter(p=>p.type==='rect').length===1&&parts.filter(p=>p.type==='angle').length===4){
  const i=parts.findIndex(p=>p.type==='rect'),L=boxes.find((_,n)=>n!==i),leg=parts.find(p=>p.type==='angle').dims;web=boxes[i];
  dims={hw:web[3]-web[1],tw:web[2]-web[0],a:L[2]-L[0],b:L[3]-L[1],t:leg.t,ot:all[3]-web[3],ob:web[1]-all[1]};
  if(dims.ot>-.01&&dims.ob>-.01){dims.ot=Math.max(0,dims.ot);dims.ob=Math.max(0,dims.ob);if(dsSameRings(rings,dsRings(dsPart('riveted',{x:mid(web),y:web[1],dims}))))type='riveted';}
 }
 if(!type)return null;
 const out={type,x:dsTidy(mid(web)),y:dsTidy(type==='riveted'?web[1]:all[1]),dims:Object.fromEntries(Object.entries(dims).map(([k,v])=>[k,dsTidy(v)]))};
 return dsPartError(dsPart(type,{dims:out.dims}))?null:out;
}
// Fields of a bridge section (S6 resistance) for a girder read above.
function dsGirderFields(g){
 const d=g.dims;
 if(g.type==='isection')return {depth:d.h,top_width:d.bt,top_thickness:d.tt,web_thickness:d.tw,bottom_width:d.bb,bottom_thickness:d.tb,built_up:null};
 const b=dsTidy(2*d.a+d.tw);return {depth:dsTidy(d.hw+d.ot+d.ob),top_width:b,top_thickness:d.t,web_thickness:d.tw,bottom_width:b,bottom_thickness:d.t,built_up:{leg_out:d.a,leg_web:d.b,thickness:d.t,gap_top:d.ot,gap_bottom:d.ob,gauge:null}};
}
// What the drawing gives to the bridge. girders: one entry per steel girder,
// {fields, slab: {t, haunch, width} | null, fillet, E}; empty: only E and Ix.
function dsToBridge(parts){
 const none=reason=>({girders:[],reason});
 if(!parts.length||parts.some(p=>p.void))return none('shape');
 const concrete=parts.filter(p=>p.material==='concrete'),steel=parts.filter(p=>p.material!=='concrete');if(!steel.length)return none('shape');
 const single=dsReadGirder(steel),list=single?[single]:steel.map(p=>dsReadGirder([p]));if(list.some(g=>!g))return none('shape');
 if(new Set(steel.map(p=>p.E)).size>1)return none('shape');
 list.sort((a,b)=>a.x-b.x);
 const top=g=>dsTidy(g.y+dsGirderTop(g)),out=list.map(g=>({fields:dsGirderFields(g),slab:null,fillet:!!g.fillet,E:steel[0].E}));
 if(!concrete.length)return out.length===1?{girders:out}:none('shape');
 // Slab: the widest concrete rectangle; the others must be haunches under it.
 if(concrete.some(p=>p.type!=='rect'||p.rotation%180!==0))return none('slab');
 const boxes=concrete.map(p=>dsBoxOf([p])).sort((a,b)=>b[2]-b[0]-(a[2]-a[0])),[slab,...haunches]=boxes;
 if(list.some(g=>slab[1]-top(g)<-.01||g.x<slab[0]||g.x>slab[2])||haunches.some(h=>h[3]>slab[1]+.01||!list.some(g=>h[1]>=top(g)-.01&&g.x>h[0]&&g.x<h[2])))return none('slab');
 list.forEach((g,i)=>{const l=i?(list[i-1].x+g.x)/2:slab[0],r=i<list.length-1?(g.x+list[i+1].x)/2:slab[2];out[i].slab={t:dsTidy(slab[3]-slab[1]),haunch:Math.max(0,dsTidy(slab[1]-top(g))),width:dsTidy(r-l),E:concrete[0].E};});
 return {girders:out};
}
// A steel girder of the bridge, redrawn (with its slab when it is composite).
function dsFromBridge(s,name=''){
 const b=s.built_up,E=(s.E||200)*1000,own=E===DS_MATERIALS.steel.E?{}:{material:'custom',E};
 const g=b?dsPart('riveted',{y:b.gap_bottom,dims:{hw:dsTidy(s.depth-b.gap_top-b.gap_bottom),tw:s.web_thickness,a:b.leg_out,b:b.leg_web,t:b.thickness,ot:b.gap_top,ob:b.gap_bottom}}):dsPart('isection',{dims:{h:s.depth,tw:s.web_thickness,bt:s.top_width,tt:s.top_thickness,bb:s.bottom_width,tb:s.bottom_thickness,r:0}});
 Object.assign(g,own,own.E?{E}:{});const c=s.composite;if(!c?.enabled)return [g];
 const Ec=Math.round((3300*Math.sqrt(c.fc)+6900)*(c.unit_weight*1000/9.81/2300)**1.5),rect=(w,h,y)=>dsPart('rect',{material:'concrete',E:Ec,gamma:c.unit_weight,y,dims:{b:w,h}});
 return [g,...(c.haunch>0?[rect(dsGirderWidth(g),c.haunch,s.depth)]:[]),rect(c.effective_width,c.slab_thickness,dsTidy(s.depth+c.haunch))];
}
// Ready-made examples.
const DS_EXAMPLES=[
 {id:'isym',parts:()=>[dsPart('isection')]},
 {id:'imono',parts:()=>[dsPart('isection',{dims:{h:1200,tw:14,bt:350,tt:25,bb:600,tb:50}})]},
 {id:'riveted',parts:()=>[dsPart('riveted')]},
 {id:'composite',parts:()=>[dsPart('isection',{dims:{h:1200,tw:14,bt:350,tt:25,bb:600,tb:50}}),dsPart('rect',{material:'concrete',y:1200,dims:{b:350,h:50}}),dsPart('rect',{material:'concrete',y:1250,dims:{b:3000,h:225}})]},
 {id:'slab',slab:()=>({...DS_SLAB,spacings:[...DS_SLAB.spacings]}),parts:()=>dsSlabParts(DS_SLAB)},
 {id:'box',parts:()=>[dsPart('box')]},
 {id:'channel',parts:()=>[dsPart('channel')]},
 {id:'angle',parts:()=>[dsPart('angle')]},
 {id:'tee',parts:()=>[dsPart('tee')]},
 {id:'tube',parts:()=>[dsPart('tube')]}
];
// What the solver receives: outlines and materials, from back to front. The
// plate and the angles of a built-up girder stay separate pieces.
const dsOutlines=parts=>parts.flatMap(p=>{const o={void:!!p.void,E:p.E,nu:p.nu,gamma:p.gamma},rings=dsRings(p);return p.type==='riveted'?rings.map(r=>({rings:[r],...o})):[{rings,...o}];});
if(typeof module!=='undefined')module.exports={DS_EXAMPLES,DS_DIMS,dsPart,dsRings,dsExplode,dsToPolygon,dsPartError,dsOutlines,dsBoxOf,dsAlignParts,dsGlueParts,DS_SLAB,dsSlabParts,dsToBridge,dsFromBridge};
