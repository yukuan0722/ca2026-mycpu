// SPDX-License-Identifier: MIT
// quiz-arith: write the routines of Problem C of the quiz here, in RV32I
// assembly. The contracts are in quiz-arith.h; the checks in main.c say what each
// routine must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_mulu
    .type quiz_mulu, @function
quiz_mulu:
    addi t1, x0, 1
    li t2, 0

    # a0 = a * b modulo 2^32, a = a0, b = a1
mulu_check:
    andi t0, a0, 1
    bne t0, t1, loop
    add t2, a1, t2
loop:
    srli a0, a0, 1
    slli a1, a1, 1

    bne a0, x0, mulu_check

    addi a0,  t2, 0
    ret
    .size quiz_mulu, .-quiz_mulu

    .globl quiz_qmul15
    .type quiz_qmul15, @function

quiz_qmul15:                    # a0 = a * b in Q15, rounded, a tie away from zero
    xor t3, a0, a1
    srli t3, t3, 31         # t3 保存結果符號

    bge a0, x0, next
    sub a0, x0, a0          # a0 為負時才取負

next:
    bge a1, x0, qmul_start
    sub a1, x0, a1          # a1 為負時才取負

qmul_start:
    addi t1, x0, 1
    li t2, 0               # 累積乘積，只初始化一次

qmul_check:
    andi t0, a0, 1
    bne t0, t1, qmul_shift
    add t2, a1, t2

qmul_shift:
    srli a0, a0, 1
    slli a1, a1, 1
    bne a0, x0, qmul_check

    li t4, 16384
    add t2, t2, t4
    srli t2, t2, 15

    bne t3, x0, chn
    addi a0, t2, 0
    ret

chn:
    sub a0, x0, t2
    ret
    .size quiz_qmul15, .-quiz_qmul15

    .globl quiz_udivmod
    .type quiz_udivmod, @function

quiz_udivmod:                   # a0 = n / d, a1 = n % d (unsigned, d != 0)
    addi t0, a0, 0
    addi t1, a1, 0
    li t2, 0
    li t3, 0
    li t4, 32

udiv_loop:
    srli t5, t0, 31 # 取出最高 bit
    slli t0, t0, 1 # 準備下一個 bit

    slli t3, t3, 1
    or t3, t3, t5 # 將新 bit 放進餘數

    slli t2, t2, 1 # 商左移，最低 bit 預設為 0
    bltu t3, t1, udiv_next # 餘數小於除數，就略過減法
    sub t3, t3, t1   # 餘數減掉除數
    ori t2, t2, 1 # 本輪商 bit 設為 1

udiv_next:
    addi t4, t4, -1 # 完成一輪
    bne t4, x0, udiv_loop

    addi a0, t2, 0
    addi a1, t3, 0
    ret
    .size quiz_udivmod, .-quiz_udivmod

    .globl quiz_isqrt
    .type quiz_isqrt, @function

quiz_isqrt:                     # a0 = floor(sqrt(x)), a1 = x - a0 * a0
    addi t0, a0, 0
    li t1, 0
    li t2, 0
    li t3, 16

isqrt_loop:
    srli t4, t0, 30 # 取出最高兩個 bits，值為 0～3
    slli t0, t0, 2  # 準備下一組 bits

    slli t2, t2, 2 # 餘數乘以 4
    or t2, t2, t4 # 放入本輪的兩個 bits

    slli t5, t1, 2 # 計算 4s
    ori t5, t5, 1 # 得到試減值 4s + 1

    slli t1, t1, 1 # 平方根左移，本輪 bit 預設為 0

    bltu t2, t5, isqrt_next
    sub t2, t2,t5
    ori  t1, t1, 1

isqrt_next:
    addi t3, t3, -1
    bne t3, x0, isqrt_loop

    addi a0, t1, 0
    addi a1, t2, 0
    ret
    .size quiz_isqrt, .-quiz_isqrt

    .globl quiz_smin
    .type quiz_smin, @function

quiz_smin:                      # a0 = the smaller of a0 and a1 (signed)
    slt t0, a0, a1
    li t1, 1
    bne t0, x0, out_puta0
    addi a0, a1, 0
    ret
out_puta0:
    ret

    .size quiz_smin, .-quiz_smin

    .globl quiz_clz5
    .type quiz_clz5, @function

quiz_clz5:                      # a0 = the leading zeros of a0 (a0 != 0)
    li t1, 0                  # 前導零計數器，只初始化一次

clz_bit_loop:
    srli t0, a0, 31           # 取出目前最高 bit，結果為 0 或 1
    bne t0, x0, clz_done     # 最高 bit 是 1，結束計數

    addi t1, t1, 1            # 最高 bit 是 0，計數加 1
    slli a0, a0, 1            # 左移，讓下一個 bit 到最高位置
    j clz_bit_loop

clz_done:
    addi a0, t1, 0            # 將計數放入回傳暫存器
    ret
    .size quiz_clz5, .-quiz_clz5
