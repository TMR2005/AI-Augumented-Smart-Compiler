// Adapted PolyBench/C kernel. See ../upstream/LICENSE.txt
int vx1_0 = 2;
int vx1_1 = 6;
int vx2_0 = 3;
int vx2_1 = 7;
int vy_1_0 = 7;
int vy_1_1 = 4;
int vy_2_0 = 1;
int vy_2_1 = 5;
int vA_0_0 = 3;
int vA_0_1 = 7;
int vA_1_0 = 6;
int vA_1_1 = 7;
int pass = 0;
while (pass < 2) {
    vx1_0 = (vx1_0 + (vA_0_0 * vy_1_0));
    vx1_0 = (vx1_0 + (vA_0_1 * vy_1_1));
    vx1_1 = (vx1_1 + (vA_1_0 * vy_1_0));
    vx1_1 = (vx1_1 + (vA_1_1 * vy_1_1));
    vx2_0 = (vx2_0 + (vA_0_0 * vy_2_0));
    vx2_0 = (vx2_0 + (vA_1_0 * vy_2_1));
    vx2_1 = (vx2_1 + (vA_0_1 * vy_2_0));
    vx2_1 = (vx2_1 + (vA_1_1 * vy_2_1));
    pass = pass + 1;
}
print(vx1_0);
print(vx1_1);
print(vx2_0);
print(vx2_1);
