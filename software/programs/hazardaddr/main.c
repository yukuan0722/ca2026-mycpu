// SPDX-License-Identifier: MIT
#include <stdint.h>
#include <stdio.h>

static volatile uint32_t cell[2] __attribute__((aligned(16)));

__attribute__((noinline)) void t4q2_run(void)
{
    uintptr_t base = (uintptr_t) &cell[0];

    __asm__ volatile(
        "srli t1, %[base], 1\n\t"
        "li t2, 16\n\t"
        "nop\n\t"
        "nop\n\t"
        "nop\n\t"

        ".global t4q2_loop\n"
        "t4q2_loop:\n\t"
        "addi t2, t2, -1\n\t"

        ".global t4q2_producer\n"
        "t4q2_producer:\n\t"
        "add a1, t1, t1\n\t"

        ".global t4q2_consumer\n"
        "t4q2_consumer:\n\t"
        "sw t1, 4(a1)\n\t"

        ".global t4q2_branch\n"
        "t4q2_branch:\n\t"
        "bnez t2, t4q2_loop\n\t"

        ".global t4q2_after\n"
        "t4q2_after:\n\t"
        "nop\n\t"
        :
        : [base] "r"(base)
        : "t1", "t2", "a1", "memory");
}

int main(void)
{
    t4q2_run();

    uint32_t expected = (uint32_t) ((uintptr_t) &cell[0] >> 1);
    if (cell[1] != expected) {
        printf("check: FAIL\n");
        return 1;
    }

    printf("check: PASS\n");
    return 0;
}
