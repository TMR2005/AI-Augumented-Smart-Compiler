# COMPILER FINAL VERSION - GENERATED MIPS

.data
result: .word 0
b: .word 0
a: .word 0

.text
.globl main
main:
	li $t0, 10
	sw $t0, a
	li $t1, 10
	li $t2, 2
	mul $t3, $t1, $t2
	li $t5, 5
	add $t6, $t3, $t5
	sw $t6, b
	lw $t0, a
	beqz $t0, L0
	lw $t1, b
	lw $t2, a
	add $t3, $t1, $t2
	sw $t3, result
	j L1
L0:
	li $t5, 0
	sw $t5, result
L1:
	lw $t6, result
	move $a0, $t6
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
