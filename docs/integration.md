# SoC 集成说明

## 交付形式

数字模块使用 `rtl/files.f`，顶层是 `touch_apb`。若系统有自己的模拟前端，直接对接下表中的六根信号。使用 ICS55 硬宏时，参考 `rtl/touchkey_top.sv`，综合时引入 `analog/touchcore_bb.v` 作黑盒声明。该声明不产生模拟响应。请勿再将已有 `touch_apb` 数字硬化版与 RTL 同时例化。数字电源由后端供电网提供，AVDD 独立，B7 物理样例采用单点共地。

| RTL | `touchcore` | 语义 |
|---|---|---|
| `discharge` | `rst` | 高电平放电及复位比较器 |
| `en_n[0:2]` 按位 0、1、2 | `en1`、`en2`、`en4` | 低有效电流支路。常规扫描交替选择 1、4 档，2 档关闭 |
| `sleep` | `sleep` | 高电平关断偏置 |
| `cmp_async` | `out` | 模拟比较器输出，进入两级同步器及连续两拍确认 |
| `avdd`、`vss` | `vdd`、`vss` | 标称 1.2 V 模拟电源和公共参考地 |
| `sense` | `sense` | 受保护的内部感应节点。外接电极时需要通过合格的模拟 IO 与二级 ESD 网络 |

SPICE 端口顺序为 `sense vdd vss rst en1 en2 en4 out sleep`。宏抽象大小为 164 × 86.4 µm。内部包 `internal/macro/` 提供归一化 GDS、LEF、端口坐标和仅含接口的 Liberty。该 Liberty 没有模拟时序弧或功耗表。

## 总线和复位

使用 50 MHz `clk`，低电平异步复位 `reset_n`，要求 SoC 侧同步释放。接入全字访问 APB，`paddr[7:0]` 是本地字节偏移。建议由互连分配 256 B 对齐窗口并在外部译码 `psel`。本模块不含 `PSTRB/PPROT`，APB4 主设备需由桥接逻辑处理字节写。`pready` 恒高，非法访问在使能阶段拉高 `pslverr`。中断为高电平，直到确认就绪。

| 偏移 | 名称 | 语义 |
|---|---|---|
| `0x00` | CTRL | 位 0 START 写 1 启动，读 0。位 1 STREAM，2 IE，3 FORCE_LONG，4 AUTO，5 PAIRED，6 EXTENDED。复位值 `0x10` |
| `0x04` | STATUS | 位 0 READY，1 BUSY，2 FAULT，3 WAS_LONG，4 RETRY，5 SHORT_OK。写入 `1` 清 READY 与 FAULT。复位后 WAS_LONG 为 1 |
| `0x08` | WARMUP | 额外预热周期 0 至 1000，复位值 100。超范围写入报错 |
| `0x0C` | SCORE | 只读，最终 Q8 数除以 256 得分。故障时为零 |
| `0x10` 至 `0x1C` | PAIR0 至 PAIR3 | 只读，低 16 位慢档、高 16 位快档，已补偿同步延迟。配对模式只保留最后一轮计数 |
| `0x20` | FIRST_SCORE | 第一轮 Q8 得分，单次模式与 SCORE 一致 |

写 CTRL 为整字更新。BUSY 期间仅允许写 STATUS。READY 未确认时不能再次写 START。连续模式等待软件写 1 确认，测量异常后停止连续扫描。启用 AUTO 后首轮采用长窗，短窗失败会改用长窗重做，配对模式重做两轮。

每对得分为 `floor(256 × slow × fast / (slow − fast))`，四对相加再整除 4。配对模式再平均两轮得分，软件不能重复平均最终值。常规配对间隔 10,006 拍，扩展配对间隔 20,006 拍。扩展模式慢档增加 2,000 拍、快档增加 500 拍。更改系统时钟会改变这些时间和抑制纹波的效果。

## 软件用法

```c
#include "touchkey.h"

static TouchKey key;

int scan(volatile uint32_t *base) {
    int32_t score = tk_read_mode(base, 0, 0);
    return touch_update(&key, score);
}
```

由单一调用方执行轮询。`tk_read_mode` 的第三个参数置 1 请求扩展模式。`tk_read` 默认普通量程、自动窗口、配对测量。负返回值分别表示总线状态不适合启动（−1）、测量失败（−2）、轮询超时（−3）。轮询次数不是物理时间，系统需根据时钟和调度配置超时恢复。轮询超时后先检查 STATUS，必要时复位。

启动或切换量程后将 `TouchKey` 清零，保证前 32 次有效测量没有触摸。候选阈值为按下 1.25%、释放 1%，连续三次确认。`touch_update` 返回 1 表示按下，−1 表示释放，0 表示没有新事件。驱动的负错误码和释放事件分属两个接口，示例 `firmware/examples/poll.c` 分开报告。50 pF 上的 0.5 pF 增量没有达到当前门限。
