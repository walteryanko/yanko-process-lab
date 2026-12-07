/* Exact covariance transport for a PG Euler substep. F, P and outputs are
   n contiguous row-major 6-by-6 matrices. No BLAS or working allocation. */
#include <stddef.h>

enum { N = 6 };
typedef double mat6[N][N];

void dense(size_t count, const mat6 *jac, const mat6 *cov, mat6 *out) {
    for (size_t sample = 0; sample < count; ++sample) {
        const double (*f)[N] = jac[sample];
        const double (*p)[N] = cov[sample];
        double (*q)[N] = out[sample];
        mat6 a;
        for (int i = 0; i < N; ++i) {
            for (int j = 0; j < N; ++j) {
                double v = 0;
                for (int k = 0; k < N; ++k)
                    v += f[i][k] * p[k][j];
                a[i][j] = v;
            }
        }
        for (int i = 0; i < N; ++i) {
            for (int j = i; j < N; ++j) {
                double v = 0;
                for (int k = 0; k < N; ++k)
                    v += a[i][k] * f[j][k];
                q[i][j] = q[j][i] = v;
            }
        }
    }
}

static inline void apply_transposed_rows(
        const double f[N][N], const double p[N][N], double a[N][N]) {
    double dilution = f[3][3], d_rate_ca = -f[1][0], d_rate_t = -f[1][4];
    for (int i = 0; i < N; ++i) {
        const double *row = p[i];
        double reaction = d_rate_ca * row[0] + d_rate_t * row[4];
        a[i][0] = dilution * row[0] - reaction;
        a[i][1] = dilution * row[1] - reaction;
        a[i][2] = dilution * row[2] + reaction;
        a[i][3] = dilution * row[3];
        a[i][4] = f[4][0] * row[0] + f[4][1] * row[1]
                + f[4][2] * row[2] + f[4][3] * row[3] + f[4][4] * row[4];
        a[i][5] = f[5][4] * row[4] + f[5][5] * row[5];
    }
}

static inline void apply_sparse_rows(
        const double f[N][N], const double p[N][N], double a[N][N]) {
    /* Same structural zeros, treating every nonzero as independent. */
    for (int i = 0; i < N; ++i) {
        const double *r = p[i];
        a[i][0] = f[0][0]*r[0] + f[0][4]*r[4];
        a[i][1] = f[1][0]*r[0] + f[1][1]*r[1] + f[1][4]*r[4];
        a[i][2] = f[2][0]*r[0] + f[2][2]*r[2] + f[2][4]*r[4];
        a[i][3] = f[3][3]*r[3];
        a[i][4] = f[4][0]*r[0] + f[4][1]*r[1] + f[4][2]*r[2]
                  + f[4][3]*r[3] + f[4][4]*r[4];
        a[i][5] = f[5][4]*r[4] + f[5][5]*r[5];
    }
}

#define DEFINE_PRODUCT(name, rows) \
void name(size_t count, const mat6 *jac, const mat6 *cov, mat6 *out) { \
    for (size_t sample = 0; sample < count; ++sample) { \
        mat6 temp, transposed; \
        rows(jac[sample], cov[sample], temp); \
        for (int i = 0; i < N; ++i) \
            for (int j = 0; j < N; ++j) \
                transposed[i][j] = temp[j][i]; \
        rows(jac[sample], transposed, out[sample]); \
        for (int j = 0; j < N; ++j) \
            for (int i = 0; i < j; ++i) \
                out[sample][j][i] = out[sample][i][j]; \
    } \
}

DEFINE_PRODUCT(sparse, apply_sparse_rows)
DEFINE_PRODUCT(restricted, apply_transposed_rows)
