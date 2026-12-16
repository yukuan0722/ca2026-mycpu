// SPDX-License-Identifier: MIT
// quiz-nn: write the routines of Problem E of the quiz here, in RV32I assembly.
// The contracts are in quiz-nn.h; the checks in main.c say what each routine
// must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// quiz_states (the array of states) is defined by main.c: use
// lui/addi with %hi(quiz_states) and %lo(quiz_states). The tables of the network
// come in through the pointer in a1 of quiz_net.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_rank
    .type quiz_rank, @function
quiz_rank:                      # a0 = p * 1197 + o, p = a0, o = a1
    # 要湊出 1197*p
    slli t0, a0, 3
    add t0, a0, t0 # t0 = 9p

    slli t1, t0, 5 # t1 = 9p × 32 = 288p
    add t1, t1, t0 # t1 = 288p + 9p = 297p

    slli t1, t1, 2 # t1 = 297p × 4 = 1188p
    add t1, t1, t0 # t1 = 1188p + 9p = 1197p

    add a0, t1, a1
    ret
    .size quiz_rank, .-quiz_rank

    .globl quiz_slot
    .type quiz_slot, @function
quiz_slot:                      # a0 = quiz_states + 130 * i, i = a0
    slli t0, a0, 7
    slli t1, a0, 1
    add t0, t0, t1

    lui t1, %hi(quiz_states) # 20 最高 bits 放進 bits 31~12
    addi t1, t1, %lo(quiz_states) # 12 最低 bits

    add a0, t1, t0

    ret
    .size quiz_slot, .-quiz_slot

    .globl quiz_state_copy
    .type quiz_state_copy, @function

quiz_state_copy:                # element dst = element src, dst = a0, src = a1 (even)
    # t2 是陣列起始位址
    lui t2, %hi(quiz_states)
    addi t2, t2, %lo(quiz_states)

    # t0 是目的地位址
    slli t0, a0, 7
    slli t3, a0, 1
    add t0, t0, t3

    add t0, t2, t0

    # t1 是來源位址
    slli t1, a1, 7
    slli t3, a1, 1
    add t1, t1, t3

    add t1, t2, t1

    # 前 128 bytes 複製完成時，來源指標會到這個位置
    addi t3, t1, 128

state_copy_loop:
    lw t4, 0(t1) # 從來源讀取 4 bytes
    sw t4, 0(t0) # 寫入目的地

    addi t1, t1, 4
    addi t0, t0, 4
    bne t1, t3, state_copy_loop

    # 複製最後的 2 bytes
    lhu t4, 0(t1)
    sh t4, 0(t0)

    ret

    .size quiz_state_copy, .-quiz_state_copy

    .globl quiz_mul16
    .type quiz_mul16, @function
quiz_mul16:                     # a0 = a * b, a = a0, b = a1 from -4096 to 4096
    bge a1, x0, mul16_start

    sub a1, x0, a1
    sub a0, x0, a0

mul16_start:
    li t1, 1
    li t2, 0 # 累加

mul16_check:
    andi t0, a1, 1
    bne t0, t1, mul16_shift
    add t2, t2, a0

mul16_shift:
    srli a1, a1, 1
    slli a0, a0, 1
    bne a1, x0, mul16_check

    addi a0, t2, 0

    ret
    .size quiz_mul16, .-quiz_mul16

    .globl quiz_net
    .type quiz_net, @function

quiz_net:                       # a0 = the sine of u in Q4.12, u = a0, tables at a1
    # 保存返回位置與 s 暫存器
    addi sp, sp, -32
    sw ra, 28(sp)
    sw s0, 24(sp)
    sw s1, 20(sp)
    sw s2, 16(sp)
    sw s3, 12(sp)
    sw s4, 8(sp)

    addi s0, a0, 0 # s0 = 輸入 u
    addi s1, a1, 0 # s1 = 參數起始位址
    li s2, 0 # s2 = 2 × j

    lh s3, 48(s1)  # 讀取 B2
    slli s3, s3, 12 # acc = B2 × 4096

net_loop:
    # z = ((W[j] × u) >> 12) + B[j]
    add t0, s1, s2
    lh a0, 0(t0) # a0 = W[j]
    addi a1, s0, 0 # a1 = u
    call quiz_mul16

    srai a0, a0, 12
    add t0, s1, s2
    lh t1, 16(t0) # t1 = B[j]
    add t2, a0, t1 # t2 = z

    # t = z + 16384，限制在 0～32767
    li t0, 16384
    add t2, t2, t0

    blt t2, x0, net_zero

    li t0, 32767
    bge t0, t2, net_clamped
    addi t2, t0, 0 # 超過上限，改成 32767
    j net_clamped

net_zero:
    li t2, 0 # 低於下限，改成 0

net_clamped:
    # i = t >> 10，f = t & 1023
    srli t0, t2, 10
    andi t1, t2, 1023

    # 取得 TAB[i] 和 TAB[i + 1]
    slli t0, t0, 1 # 表格索引轉成 byte 位移
    add t0, s1, t0
    lh s4, 50(t0) # s4 保存 TAB[i]
    lh a0, 52(t0) # a0 = TAB[i + 1]

    # 計算 (TAB[i + 1] - TAB[i]) × f
    sub a0, a0, s4
    addi a1, t1, 0
    call quiz_mul16

    # h = TAB[i] + (乘積 >> 10)
    srai a0, a0, 10
    add a1, s4, a0 # a1 = h

    # acc += V[j] × h
    add t0, s1, s2
    lh a0, 32(t0) # a0 = V[j]
    call quiz_mul16
    add s3, s3, a0

    # 前往下一個節點
    addi s2, s2, 2
    li t0, 16
    bne s2, t0, net_loop

    srai a0, s3, 12 # 回傳 acc >> 12

    # 還原暫存器與堆疊
    lw s4, 8(sp)
    lw s3, 12(sp)
    lw s2, 16(sp)
    lw s1, 20(sp)
    lw s0, 24(sp)
    lw ra, 28(sp)
    addi sp, sp, 32
    ret
    .size quiz_net, .-quiz_net

    .globl quiz_dfs
    .type quiz_dfs, @function

quiz_dfs:                       # a0 = sum over m = n..0 of (x ^ m), n = a0, x = a1
    bne a0, x0, dfs_start

    addi a0, a1, 0 # 如果 n == 0，回傳 x
    ret

dfs_start:
    addi sp, sp, -16
    sw ra, 12(sp)
    sw s0, 8(sp)

    xor s0, a1, a0

    addi a0, a0, -1
    call quiz_dfs

    add a0, a0, s0

    lw s0, 8(sp)
    lw ra, 12(sp)
    addi sp, sp, 16
    ret
    .size quiz_dfs, .-quiz_dfs
