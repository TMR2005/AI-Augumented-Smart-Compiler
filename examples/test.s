# COMPILER FINAL VERSION - GENERATED MIPS

.data
result: .word 0
b: .word 0
a: .word 0

.text
.globl main
main:
	li $t0, 5
	sw $t0, a
	li $t1, 5
	sw $t1, b
	li $t2, 0
	beqz $t2, L0
	li $t3, 100
	sw $t3, b
	j L1
L0:
L1:
	lw $t4, b
	li $t5, 10
	add $t6, $t4, $t5
	sw $t6, result
	move $a0, $t6
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
