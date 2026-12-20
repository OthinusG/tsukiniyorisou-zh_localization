# AGENTS.md — 项目协作与执行规则

## 项目概况

本仓库是《少女理论及其之后的周边》（`SONOGO01`）、《近月少女的礼仪2.1》（`TSUKI021`）、《近月少女的礼仪2.2》（`TSUKI022`）的简体中文重译工程。工作以日文完整正文重译为源，保留既有术语与人名译法，并保持三部作品用词一致。

项目文档与译文使用中文；脚本、变量名、代码注释与 commit message 使用英文。

## 编辑边界（必须遵守）

- **只读基线**：以下用户输入不得直接修改、重命名、移动或重新格式化：
  - `少女理论及其之后的周边.txt`、`近月少女的礼仪2.1.txt`、`近月少女的礼仪2.2.txt`
  - `章节标题与选项/`
  - `现译参考/`
  - `回填资料/`
  - 如需更新输入，必须先获得用户明确指示，并同步更新 `analysis/input_hashes.sha256`、`analysis/corpus_inventory.md`、`README.md`、`MEMORY.md` 与 `tsv/task_index.tsv`。
- **译文提交**：只写入 `translations/<GAME>/<TASK_ID>.txt`；不得改动其他任务的提交文件。
- **目录约定**：
  - `scripts/`：可复用的 Python 标准库工具；
  - `analysis/`：盘点、验证与决策证据；
  - `tsv/`：表格化索引与导出；
  - `dist/`：集成交付产物；
  - `tmp/`：临时草稿与实验文件（已在 `.gitignore` 中忽略）。
  - 不要在仓库根目录堆放临时文件、导出片段或 `*dump*` 文件。
- **受保护元数据**：编号、记录条数与顺序、日文原文、现译参考原文、章节/选项元数据（`key`、`line`、`voice`、`speaker`、`speakerCN`、`previousFile`、`previousNumber`、`index`、`label`、`file`）、文件名与说明头均不得在译文提交中增删或改写。定位表 JSON 本身不得编辑。
- **提交文件内容**：只保留 `[原编号] 译文` 行，不包含输入文件的说明头、空行、Markdown 代码块、注释或额外说明。

## 翻译与数据规则

- 必须遵守 [`localization_standards.md`](localization_standards.md)。
- 以日文正文为唯一翻译源；`现译参考/` 仅用于术语、人名和风格对照，不能不加核对照抄；参考中的 `（注：…）` 注释不得复制进正文译文。
- 人名、地名、组织名、称谓与专有术语以 `现译参考/人名对照.txt` 及现译用词为准；多译法条目必须结合身份、说话人与场景选择。
- 一条一行、不合并、不拆分，保留原编号位数与顺序；标题/选项任务同样使用其输入文件编号。
- 重复文本（作品内 301 组、跨作品亦有共享短句）不得自动批量复用；若复用译文，必须逐目标位置核对说话人、场景与格式并通过校验。

## 任务工作流

1. 从 [`localization_project_plan.md`](localization_project_plan.md) 或 [`tsv/task_index.tsv`](tsv/task_index.tsv) 选择一个 `pending` 任务。
2. 依据任务行的 `source_file`、`id_start`–`id_end`、`records` 读取对应日文原文；同时查看相邻行以确认上下文，查阅 `现译参考/` 的对应编号、`人名对照.txt`，需要时参考定位表 JSON 的 `speaker` / `speakerCN` / `voice`。
3. 从日文原文翻译并写入任务行指定的 `submission_file`（`translations/<GAME>/<TASK_ID>.txt`）。
4. 运行 `python3 scripts/validate_corpus.py --check-task <TASK_ID>`，必须 PASS；按提示审查 WARN（与原文相同、含假名等）。
5. 完成原文→译文对照复核：准确性、术语一致性、说话人语气、标点与无注释照搬。
6. 验收后同步更新三处：
   - `tsv/task_index.tsv` 中该任务 `status`（`pending` → `in_progress` → `done`，阻塞用 `blocked`）；
   - `localization_project_plan.md` 中对应任务勾选 `[x]`；
   - `localization_modification_index.md` 追加验收记录（任务 ID、编号区间、条数、校验证据、复核结论、日期）。
   三处必须一起更新；未通过验证或有未解决疑点的任务不得标为 `done` / `[x]`。

## 完成定义 (Definition of Done)

一个翻译任务只有同时满足以下条件才可验收：

1. 提交文件存在，`python3 scripts/validate_corpus.py --check-task <TASK_ID>` 返回 PASS：ID 数量、位数、顺序完全匹配，无空行/空译文/控制字符。
2. 译文忠实完整地来自日文原文，无漏译、增译、合并、拆分；无残留假名（经确认的专有名词除外）。
3. 术语与人名符合 `localization_standards.md` 与 `现译参考/人名对照.txt`，三部作品用词一致；语气、人称与说话人/场景相符。
4. 标点、引号、省略号等风格符合规范；未照搬现译参考中的 `（注：…）`。
5. 验收证据已写入 `localization_modification_index.md`，计划、索引与任务状态同步更新。

试点任务 `TSUKI021-S014` 额外要求：完成独立原文→译文复核，并在回填工具/游戏环境可用后完成回填、提取比对与实机检查；工具链缺失时对应步骤保持 `[ ]` 与 `blocked`，不得声称已验证。

## 常用命令

```sh
python3 scripts/build_task_index.py --check
python3 scripts/validate_corpus.py --check-inputs
python3 scripts/validate_corpus.py --check-task TSUKI021-S014
python3 scripts/validate_corpus.py --check-all
python3 scripts/build_task_index.py   # 仅在任务策略变更时重新生成，已有任务状态按 task_id 保留
```

## Git 与发布

- 除非用户明确要求，不自行执行 `git commit` 或 `git push`。
- 用户要求提交时，将译文提交、`tsv/task_index.tsv` 状态、计划勾选与修改索引放在同一提交中；提交前运行 `python3 scripts/validate_corpus.py --check-all`，并审查 staged 范围，确保语料、参考译文、输入与交付产物均纳入版本控制，临时文件和凭据不入库。
- 不执行 force push、不改写已发布历史、不修改仓库可见性。远端为 `origin`（`git@github.com:OthinusG/tsukiniyorisou-zh_localization.git`），默认分支 `main`。
