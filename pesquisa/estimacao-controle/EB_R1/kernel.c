/* RK4 of the R1 ProcessLab model; units and coefficient definitions in model.py. */
#include <math.h>
#include <string.h>
static const double rho[3] = {7.63446,10.8803,10.9014};
static const double cp[3] = {236.32,265.80,273.50};
static const double rec[4] = {.001198,10.8982,.002015,0};
static double tnom;
void eb_initialize(double temp) { tnom = temp; }

static void rhs(const double *x, const double *u, int law, const double *kin, double *out) {
    double inv_rt = 1.0 / (1.987 * (x[4]+273.15));
    double r1 = 3600*1.528e6*kin[0]*exp(-17000*inv_rt)*x[0]*x[1];
    double r2 = 3600*2.778e7*kin[1]*exp(-20000*inv_rt)*x[0]*x[2];
    double r3 = 3600*1000*kin[2]*exp(-15000*inv_rt)*x[1]*x[3];
    double F = u[0]+u[1]+u[2];
    for(int i=0;i<4;i++) out[i] = (u[2]*rec[i] - F*x[i])/200.0;
    out[0] += u[0]*rho[0]/200.0-r1-r2;
    out[1] += u[1]*rho[1]/200.0-r1-r3;
    out[2] += r1-r2+2*r3;
    out[3] += r2-r3;
    double q = u[3]*(law ? fmax(0,(x[4]-140.85)/(tnom-140.85)):1);
    double heat = -F*8.09685*73.56*x[4]+200*(r1*27150+r2*26950+r3*205.5)-q;
    for(int i=0;i<3;i++) heat += u[i]*rho[i]*cp[i]*u[i+4];
    out[4] = heat/(200*8.09685*73.56);
}
void eb_step(const double *x, const double *u, int law, const double *kin, int n, double *out) {
    double a[5], b[5], c[5], d[5], tmp[5], h=.025/n;
    memcpy(out,x,5*sizeof(double));
    for(int j=0;j<n;j++){
        rhs(out,u,law,kin,a);
        for(int i=0;i<5;i++)tmp[i]=out[i]+h*a[i]/2;
        rhs(tmp,u,law,kin,b);
        for(int i=0;i<5;i++)tmp[i]=out[i]+h*b[i]/2;
        rhs(tmp,u,law,kin,c);
        for(int i=0;i<5;i++)tmp[i]=out[i]+h*c[i];
        rhs(tmp,u,law,kin,d);
        for(int i=0;i<5;i++)out[i]+=h*(a[i]+2*b[i]+2*c[i]+d[i])/6;
    }
}
void eb_forecast(const double *x,const double *u,int law,double *forecast,double *F){
    const double kin[3]={1,1,1};
    eb_step(x,u,law,kin,8,forecast);
    for(int k=0;k<5;k++){
        double xp[5], fp[5];
        memcpy(xp,x,5*sizeof(double));
        double eps=1e-6*fmax(1.,fabs(x[k]));
        xp[k]+=eps;
        eb_step(xp,u,law,kin,8,fp);
        for(int row=0;row<5;row++)F[5*row+k]=(fp[row]-forecast[row])/eps;
    }
}
void eb_costs(const double *x,const double *u,int law,int horizon,const double *actions,int count,
              double prev,double ref,double *cost) {
    const double kin[3]={1,1,1};
    for(int j=0;j<count;j++){
        double xp[5], xn[5], command[7];memcpy(xp,x,5*sizeof(double));memcpy(command,u,7*sizeof(double));
        command[0]=82.59918*actions[j];
        double du=(actions[j]-prev)/.12;
        cost[j]=.02*du*du;
        for(int i=0;i<horizon;i++){
            eb_step(xp,command,law,kin,8,xn);
            double f=xn[2]/(xn[0]+xn[1]+xn[2]+xn[3]);
            if(!isfinite(f)||!isfinite(xn[4])||xn[4]>220||xn[4]<0){ cost[j]+=1.e6;break; }
            double e=(f-ref)/.02;
            cost[j]+=e*e;
            memcpy(xp,xn,5*sizeof(double));
        }
    }
}
/* First-order map from unobserved input noise to one-step state deviations. */
void eb_input_factor(const double *x,const double *u,int law,const double *forecast,double *G) {
    const double kin[3]={1,1,1};
    for(int j=0;j<7;j++){
        double up[7], fp[5];memcpy(up,u,7*sizeof(double));
        double eps=1e-5*fmax(1.,fabs(u[j]));up[j]+=eps;
        double sd=j<4?.01*fabs(u[j]):.2;
        eb_step(x,up,law,kin,8,fp);
        for(int i=0;i<5;i++)G[i*7+j]=sd*(fp[i]-forecast[i])/eps;
    }
}
