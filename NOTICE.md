# 文件来源与发布边界

工程名称为 `ics55_ecos_touchkey`，版本 `0.2.0-b7`。本地交接以 B7 为基线，保留前期形成的 B3 模拟设计、B6 参考工艺配置和 B7 扩展控制器。RTL 和驱动属于本工程的设计成果。原理图、工艺网表、参考数据和测试向量依赖 ICS55 器件接口及社区仿真环境。

- 源码包仅包含清单中的设计文件、脚本、测试、报告和文档。没有随包分发原厂 IO、社区 SPICE 核心模型、标准单元库、商业软件或商业许可证。请自行接入获准使用的 PDK。
- `internal/` 是单独封装的内部评审材料，包含 PDK 相关版图、物理网表、提取结果、基于库生成的门级功能模型和原始记录。仅供有相应访问权限的成员使用。原始日志可能含实验机路径。
- 社区工具适配参考 [OpenECOS ICS55 仓库的 `community/pr-58`](https://github.com/openecos-projects/icsprout55-pdk/tree/c8af274/community/pr-58)，对应提交 `c8af27462417697b366abfd0d438295e0a8517e6`。库及模型的使用与再分发范围应分别核实。

`make soc` 从外部读取 retroSoC 的 PicoRV32 Verilog。源码包不包含该 CPU，依赖版本见 [RV32I 测试说明](docs/rv32.md)。

本项目公开发布的原创内容采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。第三方材料和外部依赖仍受各自的许可条款约束。该授权不涵盖 `internal/` 内部评审材料。
