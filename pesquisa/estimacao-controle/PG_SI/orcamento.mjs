// Out-of-design extension: episode-specific actuator authority and exactly B assay slots.
import { writeFileSync } from 'node:fs';
import {BASE,NOMINAL,integrate} from './modelo/model.ts';
import {dt,inner,steps,plans,washout,rand,normal,perturb,atTarget,landscape} from './operadores.mjs';
const available={ampla:plans,estreita:[405,NOMINAL.mw,515],fixa:[NOMINAL.mw]};
const offsets=[-1,-.45,.45,1],contexts=[];
const draw=rand(919326);
for(const [authority,grid] of Object.entries(available)) for(const width of [.045,.10,.22,.38]) for(const shift of [-.12,-.055,.035,.085]){
  const {feasible}=landscape(BASE,width,0,shift,NOMINAL.mw,grid);
  const costs=offsets.map(v=>feasible.map(a=>a.c+a.b*v*width+a.a*(v*width)**2));
  const known=costs.reduce((s,row)=>s+Math.min(...row)/costs.length,0);
  const unknown=Math.min(...feasible.map((_,j)=>costs.reduce((s,row)=>s+row[j]/costs.length,0)));
  contexts.push({i:contexts.length,authority,grid,width,shift,info:Math.max(0,unknown-known),variance:width**2*.60125,tie:draw()});
}
const maxInfo=Math.max(...contexts.map(z=>z.info)),maxVariance=Math.max(...contexts.map(z=>z.variance));
const scores={largura:z=>z.variance,valor_acao:z=>z.info,conjunto:z=>.5*z.variance/maxVariance+.5*z.info/maxInfo,sorteio:z=>z.tie};
const slots=16;
const picks=Object.fromEntries(Object.entries(scores).map(([name,fn])=>[name,new Set([...contexts].sort((a,b)=>fn(b)-fn(a)||a.tie-b.tie).slice(0,slots).map(z=>z.i))]));
const records=[];
for(const z of contexts) for(const scale of offsets) for(let rep=0;rep<2;rep++) for(const sample of [0,1]){
  const r=rand(88001+4*z.i+rep),delta=scale*z.width;
  const assayNoise=(2*r()-1)*.012;
  let x=perturb(BASE,delta),c=[...BASE],w=z.width,last=NOMINAL.mw;
  if(sample){
    const lo=Math.max(-w,delta+assayNoise-.012), hi=Math.min(w,delta+assayNoise+.012);
    c=perturb(c,(lo+hi)/2);w=(hi-lo)/2;
  }
  let sse=0,iae=0,tv=0,maxT=x[4];
  for(let k=0;k<steps;k++){
    const u=landscape(c,w,k,z.shift,last,z.grid).compact,inp={...NOMINAL,mw:u};
    x=integrate(x,inp,dt,inner);c=integrate(c,inp,dt,inner);w*=washout;
    c[4]+=.25*(x[4]+.025*normal(r)-c[4]);c[5]+=.25*(x[5]+.025*normal(r)-c[5]);
    iae+=dt*Math.abs(x[2]-atTarget(k+1,z.shift));sse+=(c[2]-x[2])**2;
    tv+=Math.abs(last-u);last=u;maxT=Math.max(maxT,x[4]);
  }
  records.push({context:z.i,authority:z.authority,width:z.width,shift:z.shift,scale,rep,sample,rmse:Math.sqrt(sse/steps),iae,tv,maxT});
}
function csv(name, rows){const h=Object.keys(rows[0]);writeFileSync(new URL(name,import.meta.url),[h.join(','),...rows.map(v=>h.map(k=>v[k]).join(','))].join('\n')+'\n');}
const sum=[];
for(const [name,set] of Object.entries(picks)){
 const rows=records.filter(v=>v.sample===+set.has(v.context));
 const mean=k=>rows.reduce((s,v)=>s+v[k],0)/rows.length;
 sum.push({name,n:rows.length,samples:rows.filter(v=>v.sample).length,rmse:mean('rmse'),iae:mean('iae'),tv:mean('tv'),maxT:Math.max(...rows.map(v=>v.maxT)),fixed_samples:rows.filter(v=>v.authority==='fixa'&&v.sample).length});
}
csv('orcamento_resumo.csv',sum);csv('orcamento_episodios.csv',records);
csv('orcamento_selecao.csv',contexts.map(z=>({context:z.i,authority:z.authority,width:z.width,shift:z.shift,expected_perfect_information:z.info,variance:z.variance,...Object.fromEntries(Object.entries(picks).map(([n,v])=>[n,+v.has(z.i)]))})));
