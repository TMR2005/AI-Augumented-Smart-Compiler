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
	li $t2, 205
	sw $t2, result
	li $t3, 205
	move $a0, $t3
	li $v0, 1
	syscall
	li $a0, 10
	li $v0, 11
	syscall

	# Exit program
	li $v0, 10
	syscall
