// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt
int valpha = 2;
int vA_0_0 = 3;
int vA_0_1 = 7;
int vA_1_0 = 6;
int vA_1_1 = 7;
int vB_0_0 = 4;
int vB_0_1 = 1;
int vB_1_0 = 7;
int vB_1_1 = 1;
int pass = 0;
while (pass < 2) {
    vB_0_0 = vB_0_0 + (vA_1_0 * vB_1_0);
    vB_0_0 = (valpha * vB_0_0);
    vB_0_1 = vB_0_1 + (vA_1_0 * vB_1_1);
    vB_0_1 = (valpha * vB_0_1);
    vB_1_0 = (valpha * vB_1_0);
    vB_1_1 = (valpha * vB_1_1);
    pass = pass + 1;
}
print(vB_0_0);
print(vB_0_1);
print(vB_1_0);
print(vB_1_1);
