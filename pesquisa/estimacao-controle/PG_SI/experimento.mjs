/*
 * Experimento de observabilidade e controle no CSTR PG SI de Brandão.
 * Uso: node experimento.mjs  (Node >=24). Somente bibliotecas padrão.
 */
import { writeFileSync } from 'node:fs';
import { BASE, P, NOMINAL, LIMITS, flow, integrate } from './modelo/model.ts';
import {dt,inner,horizon,steps,plans,washout,perturb,rand,normal,quantile,atTarget,landscape} from './operadores.mjs';
const widths = [0.035, 0.10, 0.22, 0.40], targets = [-0.12, -0.055, 0.035, 0.085];
const signs = [-1, -0.45, 0.45, 1];
const halfAssayError = 0.012;
const methods = ['center','minimax','trigger','trigger_center','width','lottery','always'];
function csv(name, data) {
  const keys=Object.keys(data[0]);writeFileSync(new URL(name,import.meta.url),[keys.join(','),...data.map(v=>keys.map(k=>v[k]).join(','))].join('\n')+'\n');
}
const states=[];
for(const w of widths) for(const s of targets) states.push({w,s,r:landscape(BASE,w,0,s,NOMINAL.mw).ambiguity});
// Fixed prospectively from a separate grid of admissible starting conditions, without true concentrations or outcomes.
const devWidths=[0.045,0.12,0.20,0.34], devTargets=[-0.10,-0.035,0.05,0.10];
const calibration=devWidths.flatMap(w=>devTargets.map(s=>landscape(BASE,w,0,s,NOMINAL.mw).ambiguity));
const threshold=quantile(calibration,0.5);
const cases=[];
for(const [i,{w,s,r}] of states.entries()) for(let j=0;j<signs.length;j++) for(let replica=0;replica<2;replica++) {
  cases.push({id:cases.length,i,j,replica,w,s,r,delta:signs[j]*w,seed:70001+i*30+replica});
}
// Compare with an equal number of assays drawn at random from the known cohort (without labels).
const budget=cases.filter(z=>z.r>threshold).length;
const lotteryR=rand(188329);
const lottery=new Set(cases.map(z=>({id:z.id,key:lotteryR()})).sort((a,b)=>a.key-b.key).slice(0,budget).map(z=>z.id));
const widthSelection=new Set([...cases].sort((a,b)=>b.w-a.w || a.id-b.id).slice(0,budget).map(z=>z.id));
function simulate(z,method) {
  let truth=perturb(BASE,z.delta), center=[...BASE], width=z.w, previous=NOMINAL.mw;
  const rng=rand(z.seed);
  const assayNoise=(2*rng()-1)*halfAssayError;
  const sample=((method==='trigger'||method==='trigger_center')&&z.r>threshold)||(method==='width'&&widthSelection.has(z.id))||(method==='lottery'&&lottery.has(z.id))||method==='always';
  if(sample) {
    const reading=truth[2]+assayNoise-center[2];
    const lo=Math.max(-width,reading-halfAssayError), hi=Math.min(width,reading+halfAssayError);
    center=perturb(center,(lo+hi)/2);width=(hi-lo)/2;
  }
  let iae=0,sse=0,tv=0,maxT=truth[4],off=0,boundMiss=0,maxBandGap=0,noFeasible=0;
  for(let k=0;k<steps;k++) {
    const L=landscape(center,width,k,z.s,previous);
    const u=(method==='center'||method==='trigger_center')?L.central:L.compact;
    noFeasible+=Number(L.infeasible);
    const input={...NOMINAL,mw:u};
    truth=integrate(truth,input,dt,inner);
    center=integrate(center,input,dt,inner);
    width*=washout;
    center[4]+=0.25*(truth[4]+0.025*normal(rng)-center[4]);
    center[5]+=0.25*(truth[5]+0.025*normal(rng)-center[5]);
    iae+=dt*Math.abs(truth[2]-atTarget(k+1,z.s));
    sse+=(truth[2]-center[2])**2;
    tv+=Math.abs(u-previous);previous=u;
    maxT=Math.max(maxT,truth[4]);off+=Number(truth[4]>LIMITS.study+1e-9);
    maxBandGap=Math.max(maxBandGap,Math.abs(center[2]-truth[2])-width);
    boundMiss+=Number(Math.abs(center[2]-truth[2])>width+1e-9);
  }
  return {case_id:z.id,width:z.w,target:z.s,initial_offset:z.delta,replica:z.replica,method,sampled:Number(sample),rmse:Math.sqrt(sse/steps),iae,tv,max_T:maxT,thermal_steps:off,max_band_overrun:maxBandGap,steps_outside_composition_band:boundMiss,no_plan_steps:noFeasible};
}
const rows=[];
for(const z of cases) for(const method of methods) rows.push(simulate(z,method));
csv('episodios.csv',rows);
const summary=methods.map(method=>{
  const group=rows.filter(z=>z.method===method);
  const avg=key=>group.reduce((s,v)=>s+v[key],0)/group.length;
  return {method,n:group.length,samples:group.reduce((s,v)=>s+v.sampled,0),mean_rmse:avg('rmse'),mean_iae:avg('iae'),p90_iae:quantile(group.map(v=>v.iae),.9),mean_TV:avg('tv'),max_T:Math.max(...group.map(v=>v.max_T)),episodes_over_T:group.filter(v=>v.thermal_steps>0).length,band_miss_steps:group.reduce((s,v)=>s+v.steps_outside_composition_band,0),no_feasible_steps:group.reduce((s,v)=>s+v.no_plan_steps,0)};
});
csv('resumo.csv',summary);
// Independently expand every composition hypothesis and check rank-three costs against full RK4.
const audit=[];let maxCostDifference=0, maxThermalDifference=0, maxCompositionDifference=0;
const L=landscape(BASE,.30,0,.085,NOMINAL.mw);
for(const v of L.costs) for(let i=0;i<=32;i++){
  const d=.30*(i-16)/16;
  let x=perturb(BASE,d), z=[...BASE],c=0;
  for(let j=1;j<=horizon;j++){
    x=integrate(x,{...NOMINAL,mw:v.u},dt,.001);
    z=integrate(z,{...NOMINAL,mw:v.u},dt,.001);
    maxThermalDifference=Math.max(maxThermalDifference,Math.abs(x[4]-z[4]),Math.abs(x[5]-z[5]));
    maxCompositionDifference=Math.max(maxCompositionDifference,Math.abs(x[2]-z[2]-d*washout**j));
    c+=(x[2]-atTarget(j,.085))**2;
  }
  c=c/horizon+.00055*((v.u-NOMINAL.mw)/400)**2;
  const compact=v.c+v.b*d+v.a*d*d;
  maxCostDifference=Math.max(maxCostDifference,Math.abs(c-compact));
  audit.push({water:v.u,offset:d,expanded:c,compressed:compact});
}
csv('custos_verificacao.csv',audit);
console.log(JSON.stringify({base:BASE,washout,threshold,budget,cases:cases.length,summary,maxCostDifference,maxThermalDifference,maxCompositionDifference},null,2));
