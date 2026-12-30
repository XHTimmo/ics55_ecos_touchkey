/* PicoRV32 with ENABLE_IRQ_QREGS=0. x3/x4 are reserved for PC and cause. */
.section .text.start,"ax"
.global _start
_start:
    j boot
.org 16
irq_entry:
    addi sp,sp,-64
    sw ra,0(sp)
    sw t0,4(sp)
    sw t1,8(sp)
    sw t2,12(sp)
    sw t3,16(sp)
    sw t4,20(sp)
    sw t5,24(sp)
    sw t6,28(sp)
    sw a0,32(sp)
    sw a1,36(sp)
    sw a2,40(sp)
    sw a3,44(sp)
    sw a4,48(sp)
    sw a5,52(sp)
    sw a6,56(sp)
    sw a7,60(sp)
    mv a0,x4
    call touch_isr
    lw ra,0(sp)
    lw t0,4(sp)
    lw t1,8(sp)
    lw t2,12(sp)
    lw t3,16(sp)
    lw t4,20(sp)
    lw t5,24(sp)
    lw t6,28(sp)
    lw a0,32(sp)
    lw a1,36(sp)
    lw a2,40(sp)
    lw a3,44(sp)
    lw a4,48(sp)
    lw a5,52(sp)
    lw a6,56(sp)
    lw a7,60(sp)
    addi sp,sp,64
    .word 0x0400000b /* retirq */
boot:
    li sp,65536
    li t0,-257
    .word 0x0602800b /* maskirq x0,t0: enable IRQ8 only */
    call main
    li t0,0x40001000
    sw a0,0(t0)
1:  j 1b
