// SPDX-License-Identifier: MIT
#include <stdint.h>
#include <stdio.h>

__attribute__((noinline)) static uint32_t work(void)
{
    uint32_t sum;

    __asm__ volatile(
        ".option push\n"
        ".option arch, +zicsr\n"
        "csrw mcountinhibit, zero\n"
        "li t0, 1\n"
        "csrw mhpmevent3, t0\n"
        "li t0, 7\n"
        "csrw mhpmcounter3, t0\n"
        "li t2, 16\n"
        "li %0, 0\n"
        "nop\n"
        "nop\n"
        "nop\n"

        ".global t4q3_loop\n"
        "t4q3_loop:\n"
        "csrr t0, mhpmcounter3\n"

        ".global t4q3_consumer\n"
        "t4q3_consumer:\n"
        "add %0, %0, t0\n"
        "addi t2, t2, -1\n"
        "nop\n"
        "nop\n"
        "bnez t2, t4q3_loop\n"

        ".global t4q3_after\n"
        "t4q3_after:\n"
        "nop\n"
        ".option pop\n"
        : "=&r"(sum)
        :
        : "t0", "t2", "memory");

    return sum;
}

int main(void)
{
    uint32_t result = work();
    int ok = result == 16u * 7u;

    printf("check: %s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
