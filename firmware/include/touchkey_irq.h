#ifndef TOUCHKEY_IRQ_H
#define TOUCHKEY_IRQ_H
#include "touchkey.h"
#include "touchkey_regs.h"

/* Single owner, one outstanding shot. Consume the previous result before
 * rearming. */
static inline int tk_irq_start(volatile uint32_t *reg, unsigned extended) {
  if ((reg[TK_CTRL_OFFSET / 4] & TK_STREAM) ||
      (reg[TK_STATUS_OFFSET / 4] & (TK_BUSY | TK_READY)))
    return -1;
  reg[TK_CTRL_OFFSET / 4] =
      TK_IE | TK_START | TK_PAIRED | TK_AUTO | (extended ? TK_EXTENDED : 0);
  return 0;
}

/* Call with a valid output pointer. Return 0 for unrelated IRQ, 1 for a
 * sample, -2 for a fault. Acknowledge only after reading the latched data. */
static inline int tk_irq_take(volatile uint32_t *reg, int32_t *score) {
  if (!(reg[TK_CTRL_OFFSET / 4] & TK_IE))
    return 0;
  uint32_t status = reg[TK_STATUS_OFFSET / 4];
  if (!(status & TK_READY))
    return 0;
  *score = (status & TK_FAULT) ? 0 : (int32_t)reg[TK_SCORE_OFFSET / 4];
  reg[TK_STATUS_OFFSET / 4] = TK_READY;
  return (status & TK_FAULT) ? -2 : 1;
}
#endif
