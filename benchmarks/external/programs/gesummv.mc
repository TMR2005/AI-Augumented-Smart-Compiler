// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt
int valpha = 2;
int vbeta = 3;
int vA_0_0 = 3;
int vA_0_1 = 7;
int vA_1_0 = 6;
int vA_1_1 = 7;
int vB_0_0 = 4;
int vB_0_1 = 1;
int vB_1_0 = 7;
int vB_1_1 = 1;
int vtmp_0 = 2;
int vtmp_1 = 6;
int vx_0 = 2;
int vx_1 = 6;
int vy_0 = 3;
int vy_1 = 7;
int pass = 0;
while (pass < 2) {
    vtmp_0 = 0;
    vy_0 = 0;
    vtmp_0 = ((vA_0_0 * vx_0) + vtmp_0);
    vy_0 = ((vB_0_0 * vx_0) + vy_0);
    vtmp_0 = ((vA_0_1 * vx_1) + vtmp_0);
    vy_0 = ((vB_0_1 * vx_1) + vy_0);
    vy_0 = ((valpha * vtmp_0) + (vbeta * vy_0));
    vtmp_1 = 0;
    vy_1 = 0;
    vtmp_1 = ((vA_1_0 * vx_0) + vtmp_1);
    vy_1 = ((vB_1_0 * vx_0) + vy_1);
    vtmp_1 = ((vA_1_1 * vx_1) + vtmp_1);
    vy_1 = ((vB_1_1 * vx_1) + vy_1);
    vy_1 = ((valpha * vtmp_1) + (vbeta * vy_1));
    pass = pass + 1;
}
print(vy_0);
print(vy_1);
