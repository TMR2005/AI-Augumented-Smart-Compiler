// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt
int valpha = 2;
int vbeta = 3;
int vC_0_0 = 5;
int vC_0_1 = 2;
int vC_1_0 = 1;
int vC_1_1 = 2;
int vA_0_0 = 3;
int vA_0_1 = 7;
int vA_1_0 = 6;
int vA_1_1 = 7;
int vB_0_0 = 4;
int vB_0_1 = 1;
int vB_1_0 = 7;
int vB_1_1 = 1;
int vtemp2 = 0;
int pass = 0;
while (pass < 2) {
    vtemp2 = 0;
    vC_0_0 = (((vbeta * vC_0_0) + ((valpha * vB_0_0) * vA_0_0)) + (valpha * vtemp2));
    vtemp2 = 0;
    vC_0_1 = (((vbeta * vC_0_1) + ((valpha * vB_0_1) * vA_0_0)) + (valpha * vtemp2));
    vtemp2 = 0;
    vC_0_0 = vC_0_0 + ((valpha * vB_1_0) * vA_1_0);
    vtemp2 = vtemp2 + (vB_0_0 * vA_1_0);
    vC_1_0 = (((vbeta * vC_1_0) + ((valpha * vB_1_0) * vA_1_1)) + (valpha * vtemp2));
    vtemp2 = 0;
    vC_0_1 = vC_0_1 + ((valpha * vB_1_1) * vA_1_0);
    vtemp2 = vtemp2 + (vB_0_1 * vA_1_0);
    vC_1_1 = (((vbeta * vC_1_1) + ((valpha * vB_1_1) * vA_1_1)) + (valpha * vtemp2));
    pass = pass + 1;
}
print(vC_0_0);
print(vC_0_1);
print(vC_1_0);
print(vC_1_1);
