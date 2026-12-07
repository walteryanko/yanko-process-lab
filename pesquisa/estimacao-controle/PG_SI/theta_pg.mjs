// Prediction by a reflecting heat kernel on the unobservable PG coordinate.
import {writeFileSync} from 'node:fs';
import {BASE,NOMINAL,integrate} from './modelo/model.ts';
import {dt,inner,steps,washout,rand,normal,atTarget,landscape} from './operadores.mjs';
const L=.24, span=2*L, N=81, diffusion=.045, instrument=.075;
const grid=Array.from({length:N},(_,i)=>-L+(i+.5)*span/N);
const reflect=x=>{const t=((x+L)%(2*span)+2*span)%(2*span); return -L+(t<=span?t:2*span-t);};
const bell=(x,s)=>Math.exp(-.5*(x/s)**2)/(s*Math.sqrt(2*Math.PI));
function normalize(p){const total=p.reduce((s,v)=>s+v,0);return p.map(v=>v/total);}
function reflectPdf(x,m,s){
  let sum=0;for(let j=-5;j<=5;j++)
    sum+=bell(x-m+2*j*span,s)+bell(x+m+2*L+2*j*span,s);
  return sum;
}
let kernelDifference=0,colError=0;
const theta=grid.map(y=>grid.map(x=>{
  let t=1;
  for(let n=1;n<N;n++){
    const w=n*Math.PI/span;
    t+=2*Math.exp(-.5*(w*diffusion)**2)*Math.cos(w*(x+L))*Math.cos(w*(washout*y+L));
  }
  const mass=t/N;
  kernelDifference=Math.max(kernelDifference,Math.abs(mass-reflectPdf(x,washout*y,diffusion)*span/N));
  return Math.max(mass,0);
}));
for (const col of theta) colError=Math.max(colError,Math.abs(col.reduce((a,b)=>a+b)-1));
const priorSd=.024,priorLocation=.168;
const prior=normalize(grid.map(d=>(reflectPdf(d,priorLocation,priorSd)+reflectPdf(d,-priorLocation,priorSd))*.5));
const methods=['kalman','dois_gaussianos','theta'];
function run(seed,regime,method) {
  const rng=rand(seed);
  let d=reflect((rng()<.5?-1:1)*(regime==='projeto'?priorLocation:0.10)+priorSd*normal(rng));
  let p=[...prior], mus=method==='kalman'?[0]:[-priorLocation,priorLocation], vars=method==='kalman'?[priorLocation**2+priorSd**2]:[priorSd**2,priorSd**2];
  let weights=mus.map(()=>1/mus.length);
  let center=[...BASE],last=NOMINAL.mw,iae=0,sse=0,tv=0,maxT=BASE[4];
  const target=seed%2===0?-.075:.075;
  for(let k=0;k<steps;k++) {
    if(k%6===0){
      const obs=d+instrument*normal(rng); // observed C_C - common predicted C_C 
      if(method==='theta') p=normalize(p.map((v,i)=>v*bell(obs-grid[i],instrument)));
      else {
        weights=normalize(weights.map((v,i)=>v*bell(obs-mus[i],Math.sqrt(vars[i]+instrument**2))));
        for(let i=0;i<mus.length;i++) {
          const gain=vars[i]/(vars[i]+instrument**2);
          mus[i]+=gain*(obs-mus[i]); vars[i]*=1-gain;
        }
      }
    }
    const dHat=method==='theta'?p.reduce((s,v,i)=>s+v*grid[i],0):weights.reduce((s,v,i)=>s+v*mus[i],0);
    const stateCosts=landscape(center,0,k,target,last).feasible;
    const best=stateCosts.reduce((a,b)=>(a.c+a.b*dHat<=b.c+b.b*dHat)?a:b);
    const action=best.u;
    sse+=(d-dHat)**2;
    tv+=Math.abs(last-action);last=action;
    center=integrate(center,{...NOMINAL,mw:action},dt,inner);
    const sd=regime==='projeto'?diffusion:.074;
    const drift=regime==='projeto'?0:(k>=8&&k<16?.020:0);
    d=reflect(washout*d+drift+sd*normal(rng));
    maxT=Math.max(maxT,center[4]);iae+=dt*Math.abs(center[2]+d-atTarget(k+1,target));
    if(method==='theta'){
      const next=Array(N).fill(0);
      for(let j=0;j<N;j++) for(let i=0;i<N;i++) next[i]+=p[j]*theta[j][i];
      p=normalize(next);
    } else {
      mus=mus.map(v=>washout*v);vars=vars.map(v=>washout**2*v+diffusion**2);
    }
  }
  return {regime,seed,method,rmse:Math.sqrt(sse/steps),iae,tv,maxT};
}
const rows=[];for(const regime of ['projeto','desvio']) for(let i=0;i<64;i++) for(const method of methods) rows.push(run(150001+i,regime,method));
function save(name,data){
const keys=Object.keys(data[0]);writeFileSync(new URL(name,import.meta.url),[keys.join(','),...data.map(v=>keys.map(k=>v[k]).join(','))].join('\n')+'\n');}
save('theta_episodios.csv',rows);
const summary=[];
for(const regime of ['projeto','desvio'])for (const method of methods){
  const r=rows.filter(v=>v.regime===regime&&v.method===method);
  const avg=k=>r.reduce((s,v)=>s+v[k],0)/r.length;
  summary.push({regime,method,n:r.length,rmse:avg('rmse'),iae:avg('iae'),tv:avg('tv'),maxT:Math.max(...r.map(v=>v.maxT))});
}
save('theta_resumo.csv',summary);
console.log(JSON.stringify({summary,kernelDifference,colError},null,2));
