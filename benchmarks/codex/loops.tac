x = 20
y = 0
sum = 0
L0:
t1 = y < 3
IFZ t1 GOTO L1
sum = sum + x
y = y + 1
GOTO L0
L1:
PRINT sum
j = 0
for_sum = 0
L5:
t5 = j < 3
IFZ t5 GOTO L6
j = j + 1
for_sum = for_sum + 10
GOTO L5
L6:
i = 4
PRINT for_sum
t9 = sum > for_sum
IFZ t9 GOTO L7
final_val = sum - for_sum
GOTO L8
L7:
final_val = 0
L8:
PRINT final_val
