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
// Ready-made examples.
const DS_EXAMPLES=[
 {id:'isym',parts:()=>[dsPart('isection')]},
 {id:'imono',parts:()=>[dsPart('isection',{dims:{h:1200,tw:14,bt:350,tt:25,bb:600,tb:50}})]},
 {id:'riveted',parts:()=>[dsPart('riveted')]},
 {id:'composite',parts:()=>[dsPart('isection',{dims:{h:1200,tw:14,bt:350,tt:25,bb:600,tb:50}}),dsPart('rect',{material:'concrete',y:1200,dims:{b:350,h:50}}),dsPart('rect',{material:'concrete',y:1250,dims:{b:3000,h:225}})]},
 {id:'box',parts:()=>[dsPart('box')]},
 {id:'channel',parts:()=>[dsPart('channel')]},
 {id:'angle',parts:()=>[dsPart('angle')]},
 {id:'tee',parts:()=>[dsPart('tee')]},
 {id:'tube',parts:()=>[dsPart('tube')]}
];
// What the solver receives: outlines and materials, from back to front. The
// plate and the angles of a built-up girder stay separate pieces.
const dsOutlines=parts=>parts.flatMap(p=>{const o={void:!!p.void,E:p.E,nu:p.nu,gamma:p.gamma},rings=dsRings(p);return p.type==='riveted'?rings.map(r=>({rings:[r],...o})):[{rings,...o}];});
if(typeof module!=='undefined')module.exports={DS_EXAMPLES,DS_DIMS,dsPart,dsRings,dsExplode,dsToPolygon,dsPartError,dsOutlines};
