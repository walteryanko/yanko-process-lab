// Scalar constant-move NMPC on the isothermal Van de Vusse reactor.
#include <algorithm>
#include <cmath>
#include <limits>

constexpr int intervals = 20;
constexpr int horizon = 30;
constexpr double dt = 0.002;

extern "C" double optimize(double a0, double b0, double feed, double offset,
                           double ref, double previous, double path_weight,
                           double move_weight) {
    auto cost = [&](double u) {
        double a = a0, b = b0, path = 0;
        const double c = 1 + dt*(50+u), den = 1 + dt*(100+u);
        for (int i=0; i<horizon; ++i) {
            const double rhs = a + dt*u*feed;
            a = 2*rhs/(c + std::sqrt(c*c + 4*dt*10*rhs));
            b = (b + dt*50*a)/den;
            path += std::abs(b + offset - ref);
        }
        return std::abs(b + offset - ref) + path_weight*path/horizon
               + move_weight*std::abs(u - previous)/200.;
    };
    double best_u = previous, best_cost = cost(previous);
    auto offer = [&](double u) {
        const double val = cost(u);
        if (val < best_cost - 2.e-7 ||
            (std::abs(val-best_cost)<=2.e-7 && std::abs(u-previous)<std::abs(best_u-previous))) {
            best_u=u; best_cost=val;
        }
    };
    double values[intervals+1];
    for(int i=0;i<=intervals;i++) {
        double u=200.*i/intervals;
        values[i]=cost(u);
        offer(u);
    }
    // Include the end intervals: a root near the bound can be cheaper than the endpoint.
    for(int i=0;i<=intervals;i++) {
        if ((i>0 && values[i]>values[i-1]) || (i<intervals && values[i]>values[i+1])) continue;
        double left=200.*std::max(0,i-1)/intervals, right=200.*std::min(intervals,i+1)/intervals;
        constexpr double phi=.6180339887498949;
        double x1=right-phi*(right-left), x2=left+phi*(right-left);
        double f1=cost(x1), f2=cost(x2);
        for(int j=0;j<28;j++) {
            if(f1<f2) {right=x2; x2=x1; f2=f1; x1=right-phi*(right-left); f1=cost(x1);}
            else {left=x1; x1=x2; f1=f2; x2=left+phi*(right-left); f2=cost(x2);}
        }
        offer(x1); offer(x2);
    }
    return best_u;
}
