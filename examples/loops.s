# COMPILER FINAL VERSION - GENERATED MIPS

.data
final_val: .word 0
j: .word 0
i: .word 0
for_sum: .word 0
sum: .word 0
y: .word 0
x: .word 0

.text
.globl main
main:
	li $t0, 20
	sw $t0, x
	li $t1, 0
	sw $t1, y
	li $t2, 0
	sw $t2, sum
L0:
	lw $t3, y
	li $t4, 3
	slt $t5, $t3, $t4
	beqz $t5, L1
	lw $t7, sum
	lw $t0, x
	add $t1, $t7, $t0
	sw $t1, sum
	lw $t3, y
	li $t4, 1
	add $t5, $t3, $t4
	sw $t5, y
	j L0
L1:
	lw $t7, sum
	move $a0, $t7
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall
	li $t0, 0
	sw $t0, for_sum
	li $t1, 0
	sw $t1, i
L2:
	lw $t2, i
	li $t3, 4
	slt $t4, $t2, $t3
	beqz $t4, L4
L5:
	lw $t6, j
	li $t7, 3
	slt $t0, $t6, $t7
	beqz $t0, L6
	lw $t2, j
	li $t3, 1
	add $t4, $t2, $t3
	sw $t4, j
	lw $t6, for_sum
	li $t7, 10
	add $t0, $t6, $t7
	sw $t0, for_sum
	j L5
L6:
L3:
	lw $t2, i
	li $t3, 1
	add $t4, $t2, $t3
	sw $t4, i
	j L2
L4:
	lw $t6, for_sum
	move $a0, $t6
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall
	lw $t7, sum
	lw $t0, for_sum
	sgt $t1, $t7, $t0
	beqz $t1, L7
	lw $t3, sum
	lw $t4, for_sum
	sub $t5, $t3, $t4
	sw $t5, final_val
	j L8
L7:
	li $t7, 0
	sw $t7, final_val
L8:
	lw $t0, final_val
	move $a0, $t0
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
