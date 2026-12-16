// SPDX-License-Identifier: MIT

    .section .text.start, "ax"
    .globl _start
    .type _start, @function
    .option norelax

_start:
    li s0, 0x10000000          # UART TXDATA
    la s1, message
    li s2, 16

uart_send_loop:
    lbu t0, 0(s1)
    sw t0, 0(s0)              # Write without polling STATUS
    addi s1, s1, 1
    addi s2, s2, -1
    bne s2, x0, uart_send_loop

    li t1, 0x10001000          # SimCtrl EXIT
    sw x0, 0(t1)              # Exit with code 0

uart_stop:
    j uart_stop

    .size _start, .-_start

    .section .rodata
message:
    .ascii "UART FIFO test!\n"