#ifndef ICS55_B7_H
#define ICS55_B7_H
#include <stdint.h>
/* APB offsets 0x00 CTRL, 0x04 STATUS, 0x08 extra wake cycles, 0x0c Q8 score,
   0x10..1c pairs (slow in low half). B3 incompatible with B1 register
   semantics. */
enum {
  TK_START = 1,
  TK_STREAM = 2,
  TK_IE = 4,
  TK_LONG = 8,
  TK_AUTO = 16,
  TK_PAIRED = 32,
  TK_EXTENDED = 64,
  TK_READY = 1,
  TK_BUSY = 2,
  TK_FAULT = 4,
  TK_WAS_LONG = 8,
  TK_RETRY = 16,
  TK_SHORT_OK = 32
};
static inline int32_t tk_read_mode(volatile uint32_t *reg, uint32_t *pairs,
                                   unsigned extended) {
  if (reg[1] & (TK_READY | TK_BUSY) || (reg[0] & TK_STREAM))
    return -1;
  reg[0] = TK_AUTO | TK_PAIRED | TK_START | (extended ? TK_EXTENDED : 0);
  for (unsigned i = 0; i < 1000000; i++) {
    uint32_t s = reg[1];
    if (!(s & TK_READY))
      continue;
    int32_t score = (int32_t)reg[3];
    if (pairs)
      for (unsigned j = 0; j < 4; j++)
        pairs[j] = reg[4 + j];
    reg[1] = TK_READY;
    return (s & TK_FAULT) ? -2 : score;
  }
  return -3;
}
static inline int32_t tk_read(volatile uint32_t *reg, uint32_t *pairs) {
  return tk_read_mode(reg, pairs, 0);
}
/* Reference for the hardware paired score, or two externally scheduled single
 * shots. */
static inline int32_t tk_pair(int32_t first, int32_t second) {
  if (first <= 0 || second <= 0)
    return -1;
  return (int32_t)(((int64_t)first + second) / 2);
}
typedef struct {
  int32_t base;
  int64_t sum;
  unsigned samples, down, consecutive;
} TouchKey;
/* Initialize to zero. Keep the electrode clear for 32 scans. Return +1 press,
 * -1 release. */
static inline int touch_update(TouchKey *s, int32_t score) {
  if (score <= 0) {
    s->consecutive = 0;
    return 0;
  }
  if (s->samples < 32) {
    s->sum += score;
    s->samples++;
    s->base = (int32_t)(s->sum / s->samples);
    return 0;
  }
  int32_t d = score - s->base;
  if (s->down ? d <= s->base / 100 : d >= s->base / 80) {
    if (++s->consecutive == 3) {
      s->down ^= 1;
      s->consecutive = 0;
      return s->down ? 1 : -1;
    }
  } else {
    s->consecutive = 0;
    if (!s->down && d < s->base / 125 && d > -s->base / 125)
      s->base += d / 64;
  }
  return 0;
}
#endif
