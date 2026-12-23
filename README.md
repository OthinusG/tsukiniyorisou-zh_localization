# 近月少女的礼仪系列（1–3）汉化工程

本项目是面向简体中文的视觉小说文本重译工程，工作语料覆盖三部作品：

- 《少女理论及其之后的周边》（`SONOGO01`）
- 《近月少女的礼仪2.1》（`TSUKI021`）
- 《近月少女的礼仪2.2》（`TSUKI022`）

仓库地址：<https://github.com/OthinusG/tsukiniyorisou-zh_localization>

当前阶段：**工程初始化完成，基线已校验并推送至远端；翻译与回填尚未开始。**

## 范围与目标

- **目标语言**：简体中文。
- **工作方式**：以日文完整正文为唯一翻译源重新翻译；保留现译与 `现译参考/人名对照.txt` 中的人名、地名、组织名、称谓与专有术语，保持三部作品用词一致。
- **文本范围**：三部正文 29,291 条 + 章节标题 205 条 + 选项 22 条，共 **29,518 条**。
- **平台与版本**：三份定位表的 `project` 分别为 `sonogo-psp`、`tsuki21-psp`、`tsuki22-psp`，上游 `source` 均为 `build/lines-ja.json`，原始脚本路径位于 `build/raw/` 下。据此暂记目标平台为 PSP；游戏构建号/版本、提取与回填脚本、游戏本体均未提供，平台与运行限制**未经实机核实**。

## 基线总览

| 作品 | 代码 | 正文条数 | 章节（有正文） | 章节标题 | 选项 | 合计条目 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 少女理论及其之后的周边 | `SONOGO01` | 13,012 | 69（68） | 69 | 0 | 13,081 |
| 近月少女的礼仪2.1 | `TSUKI021` | 8,610 | 72（72） | 72 | 14 | 8,696 |
| 近月少女的礼仪2.2 | `TSUKI022` | 7,669 | 64（64） | 64 | 8 | 7,741 |
| **合计** | — | **29,291** | **205（204）** | **205** | **22** | **29,518** |

基线与格式事实：

- 所有输入文件为 UTF-8；文本文件均为 UTF-8 带 BOM + CRLF，逐条记录格式为 `[编号] 文本`。
- 编号连续且与 `回填资料/*_编号定位.json` 逐条对齐：正文 `jp` 与正文文件逐条一致，章节标题、选项与定位元数据逐条一致（校验 0 处不一致）。
- 正文独立文本 28,553 条（按作品内精确去重），重复位置 738 个、重复组 301 个；其中 142 组跨说话人，不能自动复用译文。
- `现译参考/` 为全量现译参考（29,291 条），其中含 `（注：…）` 注释 268 行；注释不是日文原文，按规范不进入正文译文。
- `回填资料/使用说明.md` 所述旧分卷合并来源可由定位表核对：`TSUKI021` 含 `manual21` 1,167 条，`TSUKI022` 含 `api22` 1,659 条，其余为 `story`；全量编号以当前文件为准。
- 16 个输入文件的 SHA-256 已记录在 [`analysis/input_hashes.sha256`](analysis/input_hashes.sha256)；完整盘点与校验结果见 [`analysis/corpus_inventory.md`](analysis/corpus_inventory.md)。

## 资产位置

| 路径 | 内容 | 状态 |
| --- | --- | --- |
| `近月少女的礼仪2.1.txt`、`近月少女的礼仪2.2.txt`、`少女理论及其之后的周边.txt` | 三份日文完整正文（只读基线） | 受保护输入 |
| `章节标题与选项/` | 章节标题与选项日文文本及编号（只读基线） | 受保护输入 |
| `现译参考/` | 三份全量现译参考与 `人名对照.txt`（术语/风格参考） | 受保护输入 |
| `回填资料/` | 三份编号定位 JSON、`使用说明.md`（定位与元数据依据） | 受保护输入 |
| `scripts/` | 可复用的任务索引生成与校验脚本 | 工程工具 |
| `tsv/task_index.tsv` | 222 个任务的机器可读索引 | 任务索引 |
| `analysis/` | 输入哈希、语料盘点与验证证据 | 分析证据 |
| `translations/<代码>/<任务ID>.txt` | 任务译文提交路径（按需创建） | 译文提交 |
| `dist/` | 集成后的交付文件（阶段 5 生成） | 交付产物 |
| `tmp/` | 临时草稿目录（被 `.gitignore` 忽略） | 临时文件 |

## 贡献者入口

1. 先读 [`AGENTS.md`](AGENTS.md)、[`localization_standards.md`](localization_standards.md)、[`MEMORY.md`](MEMORY.md)。
2. 在 [`localization_project_plan.md`](localization_project_plan.md) 或 [`tsv/task_index.tsv`](tsv/task_index.tsv) 中选择一个 `pending` 任务；当前第一项为试点任务 `TSUKI021-S014`。
3. 按规范格式把译文写入任务对应的 `translations/<代码>/<任务ID>.txt`，每条一行 `[原编号] 译文`，不写说明头。
4. 运行校验并在计划、修改索引、任务状态中同步记录验收证据。

常用命令：

```sh
python3 scripts/build_task_index.py --check
python3 scripts/validate_corpus.py --check-inputs
python3 scripts/validate_corpus.py --check-task TSUKI021-S014
python3 scripts/validate_corpus.py --check-all
```

## 当前进度

- [x] 输入清点、SHA-256 基线记录
- [x] 编号/章节/选项/现译参考一致性校验
- [x] 工程文档、翻译规范、任务分解与校验脚本
- [x] Git 仓库初始化、本地基线提交与远端发布校验（`main` @ `96f910e`）
- [ ] 试点任务与实机回填验证（需回填工具链与游戏环境）
- [x] 29,518 条全量翻译与格式校验（222/222 任务已提交，0 failed；`TSUKI021-S014` 译文已完，回填待工具链）
- [ ] `dist/` 集成与实机回填终验（需回填工具链与游戏环境）

## 相关文档

- [`AGENTS.md`](AGENTS.md) — 编辑边界、工作流、完成定义
- [`MEMORY.md`](MEMORY.md) — 持久决策、技术证据、未决事项
- [`localization_standards.md`](localization_standards.md) — 翻译质量、术语、数据契约、验收检查
- [`localization_project_plan.md`](localization_project_plan.md) — 阶段、试点、批次任务与最终验证
- [`localization_modification_index.md`](localization_modification_index.md) — 已完成任务/决策与验证证据
- [`analysis/corpus_inventory.md`](analysis/corpus_inventory.md) — 语料盘点与基线校验报告
