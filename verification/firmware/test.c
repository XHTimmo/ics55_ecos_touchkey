#include "touchkey.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  int idle[8], pressed[8], ni = 0, np = 0;
  char line[512];
  assert(fgets(line, sizeof line, stdin));
  while (fgets(line, sizeof line, stdin)) {
    unsigned ctrl;
    int score;
    float cap;
    assert(sscanf(line, "%*[^,],%f,%u", &cap, &ctrl) == 2);
    if (ctrl & TK_EXTENDED)
      continue;
    unsigned commas = 0;
    char *p = line;
    while (*p && commas < 11)
      if (*p++ == ',')
        commas++;
    assert(commas == 11 && sscanf(p, "%d", &score) == 1 && score > 0);
    if (cap == 20) {
      assert(ni < 8);
      idle[ni++] = score;
    } else {
      assert(cap == 20.5 && np < 8);
      pressed[np++] = score;
    }
  }
  assert(ni == 8 && np == 8);
  for (int i = 0; i < 8; i++)
    for (int j = 0; j < 8; j++)
      for (int k = 0; k < 8; k++) {
        TouchKey key = {0};
        for (int n = 0; n < 32; n++)
          assert(touch_update(&key, idle[i]) == 0);
        for (int n = 0; n < 3; n++)
          assert(touch_update(&key, idle[k]) == 0);
        assert(touch_update(&key, pressed[j]) == 0);
        assert(touch_update(&key, -2) == 0);
        for (int n = 0; n < 6; n++)
          assert(touch_update(&key, pressed[j]) == (n == 2));
        for (int n = 0; n < 6; n++)
          assert(touch_update(&key, idle[k]) == -(n == 2));
      }
  uint32_t regs[9] = {0};
  regs[1] = TK_BUSY;
  assert(tk_read(regs, 0) == -1);
  assert(tk_pair(111, 112) == 111 && tk_pair(0, 10) == -1);
  puts("PASS firmware: 512 calibration/press/release combinations, fault "
       "debounce and busy handling");
}
