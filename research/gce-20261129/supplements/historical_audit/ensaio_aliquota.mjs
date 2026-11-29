/** Node >=24. Input is the unmodified, MIT-licensed SI model at commit f4444d4.
 * node ensaio_aliquota.mjs PATH/TO/model.ts OUTPUT_DIRECTORY
 * Enumerates precise expectations, no random draws. Source code is never written.
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
if (process.argv.length !== 4) throw Error('Usage: node ensaio_aliquota.mjs model.ts OUTPUT_DIRECTORY');
const [src, out] = process.argv.slice(2);
const { BASE, P, NOMINAL, LIMITS, flow, integrate } = await import(pathToFileURL(resolve(src)));
const step=0.015, horizon=8, lambda=flow(NOMINAL)/P.V;
const plans=[200,275,350,405,NOMINAL.mw,515,610,750,950,1200];
const referenceShifts=[-.09,-.025,0,.06,.14];
const halfWidths=[.045,.15,.30,.40];
const halfAssayNoises=[.015,.06,.15];
const decisionSteps=[0,4,8,12,20];
const csv=(rows)=>[Object.keys(rows[0]).join(','),...rows.map(r=>Object.values(r).join(','))].join('\n')+'\n';
function hidden(d) {
  const x=[...BASE]; x[1]-=P.cp[2]*d/P.cp[1]; x[2]+=d;
  return x;
}
// Fixed assay: tray is withdrawn at k_s and analyzed after ell steps, no alteration of the vessel.
// Normalized readout is Y minus the common centre at sampling. Noise is additive uniform, no drift.
function oracleTable(widthNow, shift){
  return plans.map(flowRate=>{
    const C=[0,0], peaks=[BASE[4],BASE[4]];
    for (const [i, d] of [-widthNow,widthNow].entries()) {
      const u={...NOMINAL,mw:flowRate}; let x=hidden(d);
      for(let j=1;j<=horizon;j++){
        x=integrate(x,u,step,.00075);
        C[i]+=(x[2]-(BASE[2]+shift))**2/horizon;
        peaks[i]=Math.max(peaks[i],x[4]);
      }
      C[i]+=.00055*((flowRate-NOMINAL.mw)/400)**2;
    }
    return {flowRate,C,peak:Math.max(...peaks)};
  }).filter(a=>a.peak<=LIMITS.study);
}
function decisionRisk(arms,pMinus){
  const losses=arms.map(a=>pMinus*a.C[0]+(1-pMinus)*a.C[1]);
  const val=Math.min(...losses);return [val,arms[losses.indexOf(val)].flowRate];
}
function integrateBayes(arms,wDraw,noise){
  const ends=[-wDraw-noise,-wDraw+noise,wDraw-noise,wDraw+noise].sort((a,b)=>a-b);
  let risk=0,mass=0;
  for (let j=0;j+1<ends.length;j++){
    const y=(ends[j]+ends[j+1])/2;
    const qm=Number(Math.abs(y+wDraw)<noise)/(4*noise);
    const qp=Number(Math.abs(y-wDraw)<noise)/(4*noise);
    if(qm+qp===0) continue;
    const w=(ends[j+1]-ends[j])*(qm+qp);
    risk+=w*decisionRisk(arms,qm/(qm+qp))[0]; mass+=w;
  }
  if(Math.abs(mass-1)>1e-12) throw Error('Assay law failed normalization.');
  return risk;
}
let maxError=0;const results=[], stages=[];
for (const d0 of halfWidths) for (const k of decisionSteps) for (const shift of referenceShifts){
  const dk=d0*Math.exp(-lambda*k*step), arms=oracleTable(dk,shift);
  const [jm,um]=decisionRisk(arms,1), [jp,up]=decisionRisk(arms,0),[j0,u0]=decisionRisk(arms,.5);
  const jfull=(jm+jp)/2,tax=j0-jfull;
  if(tax< -1e-12) throw Error('Negative information risk');
  stages.push({d0,k,decision_h:k*step,delta_half_at_decision:dk,reference_shift:shift,feasible_plans:arms.length,optimal_minus:um,optimal_plus:up,optimal_prior:u0,fully_informed:jfull,thermal_only:j0,thermal_only_regret:tax});
  for (const noise of halfAssayNoises) for (const ks of Array.from(new Set([0,Math.floor(k/2),k]))) for (const ell of [0,4,12]){
    const ws=d0*Math.exp(-lambda*ks*step);const overlap=Math.max(0,1-ws/noise);
    const available=ks+ell<=k;
    const factor=available?overlap:1;
    const predicted=factor*tax;
    const exact=available?integrateBayes(arms,ws,noise)-jfull:tax;
    maxError=Math.max(maxError,Math.abs(predicted-exact));
    results.push({d0,k,reference_shift:shift,half_noise:noise,draw_step:ks,latency_steps:ell,available:Number(available),overlap_if_available:overlap,regret_without:tax,regret_with:predicted,avoided_regret:tax-predicted,posterior_MSE:factor*dk**2});
  }
}
// Verify the pair propagation and sensitivity to the numerical step for the entire designed grid.
let maxSpecies=0, maxCostDiscretization=0, maxThermal=0;
for(const d of [-.4,.4]) for(const u of plans){
 let xc=hidden(0), xt=hidden(d),xf=hidden(d);
 for(let j=1;j<=horizon;j++){
  xc=integrate(xc,{...NOMINAL,mw:u},step,.00075);
  xt=integrate(xt,{...NOMINAL,mw:u},step,.00075);
  xf=integrate(xf,{...NOMINAL,mw:u},step,.000375);
  maxSpecies=Math.max(maxSpecies,Math.abs((xt[2]-xc[2])-d*Math.exp(-lambda*j*step)));
  maxThermal=Math.max(maxThermal,Math.abs(xt[4]-xc[4]),Math.abs(xt[5]-xc[5]));
  for(const shift of referenceShifts){
   maxCostDiscretization=Math.max(maxCostDiscretization,Math.abs((xt[2]-BASE[2]-shift)**2-(xf[2]-BASE[2]-shift)**2));
  }
 }
}
if(maxError>1e-11 || maxSpecies>1e-8 || maxThermal>1e-8 || maxCostDiscretization>1e-8) throw Error('Numeric checks failed');
mkdirSync(out,{recursive:true});
writeFileSync(join(out,'aliquota_estagios.csv'),csv(stages));
writeFileSync(join(out,'aliquota_alternativas.csv'),csv(results));
writeFileSync(join(out,'aliquota_verificacao.json'),JSON.stringify({model_sha256:createHash('sha256').update(readFileSync(src)).digest('hex'),horizon_h:horizon*step,dilution_per_h:lambda,stage_cases:stages.length,positive_conflict_stages:stages.filter(s=>s.thermal_only_regret>1e-12).length,alternatives:results.length,max_error_exact_quadrature:maxError,max_thermal_K:maxThermal,max_product_vs_analytic:maxSpecies,max_one_step_squared_loss_fine_difference:maxCostDiscretization},null,2)+'\n');
