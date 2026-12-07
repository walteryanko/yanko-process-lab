import { BASE, P, NOMINAL, LIMITS, flow, integrate } from './modelo/model.ts';
const dt = 0.015, inner = 0.003, horizon = 8, steps = 26;
const plans = [200, 275, 350, 405, NOMINAL.mw, 515, 610, 750, 950, 1200];
const washout = Math.exp(-flow(NOMINAL) / P.V * dt);
function perturb(center, d) {
  const result = [...center];
  result[1] -= P.cp[2] / P.cp[1] * d;
  result[2] += d;
  return result;
}
function rand(seed) {
  let a = seed >>> 0;
  return () => { a = (Math.imul(a,1664525) + 1013904223) >>> 0; return (a + 0.5) / 4294967296; };
}
function quantile(arr, q) {
  const s=[...arr].sort((a,b)=>a-b); const i=(s.length-1)*q, l=Math.floor(i);
  return s[l]+(s[Math.ceil(i)]-s[l])*(i-l);
}
function normal(r) { return Math.sqrt(-2*Math.log(r()))*Math.cos(2*Math.PI*r()); }
function atTarget(k, s) { return BASE[2] + (k<14 ? s : -0.4*s); }
// Decomposition in [1,d,d^2]. Constraints and valve penalties depend only on the common path.
function landscape(center, width, k, shift, previous, available = plans) {
  const costs = available.map(u => {
    let x=center, b=0, c=0, a=0, g=1, over=0;
    for(let j=1;j<=horizon;j++) {
      x=integrate(x,{...NOMINAL,mw:u},dt,inner); g*=washout;
      const err=x[2]-atTarget(k+j,shift);
      a+=g*g; b+=2*err*g; c+=err*err;
      over=Math.max(over,x[4]-LIMITS.study);
    }
    return {u, a:a/horizon, b:b/horizon, c:c/horizon+0.00055*((u-previous)/400)**2, over:Math.max(0,over)};
  });
  const minOver=Math.min(...costs.map(v=>v.over));
  const feasible=costs.filter(v=>v.over<=minOver+1e-9);
  const cost=(v,d)=>v.a*d*d+v.b*d+v.c;
  const oracle=[-width,width].map(d=>Math.min(...feasible.map(v=>cost(v,d))));
  const regrets=feasible.map(v=>Math.max(...[-width,width].map((d,i)=>cost(v,d)-oracle[i])));
  const compact=feasible[regrets.indexOf(Math.min(...regrets))];
  const central=feasible.reduce((a,b)=>a.c<=b.c?a:b);
  return {compact:compact.u,central:central.u,ambiguity:Math.min(...regrets),infeasible:minOver>1e-9,costs,feasible};
}

export {dt,inner,horizon,steps,plans,washout,perturb,rand,normal,quantile,atTarget,landscape};
