// SPDX-License-Identifier: MIT
#include <mmio.h>
#include <stdint.h>
#include <stdio.h>

static volatile uint32_t cell;

// Four batches of 32 stores. Measure adjacent stores within each batch;
// report the loop-control gaps separately instead of charging them to MMIO.
#define STORE_BATCHES(tag)                \
    __asm__ volatile(                     \
        ".option push\n"                  \
        ".option norvc\n"                 \
        "li t0, 4\n"                      \
        "nop\n"                           \
        "nop\n"                           \
        "nop\n"                           \
        ".global " #tag "_first\n" #tag   \
        "_first:\n"                       \
        ".rept 31\n"                      \
        "sw %1, 0(%0)\n"                  \
        ".endr\n"                         \
        ".global " #tag "_last\n" #tag    \
        "_last:\n"                        \
        "sw %1, 0(%0)\n"                  \
        ".global " #tag "_control\n" #tag \
        "_control:\n"                     \
        "addi t0, t0, -1\n"               \
        "bnez t0, " #tag                  \
        "_first\n"                        \
        ".global " #tag "_after\n" #tag   \
        "_after:\n"                       \
        "nop\n"                           \
        ".option pop\n"                   \
        :                                 \
        : "r"(target), "r"(value)         \
        : "t0", "memory")

__attribute__((noinline, noclone)) static void ram_stores(
    volatile uint32_t *target,
    uint32_t value)
{
    STORE_BATCHES(t5q3_ram);
}

__attribute__((noinline, noclone)) static void palette_stores(
    volatile uint32_t *target,
    uint32_t value)
{
    STORE_BATCHES(t5q3_vga);
}

int main(void)
{
    const uint32_t color = 0x00123456u;
    volatile uint32_t *palette = (volatile uint32_t *) (VGA_BASE + VGA_PALETTE);

    ram_stores(&cell, color);
    palette_stores(palette, color);

    int ok = cell == color && *palette == color;
    printf("check: %s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
