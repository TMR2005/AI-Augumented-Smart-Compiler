v1 = 1
v2 = 2
v3 = 3
v4 = 4
v5 = 5
v6 = 6
v7 = 7
v8 = 8
v9 = 9
y = 0
L0:
t0 = y < 2
IFZ t0 GOTO L1
v1 = v1 + 1
v2 = v2 + v1
v3 = v3 + v2
v4 = v4 + v3
v5 = v5 + v4
v6 = v6 + v5
v7 = v7 + v6
v8 = v8 + v7
v9 = v9 + v8
y = y + 1
GOTO L0
L1:
r1 = v1 + v2
r5 = v9 + v1
final_sum = r1 + r5
r6 = v2 + v3
final_sum = final_sum + r6
r2 = v3 + v4
final_sum = final_sum + r2
r7 = v4 + v5
final_sum = final_sum + r7
r3 = v5 + v6
final_sum = final_sum + r3
r8 = v6 + v7
final_sum = final_sum + r8
r4 = v7 + v8
final_sum = final_sum + r4
r9 = v8 + v9
final_sum = final_sum + r9
PRINT final_sum
