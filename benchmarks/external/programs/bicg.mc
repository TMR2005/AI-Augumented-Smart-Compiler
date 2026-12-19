// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt
int vA_0_0 = 3;
int vA_0_1 = 7;
int vA_1_0 = 6;
int vA_1_1 = 7;
int vs_0 = 4;
int vs_1 = 1;
int vq_0 = 2;
int vq_1 = 6;
int vp_0 = 1;
int vp_1 = 5;
int vr_0 = 3;
int vr_1 = 7;
int pass = 0;
while (pass < 2) {
    vs_0 = 0;
    vs_1 = 0;
    vq_0 = 0;
    vs_0 = (vs_0 + (vr_0 * vA_0_0));
    vq_0 = (vq_0 + (vA_0_0 * vp_0));
    vs_1 = (vs_1 + (vr_0 * vA_0_1));
    vq_0 = (vq_0 + (vA_0_1 * vp_1));
    vq_1 = 0;
    vs_0 = (vs_0 + (vr_1 * vA_1_0));
    vq_1 = (vq_1 + (vA_1_0 * vp_0));
    vs_1 = (vs_1 + (vr_1 * vA_1_1));
    vq_1 = (vq_1 + (vA_1_1 * vp_1));
    pass = pass + 1;
}
print(vs_0);
print(vs_1);
print(vq_0);
print(vq_1);
