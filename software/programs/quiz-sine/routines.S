// SPDX-License-Identifier: MIT
// quiz-sine: write the routines of Problem D of the quiz here, in RV32I
// assembly. The contracts are in quiz-sine.h; the checks in main.c say what each
// routine must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// The harness gives no table: the coefficients A, B and C of quiz_sinq are yours
// to derive and to place (quiz-sine.h says how), and so is Q = 1024.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_f32_to_bf16
    .type quiz_f32_to_bf16, @function
quiz_f32_to_bf16:               # a0 = the BF16 pattern of the binary32 pattern a0 (no NaN)
    srli t0, a0, 16 # 取出準備保留的高 16 bits
    andi t0, t0, 1 # 取得保留部分的最低 bit

    li t1, 0x7fff
    add t1, t1, t0 # 捨入補償 = 0x7fff + 最低 bit
    add a0, a0, t1             # 加入補償，必要時向高 16 bits 進位

    srli a0, a0, 16            # 取出 BF16，回傳值的高 16 bits 為 0
    ret
    .size quiz_f32_to_bf16, .-quiz_f32_to_bf16

    .globl quiz_fold
    .type quiz_fold, @function
quiz_fold:                      # a0 = r (0 to Q), a1 = 1 when the sine of the angle a0 is negative
    # 先看正負
    srli a1, a0, 11
    andi a1, a1, 1
    #只保留低的角度 p = 角度 % 2048
    andi a0, a0, 2047

    # 在 180 度內用公式
    li t0, 1024
    bgeu t0, a0, fold_next # 若 1024 >= a0 就結束

    li t1, 2048
    sub a0, t1, a0

fold_next:
    ret

    .size quiz_fold, .-quiz_fold

    .globl quiz_mulq15
    .type quiz_mulq15, @function
quiz_mulq15:                    # a0 = (a0 * a1) >> 15, unsigned, the product below 2^32
    li t1, 1
    li t2, 0 # 累積

mulq15_check:
    andi t0, a0, 1
    bne t0, t1, mulq15_shift
    add t2, a1, t2

mulq15_shift:
    srli a0, a0, 1
    slli a1, a1, 1
    bne a0, x0, mulq15_check

    srli a0, t2, 15
    ret
    .size quiz_mulq15, .-quiz_mulq15

    .globl quiz_sinq
    .type quiz_sinq, @function
quiz_sinq:                      # a0 = P(x / Q) in Q15, x = a0 from 0 to Q
    addi sp, sp, -16
    sw ra, 12(sp)
    sw s0, 8(sp)
    sw s1, 4(sp)

    slli s0, a0, 5

    # 去做多項式
    # u2 使用 mulq15
    addi a0, s0, 0
    addi a1, s0, 0
    call quiz_mulq15
    addi s1, a0, 0

    # t = B - mulq15(C, u2)
    li a0, 2269
    addi a1, s1, 0
    call quiz_mulq15

    li t0, 20922
    sub a1, t0, a0

    addi a0, s1, 0
    call quiz_mulq15

    li t0, 51421
    sub a1, t0, a0

    addi a0, s0, 0
    call quiz_mulq15

    lw s1, 4(sp)
    lw s0, 8(sp)
    lw ra, 12(sp)
    addi sp, sp, 16

    ret
    .size quiz_sinq, .-quiz_sinq
