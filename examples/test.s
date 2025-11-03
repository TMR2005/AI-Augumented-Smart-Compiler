# AI-Assisted MIPS Generation

.data
result: .word 0
b: .word 0
a: .word 0

.text
.globl main
main:
	li $t0, 10
	sw $t0, a
	li $t0, 20
	li $t1, 5
	add $t1, $t0, $t1
	sw $t1, b
	lw $t2, a
	beqz $t2, L0
	lw $t2, b
	lw $t2, a
	add $t2, $t2, $t2
	sw $t2, result
	j L1
L0:
	li $t3, 0
	sw $t3, result
L1:
	lw $t3, result
	move $a0, $t3
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
