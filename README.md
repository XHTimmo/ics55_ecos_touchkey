# ICS55 TouchKey · 单通道电容触摸 IP

**0.2.0-b7 工程预览版 · 50 MHz · 32 位 APB · 无需 ADC**

这个工程将可综合的数字控制器和 ICS55 模拟硬宏分开交付。数字控制器用两个充电电流档位计时，计算 Q8 得分并向 CPU 报告。模拟前端负责偏置、充放电和电压比较。`touchkey_top` 展示两者的连接方式。

**可用于 SoC 集成评估，尚不能用于流片。** B7 无 PAD 核心的局部修正版通过社区块级 DRC、天线和 LVS，保留 60 条 ERC 提示。带 PANA2C 的版本有 7,658 条 DRC 标记，完整器件级 LVS 失败。20 pF 基准下已演示 0.5 pF 增量检测，50 pF 下只验证读数能力。

## 许可证

本项目公开发布的原创内容采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。第三方材料、外部依赖及内部验证包的使用范围见 [NOTICE.md](NOTICE.md)。

## 从源码开始

在工程根目录运行以下命令。默认回归使用 GNU Make 4、Icarus Verilog、C11 编译器、Python 3、Yosys，无需 PDK 或商业授权。

```sh
make test
```

`make test` 先检查寄存器定义和顶层连线，再运行 RTL、固件和通用综合测试。RTL 通过消息包含 156 组计数、64 组配对和扩展时序。固件通过消息包含 512 组校准、按下和释放回放。可分别执行 `make rtl`、`make firmware` 和 `make synth`。

需要模拟或物理工具时，将 `local.mk.example` 复制为 `local.mk` 并设置本机路径。构建目录是 `build/`，归档目录是 `dist/`。工程目录和依赖路径建议使用无空格路径。`make clean` 删除整个本地构建目录，包括 ECC 工作区，请先保留需要的结果。

| 目标 | 用途 | 主要依赖 |
|---|---|---|
| `make regs` / `make regs-update` | 检查或从 JSON 重新生成 C 寄存器头文件 | Python 3、C11 |
| `make soc` | 执行 RV32I 裸机固件、APB 及 39 次 IRQ 返回测试 | 外部 retroSoC PicoRV32、裸机 GCC、Icarus |
| `make cosim` | 20/20.5 pF 两组原理图级闭环仿真 | Verilator、libngspice、外部模型和 IO CDL |
| `make schematic` | Xschem 导出并核对 96 个器件及端口 | Xschem、社区符号库 |
| `make layout` | 重建核心 GDS、CDL、原理图、LEF 和接口 Liberty | KLayout Python、社区 PCell |
| `make pv` | 模拟核心块级 DRC、天线、LVS 和 ERC | KLayout、社区规则 |
| `make pex` | 五套模拟核心 RC 提取与连通性验证 | KLayout-PEX、NetworkX |
| `make ecc-check` | 在 `build/ecc` 构建本地工艺配置并检查 ECC | ECC、ICS55 v2 完整数字视图 |
| `make ecc WORKSPACE=run01` | 启动 ECC。B7 基线在两处 DRC 阻塞，保留失败退出码 | ECC、Yosys、Sizer、DreamPlace、Kepler Formal |
| `make eco WORKSPACE=run01` | 仅对哈希匹配的 B7 布局修正、复算时序并组装混合版图 | 上一步的 ECC 工作区、ECC Python API、KLayout |
| `make package` / `make check-package` | 生成源码包 / 在临时目录重新构建源码包 | 默认工具和 Python 3 |

`VERSION` 决定归档版本。源码文件通过 `scripts/source.files` 白名单交付。新增文件需更新清单。`.github/workflows/digital.yml` 在推送和拉取请求时检查清单并执行 `make check-package`，不接入内部库。配置外部 CPU 后可在本地用 `make check-package CHECK_SOC=1` 加测裸机固件。

## 内部验证包

将匹配的 `internal` 压缩包解压到源码包的同级目录，两者合并到同一个 `ics55_ecos_touchkey/` 根目录。先执行 `make evidence` 核对快照。内部包包含 PDK 相关视图，不应提交至公开仓库。

| 目标 | 用途 |
|---|---|
| `make integration` | 用归档 B7 DEF 重现局部修改，组装原始数字与模拟硬宏，核对 CDL、接收端 RC、GDS 多边形 |
| `make pad-pex` | 生成 PANA2C 测试结构并提取到 PAD 边界，核对连接关系 |
| `make cosim-pex JOBS=4` | 用归档提取网表重跑 18 条闭环轨迹，逐条对照原始 Q8 分数 |
| `make replay` | 完成上述提取后回归并逐周期核对 RTL 控制信号、IRQ 和分数 |
| `make gate-replay` | 用已有的 `build/pex/` 仿真结果验证 B7 布线后零延迟网表 |
| `make internal-package` | 校验并封装内部视图，用于授权范围内的内部交接 |

## 阅读顺序

- [预览规格书及工作条件](docs/datasheet.md)
- [RV32I 参考系统与中断驱动](docs/rv32.md)
- [SoC 集成、端口与寄存器](docs/integration.md)
- [构建依赖与验证边界](docs/verification.md)
- [原厂 PANA2C 核查请求](docs/PANA2C.md)
- [文件来源与发布边界](NOTICE.md)

![B7 闭环仿真参考曲线](reports/summary.png)
