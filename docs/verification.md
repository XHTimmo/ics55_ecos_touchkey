# 复现方法及验证边界

## 选择验证层次

1. 数字开发人员先运行 `make test`。`verification/rtl` 包含 156 条测量向量和 64 组配对向量。测试还检查忙时写、非法地址、孤立毛刺、超时、重试、配对间隔、复位及 IRQ。`verification/firmware/test.c` 从 `reports/final.csv` 读取已归档的 Q8 得分，对基线、按下、释放各选八个相位重新组合。512 个组合不是独立的随机样本。
2. 模拟开发人员运行 `make schematic pv pex cosim`。`analog/layout/mos.txt` 为基本器件表，`layout.py` 构造匹配单元、偏置开关和电阻阵列。`macro.py` 将引脚坐标归一化。`make layout` 比较生成的原理图和 CDL 与源码记录，`make schematic` 从原理图重新检查 SPICE 端序。更改电路后需评审并更新相应参考视图。
3. 内部集成评审先解压源码及内部包，运行 `make evidence integration pad-pex`。`make replay JOBS=4` 使用归档 B7 网表，之后 `make gate-replay` 使用已有采样数据回放门级网表。`make pad-pex` 重建的网表保留在 `build/pad/`，可能存在节点重命名和器件次序变化，仅做器件及连接图核对。它不会覆盖回归基准。

## 依赖与环境

默认数字测试无需 PDK。已测试 GNU Make 4.3、Icarus Verilog 11、GCC、Yosys 0.49。模拟与物理流程使用 Python 3.12、KLayout Python 与 CLI 0.30.14、KLayout-PEX 0.11.1、NetworkX 3.7、Xschem 3.4.4、Verilator 5.046 和 ngspice 44.2。用 `--with-ngshared` 构建 ngspice。`NG_PREFIX` 下应有 `include/ngspice/sharedspice.h` 和 `lib/libngspice.so`。在外部 Python 虚拟环境中安装 `requirements-physical.txt`。使用正确授权的模型，具体来源见 [NOTICE](../NOTICE.md)。

| 参数 | 期望内容 |
|---|---|
| `PDK` | ICS55 v2 根目录，含 `IP/IO/cdl` 以及数字后端所需的 9T 库和互连文件 |
| `COMMUNITY` | 带 `tech/klayout`、`tech/kpex`、`pv/klayout` 和 `model/ngspice` 的社区适配根目录。可与 `PDK` 分开 |
| `XSCHEMRC` | 经过安装的 ICS55 Xschem 配置，可从 `ics55_pr/` 解析 MOS 和电阻符号 |
| `ECC_ENV` | 可选的本地 Bash 激活脚本。环境已有 `ecc` 时可省略 |
| `ECC_PYTHON` | 可导入 `chipcompiler` 和匹配版 ECC-Tools 的 Python 解释器，仅 `make eco` 使用 |

## ECC 新布局与 B7 复核

`make ecc-check` 检查 ECC、Yosys、Sizer、DreamPlace 和 PDK。`make ecc WORKSPACE=touchkey` 在 `build/ecc` 创建运行，使用 50 MHz、1.2 µm 数字电源线、28 µm 井接触间距和普通填充。仅复制 `prtech` 创建本地约束副本，其他库保留外部引用。B7 基线环境为 ECC 0.1.0a12、ECC-Tools 0.1.0a13、ECC-Sizer 0.2.0-alpha.1、Yosys 0.68 及本机适配的 DreamPlace 0.1.0a7。该 DreamPlace 环境在调用 RC 计算算子前对索引张量做连续化处理，此工具依赖未随源码分发。

原始 ECC 流程报告两处 DRC 并阻止正式硬化。独立工程的重跑也复现了该状态。`make ecc` 保留 ECC 的失败退出码。仅当新 DEF 与已核对的 B7 DEF 哈希完全一致，才可在该工作区单独执行 `make eco WORKSPACE=touchkey`。它会在 `build/eco/` 中生成修正 DEF、重出数字 GDS、重跑 ECC DRC、RC 提取和 13 角数字 STA，并装配混合顶层。没有改写 ECC 检查清单。若布局改变，应重新分析相应规则，脚本会拒绝旧坐标。`make integration` 仅用归档内部包重现 B7 连接与 ECO，不依赖 ECC 运行。

## 参考结果和已知问题

- [STA](../reports/timing.csv) 中最差 setup +2.271 ns、hold +0.093 ns。约束对比较器输入和复位使用例外，未覆盖 CDC、复位释放或独立 SDF 签核。接口 Liberty 只含端口，不能替代正式数字硬宏时序库。
- [18 个最终用例](../reports/final.csv) 为 TT、27 ℃、1.2 V。20 和 20.5 pF 在 1 MHz、50 mV 峰值供电纹波下按 8 个初相位分别做配对扫描，得分区间为 186.520～186.770 和 191.363～191.594。另两组为 50/50.5 pF 无纹波扩展扫描，得分增幅只有 0.861%。`reports/validated.csv` 另含历史探索条件和预期超时。不能据此承诺良率或硅后抗扰度。
- 提取后仿真采用分区模型。数字比较器输入分支来自 ECC SPEF 和接收端引脚电容，数字相邻耦合端按交流地处理。未覆盖整芯片实时串扰、井电阻、板级寄生或亚稳态。模型仍有 Dvt0、Acde 告警。
- `internal/core/b7.gds` 是不含 PAD 的局部修正版。历史检查中块级 DRC 和天线零标记、LVS 匹配，60 条 ERC 提示仍需核查。`internal/io/b7_pad.gds` 是 PANA2C 测试结构，仅通过层次化黑盒接口比较。完整 LVS 失败，DRC 有 7,658 条标记。详见 [PANA2C](PANA2C.md)。`make evidence` 验证已知状态是否保留，不等价于重新签核。
