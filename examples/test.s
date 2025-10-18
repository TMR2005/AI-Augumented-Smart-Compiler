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
	li $t1, 20
	li $t3, 5
	add $t4, $t1, $t3
	sw $t4, b
	lw $t6, a
	beqz $t6, L0
	lw $t7, b
	lw $t0, a
	add $t1, $t7, $t0
	sw $t1, result
	j L1
L0:
	li $t3, 0
	sw $t3, result
L1:
	lw $t4, result
	move $a0, $t4
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
