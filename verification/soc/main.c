#include "touchkey_irq.h"
#define TK ((volatile uint32_t *)0x40000000u)
static volatile unsigned completed;
static volatile int32_t sample;
static volatile int result;

void touch_isr(unsigned cause) {
  int32_t q8 = 0;
  result = cause == (1u << 8) ? tk_irq_take(TK, &q8) : -9;
  sample = q8;
  completed++;
}

int main(void) {
  static TouchKey key; /* The test RAM initializes .bss to zero. */
  int32_t dummy = 123;
  if (tk_irq_take(TK, &dummy) || dummy != 123)
    return 1;
  for (unsigned i = 0; i < 9; ++i)
    if (TK[i] != tk_reset_values[i])
      return 2;
  uint32_t pairs[4];
  int32_t q8 = tk_read(TK, pairs);
  if (q8 != 47647 || pairs[3] != ((139u << 16) | 549))
    return 3;
  touch_update(&key, q8);
  for (unsigned i = 1; i <= 39; ++i) {
    if (tk_irq_start(TK, i == 39) || tk_irq_start(TK, 0) != -1)
      return 4;
    while (completed < i) {
    }
    if (completed != i ||
        TK[TK_STATUS_OFFSET / 4] & (TK_READY | TK_BUSY | TK_FAULT))
      return 5;
    if (tk_irq_take(TK, &dummy))
      return 6;
    if (i == 38) {
      if (result != -2 || sample != 0)
        return 7;
    } else if (i == 39) {
      if (result != 1 || sample != 128000)
        return 11;
      break; /* Range changed. Never feed this sample into the old baseline. */
    } else if (result != 1 || sample != (i >= 32 && i <= 34 ? 48613 : 47647))
      return 8;
    int event = touch_update(&key, sample);
    if (event != (i == 34 ? 1 : i == 37 ? -1 : 0))
      return 9;
  }
  return key.down || key.samples != 32 || key.base != 47647 ? 10 : 0;
}
