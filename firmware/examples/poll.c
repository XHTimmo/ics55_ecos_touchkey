#include "touchkey.h"

/* Call periodically from one owner. Leave the electrode clear during
 * calibration. Returns 1 on press, -1 on release, 0 otherwise. Check *error
 * separately. */
int touchkey_poll(uintptr_t base, TouchKey *key, int *error) {
  int32_t score = tk_read((volatile uint32_t *)base, 0);
  *error = score < 0 ? score : 0;
  return touch_update(key, score);
}
