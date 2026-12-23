# 修改索引与验收记录

> 初始化日期：2026-12-20
> 用途：记录工程初始化证据、关键决策、每个通过验收的翻译任务与集成检查。
> 同步规则：任务验收时，本文件、`localization_project_plan.md` 勾选项与 `tsv/task_index.tsv` 的 `status` 必须同步更新；未验证事项不得标记为完成。

## 1. 工程初始化与基线记录

| 记录 ID | 日期 | 类型 | 内容 | 验证证据 / 结果 |
| --- | --- | --- | --- | --- |
| INIT-001 | 2026-12-20 | 输入哈希 | 16 个输入文件 SHA-256 写入 `analysis/input_hashes.sha256` | `python3 scripts/validate_corpus.py --check-inputs` → PASS（16/16 匹配） |
| INIT-002 | 2026-12-20 | 语料盘点 | 三部作品正文、现译参考、标题、选项与定位表只读解析 | `analysis/corpus_inventory.md`；正文 29,291 / 标题 205 / 选项 22 / 合计 29,518；ID、章节、标题、选项与定位表 0 处不一致 |
| INIT-003 | 2026-12-20 | 任务分解 | 生成确定性任务索引 `tsv/task_index.tsv` | `python3 scripts/build_task_index.py --check` → PASS；222 任务（正文 217 / 标题 3 / 选项 2） |
| INIT-004 | 2026-12-20 | 工程文档与工具 | 建立入口文档、规范、计划、本索引及可复用脚本 | 文档链接、任务数、输入哈希复核见初始化终检；`python3 scripts/validate_corpus.py --check-all` → PASS（无提交任务，0 处失败） |
| INIT-005 | 2026-12-20 | Git 初始化 | 初始化本地 `main`，配置 `origin` 为 SSH 远端并提交基线 | 基线提交 `96f910ed8b03a3eae952e26fce8935e122d2d1dd`（28 个文件）；`origin` 已配置并跟踪 `origin/main`；详见下方“Git 与远端验证” |
| INIT-006 | 2026-12-20 | 远端发布 | 推送 `main` 并核验远端默认分支、HEAD 与树内容 | 已完成：基线提交 `96f910ed8b03a3eae952e26fce8935e122d2d1dd` 首次推送后，`refs/heads/main` = 本地 HEAD = 该提交；GitHub API 显示 `default_branch=main`、`private=false`；远端树 28 个 blob 与本地一致；后续记录提交推送后远端 `main` 与本地 HEAD 保持同步；已同步勾选 `P0-06` |

### Git 与远端验证

- 远端：`origin` = `git@github.com:OthinusG/tsukiniyorisou-zh_localization.git`（公开）。初始化前经 GitHub API 确认仓库为空（无分支/提交）；SSH `git ls-remote` 返回空且退出码 0；HTTPS 方式在当前环境超时，故远端使用 SSH。
- 基线提交：`96f910ed8b03a3eae952e26fce8935e122d2d1dd`（`Initialize localization workspace with verified baseline`，28 个文件，356,607 insertions）。
- 推送与远端校验：`git push -u origin main` 成功（`main -> main`，已设置上游跟踪）；基线提交首次推送后，`git ls-remote origin refs/heads/main`、本地 `git rev-parse HEAD` 与 `origin/main` 均为基线提交 `96f910e`；GitHub API 返回 `default_branch=main`、`private=false`，远端树 28 个 blob 与本地 `git ls-files` 完全一致（包含全部语料、现译参考、定位表与工程文件），无 `tmp/` 或缓存。后续记录提交推送后，远端 `main` 与本地 `HEAD` 保持同步。
- 行尾说明：全量输入中基线文本使用 CRLF，直接对全量文件运行 `git diff --check` 会把 CR 报为 trailing whitespace；用户输入不在初始化中改写。项目自编文档、脚本、TSV 与分析记录单独执行 `git diff --cached --check` 为 PASS。

## 2. 关键决策记录

| 决策 ID | 决策 | 理由 / 证据 |
| --- | --- | --- |
| DEC-001 | 保留用户输入原路径，不移动/重命名/重格式化；只读基线 | 输入由用户提供，改路径或编码会破坏交接与回填依据；哈希基线用于检测误改 |
| DEC-002 | 任务按章节切分，章节 >300 条均分 `P1/P2`，标题合并 `T01`，选项合并 `O01` | 以真实场景边界保持上下文完整；拆分上限与编号范围可机器校验；共 222 任务 / 29,518 条 |
| DEC-003 | 译文提交只写 `translations/<GAME>/<TASK_ID>.txt`，一行一条 `[原编号] 译文` | 便于逐任务校验 ID 完整性、防止误改元数据与合并拆分；格式由 `validate_corpus.py` 严格校验 |
| DEC-004 | 日文正文为唯一翻译源；现译参考仅对照；`（注：…）` 不入正文 | 参考含 268 行注释且为现译，不是原文；重译目标是忠实于日文原文 |
| DEC-005 | 重复文本不自动复用 | 301 个作品内重复组中 142 组跨说话人，存在跨作品短句；语境/语气可能不同，必须逐位置核对 |
| DEC-006 | 试点选 `TSUKI021-S014`（`e87_01a1`，`2152`–`2172`，21 条） | 真实小场景，含旁白与 6 名说话人、最长行 89 字接近上限、涉及需查人名对照的角色；适合验证流程与术语 |
| DEC-007 | 工具链缺失时回填/提取比对/实机验证不声称完成 | 当前无游戏本体、构建号、提取/回填脚本或运行环境；仅定位表元数据推断平台为 PSP |
| DEC-008 | 远端 `origin` 使用 SSH，不修改仓库可见性，不 force push | 当前环境 HTTPS 超时、SSH 可用；远端初始化前已验证为空公开仓库 |
| DEC-009 | 初始化阶段不开始实际翻译任务 | 本次目标为工程与仓库初始化；翻译、提取工具与发布构建为后续里程碑 |

## 3. 翻译任务验收记录

| 任务 ID | 作品 | 编号区间 | 条数 | 校验证据 | 复核结论 | 验收日期 |
| --- | --- | --- | ---: | --- | --- | --- |
| `TSUKI021-S014` | `TSUKI021` | `2152`–`2172` | 21 | `validate_corpus.py --check-task TSUKI021-S014` → PASS（0 WARN） | 翻译复核通过；回填/提取比对/实机检查因缺少工具链与游戏环境保持 `blocked` | 2026-12-22 |
| `TSUKI021-O01` | `TSUKI021` | `0001`–`0014` | 14 | `validate_corpus.py --check-task TSUKI021-O01` → PASS（0 WARN） | 选项原文→译文复核通过，用词与角色一致 | 2026-12-22 |
| `TSUKI022-O01` | `TSUKI022` | `0001`–`0008` | 8 | `validate_corpus.py --check-task TSUKI022-O01` → PASS（0 WARN） | 选项原文→译文复核通过 | 2026-12-22 |
| `SONOGO01-T01` | `SONOGO01` | `0001`–`0069` | 69 | `validate_corpus.py --check-task SONOGO01-T01` → PASS（1 WARN：`0064` 中日同形 `未来展望`） | 标题复核通过，WARN 已确认无误 | 2026-12-22 |
| `SONOGO01-S001`–`S068`（共 77 个正文任务） | `SONOGO01` | `00001`–`13012` | 13,012 | `validate_corpus.py --check-all` → PASS（0 failed） | 全量日文重译完成，剔除现译参考 `（注：…）`，WARN 均为纯标点/同形专名 | 2026-12-22 |
| `TSUKI021-S001`–`S072`、`T01`（共 75 个任务，不含 `S014`/`O01`） | `TSUKI021` | `0001`–`8610`、标题 `0001`–`0072` | 8,661 | `validate_corpus.py --check-all` → PASS（0 failed） | 全量日文重译完成，剔除现译参考 `（注：…）`，WARN 均为纯标点/颜文字/有意保留日文梗 | 2026-12-22 |
| `TSUKI022-S001`–`S064`、`T01`（共 65 个任务，不含 `O01`） | `TSUKI022` | `0001`–`7669`、标题 `0001`–`0064` | 7,733 | `validate_corpus.py --check-all` → PASS（0 failed） | 全量日文重译完成，修正现译参考中 `小猫`/`露娜姐` 等错代称并剔除 `（注：…）`，WARN 均为纯标点/九字护身法/有意口误梗/等级符号 `゜` | 2026-12-23 |

### 验收记录填写要求

每条记录至少包含：任务 ID、作品代码、编号区间（`id_start`–`id_end`）、条数、`validate_corpus.py --check-task <ID>` 的 PASS 结果、WARN 审查结论、原文对照复核结论、验收日期。若复用重复文本译文，注明复用目标与核对依据。试点 `TSUKI021-S014` 另需记录回填工具可用后的回填/提取比对/实机检查结果；未执行时明确为阻塞。

## 4. 试点与集成验证状态

| 检查项 | 状态 | 说明 / 待办 |
| --- | --- | --- |
| `TSUKI021-S014` 翻译、校验与原文对照复核 | 待执行 | 试点翻译与复核尚未开始 |
| 回填工具回填（试点） | blocked | 未提供回填工具链与游戏数据；不得声称已验证 |
| 提取回填结果与提交文件比对（试点） | blocked | 同上；需确认 21 条一致 |
| 实机/模拟器显示与流程检查（试点） | blocked | 无游戏本体/运行环境；字体、溢出、字节限制未确认 |
| 全量集成 `dist/` 与终验 | 待执行 | 29,518 条全量翻译完成后进行；集成格式待回填工具明确 |

## 5. 变更记录

- 2026-12-20：工程初始化；建立基线哈希、语料盘点、任务索引、规范/计划/规则文档与校验脚本；初始化本地 Git 与远端配置；记录 INIT-001–INIT-006、DEC-001–DEC-009。
- 2026-12-20：完成远端推送与校验（`main` @ `96f910e`，远端默认分支 `main`、公开、28 文件与本地一致）；同步勾选 `P0-06`、更新 INIT-005/INIT-006、`README.md` 与 `MEMORY.md`。
