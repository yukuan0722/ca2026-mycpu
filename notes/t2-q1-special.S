// SPDX-License-Identifier: MIT
    .section .text.start, "ax"
    .globl _start
    .type _start, @function
    .option norelax

_start:
    li a0, 13
    li a1, 0
    divu a2, a0, a1
    remu a3, a0, a1

    li a0, 0x80000000
    li a1, -1
    div a2, a0, a1
    rem a3, a0, a1

    li t0, 0x10001000
    sw x0, 0(t0)

stop:
    j stop

    .size _start, .-_start
