# COMPILER FINAL VERSION - GENERATED MIPS

.data
final_sum: .word 0
r9: .word 0
r8: .word 0
r7: .word 0
r6: .word 0
r5: .word 0
r4: .word 0
r3: .word 0
r2: .word 0
r1: .word 0
GOTO L0: .word 0
y: .word 0
v9: .word 0
v8: .word 0
v7: .word 0
v6: .word 0
v5: .word 0
v4: .word 0
v3: .word 0
v2: .word 0
v1: .word 0

.text
.globl main
main:
	li $t0, 1
	sw $t0, v1
	li $t1, 2
	sw $t1, v2
	li $t2, 3
	sw $t2, v3
	li $t3, 4
	sw $t3, v4
	li $t4, 5
	sw $t4, v5
	li $t5, 6
	sw $t5, v6
	li $t6, 7
	sw $t6, v7
	li $t7, 8
	sw $t7, v8
	li $t0, 9
	sw $t0, v9
	li $t1, 0
	sw $t1, y
L0:
	lw $t2, y
	li $t3, 2
	slt $t4, $t2, $t3
	beqz $t4, L1
	lw $t6, v1
	li $t7, 1
	add $t0, $t6, $t7
	sw $t0, v1
	lw $t2, v2
	lw $t3, v1
	add $t4, $t2, $t3
	sw $t4, v2
	lw $t6, v3
	lw $t7, v2
	add $t0, $t6, $t7
	sw $t0, v3
	lw $t2, v4
	lw $t3, v3
	add $t4, $t2, $t3
	sw $t4, v4
	lw $t6, v5
	lw $t7, v4
	add $t0, $t6, $t7
	sw $t0, v5
	lw $t2, v6
	lw $t3, v5
	add $t4, $t2, $t3
	sw $t4, v6
	lw $t6, v7
	lw $t7, v6
	add $t0, $t6, $t7
	sw $t0, v7
	lw $t2, v8
	lw $t3, v7
	add $t4, $t2, $t3
	sw $t4, v8
	lw $t6, v9
	lw $t7, v8
	add $t0, $t6, $t7
	sw $t0, v9
	lw $t2, y
	li $t3, 1
	add $t4, $t2, $t3
	sw $t4, y
GOTO L0:
L1:
	lw $t6, v1
	lw $t7, v2
	add $t0, $t6, $t7
	sw $t0, r1
	lw $t2, v3
	lw $t3, v4
	add $t4, $t2, $t3
	sw $t4, r2
	add $t0, $t0, $t4
	lw $t1, v5
	lw $t2, v6
	add $t3, $t1, $t2
	sw $t3, r3
	add $t7, $t0, $t3
	lw $t0, v7
	lw $t1, v8
	add $t2, $t0, $t1
	sw $t2, r4
	add $t6, $t7, $t2
	lw $t7, v9
	lw $t0, v1
	add $t1, $t7, $t0
	sw $t1, r5
	add $t5, $t6, $t1
	lw $t6, v2
	lw $t7, v3
	add $t0, $t6, $t7
	sw $t0, r6
	add $t4, $t5, $t0
	lw $t5, v4
	lw $t6, v5
	add $t7, $t5, $t6
	sw $t7, r7
	add $t3, $t4, $t7
	lw $t4, v6
	lw $t5, v7
	add $t6, $t4, $t5
	sw $t6, r8
	add $t2, $t3, $t6
	lw $t3, v8
	lw $t4, v9
	add $t5, $t3, $t4
	sw $t5, r9
	add $t1, $t2, $t5
	sw $t1, final_sum
	move $a0, $t1
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
