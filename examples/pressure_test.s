# COMPILER FINAL VERSION - GENERATED MIPS

.data
result: .word 0
j: .word 0
i: .word 0
h: .word 0
g: .word 0
f: .word 0
e: .word 0
d: .word 0
c: .word 0
b: .word 0
a: .word 0

.text
.globl main
main:
	li $t0, 1
	sw $t0, a
	li $t1, 2
	sw $t1, b
	li $t2, 3
	sw $t2, c
	li $t3, 4
	sw $t3, d
	li $t4, 5
	sw $t4, e
	li $t5, 6
	sw $t5, f
	li $t6, 7
	sw $t6, g
	li $t7, 8
	sw $t7, h
	li $t0, 9
	sw $t0, i
	li $t1, 10
	sw $t1, j
	lw $t2, a
	lw $t3, b
	add $t4, $t2, $t3
	lw $t5, c
	lw $t6, d
	add $t7, $t5, $t6
	mul $t2, $t4, $t7
	lw $t3, e
	lw $t4, f
	add $t5, $t3, $t4
	lw $t6, g
	lw $t7, h
	add $t0, $t6, $t7
	mul $t3, $t5, $t0
	add $t6, $t2, $t3
	lw $t7, i
	lw $t0, j
	add $t1, $t7, $t0
	add $t4, $t6, $t1
	sw $t4, result
	move $a0, $t4
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
