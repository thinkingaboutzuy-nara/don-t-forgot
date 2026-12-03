# 别忘了（本机钉钉待办悬浮窗）

Mac 原生悬浮窗，显示从钉钉聊天整理出的个人待办；Codex 每天 09:00、14:00 整理一次。本文件是维护入口，`CLAUDE.md` 是指向它的链接。

## 文件

| 路径 | 作用 |
|---|---|
| `TodoWindow.swift` | 窗口全部源码。`// MARK: - UI` 以上是数据与状态逻辑（测试只编译这一段），以下是界面 |
| `update_inbox.py` | inbox 唯一写入口：校验、加锁、原子替换、封存；`--open` 给整理用的精简视图 |
| `review_run.py` | 固定整理入口：按保存的范围生成原生DWS命令、分段审阅、纯JSON判断生成候选/核对、原ID合并与成功凭据 |
| `review_stop.py` | Codex Stop结束检查：仅续接当前会话绑定的原run，按完成凭据、真实故障和三次无进展决定是否结束 |
| `build_app.py` | 构建并签名 `别忘了.app`（含程序坞图标），旧版保留为 `.app.previous`；再复制到 `/Applications`（不可写时 `~/Applications`）。`--no-install` 只构建 |
| `config.json` | 本机实例配置（账号、路径、时区、排程、日期下限），构建时打包进 app |
| `整理规则.md` | 定时整理的唯一现行规则 |
| `整理规则-替换条目.md` | 2026-10-28 新的 `detail` 写法：用 `fields.detail` 整段改写现状，不再 `appendDetail`。本机替换 `整理规则.md` 对应条目后删除 |
| `使用说明.md` | 给用户看的操作说明 |
| `更新日志.md` | 用户看得到的改动，按日期倒序；构建时打包为 `changelog.md`，在 ⓘ 里显示，最新标题的日期就是版本号 |
| `开发计划.md` | 已确认、尚未开始的功能，含做法与验收；做完移到 `更新日志.md` |
| `tests/` | `verify_store.py`（窗口状态逻辑）、`verify_capture.py`（整窗捕获收敛与边界过滤）、`verify_merge.py`（合并器）、`verify_review.py`（整理中断恢复与完成检查）、`verify_stop_guard.py`（结束检查），都只用临时合成数据；`ui_snapshot.py` 在数据副本上驱动真实窗口截图（含 ⓘ 弹层、模拟点通知、右键与“…”菜单），不需要录屏权限；`ui_fixture.py` 生成截图用的合成数据 |
| `.github/workflows/macos-check.yml` | GitHub 上的 PR 检查：在 macOS 上跑三份测试、构建并截图（只用合成数据） |
| `package_skill.sh` | 重新生成 `技能分享/钉钉待办悬浮窗-skill.zip` |
| `README.md`、`config.example.json`、`.gitignore` | 仓库首页、配置模板、不进仓库的本机内容清单 |
| `work/runs/` | 每轮整理的断点、增量和摘要；已完成只留最近6轮，未完成不得删除 |
| `历史/` | 2026-10-20 首版的规则、计划、交接说明和旧技能包，仅供追溯 |

## 运行时

- 数据目录：`~/Library/Application Support/DingTalkTodo/`
  - `inbox.json`：整理端写，只能经 `update_inbox.py`
  - `actions.json`：窗口写，记录完成、忽略、稍后的状态和理由，“交给 Codex”的时间（`handoffAt`），自己改的期限（`dueOverride`，整理不覆盖，`--open` 列出供参考），等回复满 3 天的提醒时间（`nudgedAt`）
  - 窗口偏好设置（`defaults read local.vn.dingtalk-todo`）：`mutedNotifications`（ⓘ 里关掉的通知）、`summaryShownDay`（早上摘要已处理的日期）、`changelogSeen`（ⓘ 小圆点）、`seenThrough`（“新”标记）
  - `archive/`：收起超过 30 天的事项
- 登录启动：`~/Library/LaunchAgents/local.vn.dingtalk-todo.plist`，Label 与 bundle ID 都是 `local.vn.dingtalk-todo`。设为 `KeepAlive.SuccessfulExit=false`：异常退出会被拉起，用户从菜单退出则不会。
- 日报平台（2026-11-02 起停用，只看钉钉；以下为历史记录）：经 Codex 已登记的 `work-reports` MCP（本机转接程序 `工作日報自動化/var/report-mcp-production-candidate-20261020/mcp_client.py`）读写本人待办。`~/.codex/config.toml` 只对 `get_todos`、`set_todo_done` 设了 `approval_mode = "approve"`，让定时整理无人值守也能同步；存草稿、提交仍需核准。平台端的 `set_todo_done` 于 2026-10-21 发布，记录在 `工作日報自動化/evidence/20261021-别忘了待办同步/`。
- 定时任务：`~/.codex/automations/automation-8/automation.toml`，`kind = "cron"`、`auto_archive = true`、模型 `gpt-6.1-sol`，每轮新开对话执行，prompt 指向 `整理规则.md`并要求start绑定、按完成凭据结束。`requireAutoCompletion=true`与受信任的本机Codex Stop hook配合，不能只抓取就收尾。旧的承载对话 `01a15832-…` 已不再接收定时任务。

## 技能包与源码

已安装技能 `~/.codex/skills/mac-dingtalk-todo-window` 的这些文件是指向本目录的符号链接，源码只有本目录这一份：

- `assets/native-app/TodoWindow.swift`、`assets/native-app/update_inbox.py`、`assets/native-app/review_run.py`
- `scripts/build_app.py`、`scripts/verify_merge.py`、`scripts/verify_store.py`、`scripts/verify_review.py`

技能包里的通用说明（`SKILL.md`、`references/`）不含本机账号。改了这些文件或源码后，运行 `./package_skill.sh` 更新分享包；打包时会把链接展开成真实文件。

## 修改流程

1. **改界面或状态逻辑**：编辑 `TodoWindow.swift`。状态优先级在 Swift 的 `TodoStore.status` 和 Python 的 `effective_status` 各有一份，两边要一起改。期限一律经 `TodoStore.due`（自己改的优先），不要直接读 `todo.due`。通知只在 `TodoStore.scheduledNotices` / `takeImmediateNotices` 里规划，`Notifier` 只负责投递。用户看得到的改动同时写进 `更新日志.md`。
2. **验证**：运行 `python3 tests/verify_store.py && python3 tests/verify_capture.py && python3 tests/verify_merge.py && python3 tests/verify_review.py && python3 tests/verify_stop_guard.py`。界面改动用 `python3 tests/ui_snapshot.py --data <数据副本或 ui_fixture.py 生成的目录> --out <目录> --steps "..."` 截图，只检查受影响的操作；不要指向正式数据目录。
3. **构建并重启**：运行 `python3 build_app.py`；如有旧的 `别忘了.app.previous`，确认无用后先删除。它会同时装到“应用程序”，若提示登录启动项仍指向别处，按提示改。然后运行 `launchctl kickstart -k gui/$(id -u)/local.vn.dingtalk-todo`。
   - 窗口尺寸只由面板自己决定（`NSHostingView.sizingOptions = []`），内容在列表里滚动；不要改回默认，否则内容会把窗口撑得比屏幕还高。
4. **改整理规则**：直接改写 `整理规则.md` 的对应条目，不追加补丁段落；定时任务的 prompt 不需要动。
   - 读取范围：每轮只抓最近 `scanWindowDays` 天（默认 1）；窗口小、服务端整窗分页稳定收敛，每天 09:00/14:00 两轮相邻重叠，正常运行不漏消息，超过窗口的停机缺口不自动补扫；零进度 fetch 轮续接时重锚到最近窗口；`groupScope: "participated"` 时群聊只读我发过言、被 @（`selfNames`）或 @所有人、关联未完成事项、或列在 `keepConversations` 的群，`skipConversations` 永远跳过；跳过的群及条数记在本轮 `skippedConversations` 和整理摘要里。续接旧轮次时按最新遮蔽规则与群设置重整缓存（`remask`），未变的段落保留阅读记录。
   - 阅读时发现规则漏遮的敏感内容，用 `redact --run <run> --index N` 整条隐藏并继续，不要停下整轮；只记录消息 ID。整理失败时 `inbox.sync` 写 `failedRunId`/`failedRunThreadId`，浮窗“打开整理对话”在失败时指向出错的那一轮，成功后清空。浮窗读清单时某一件格式有误只跳过那一件并提示，其他照常显示。
   - 遮蔽分两层：`safe_text` 按单条消息处理已知格式；`mask_sequence`/`mask_message` 按上下文处理没有标签的登录材料（同一发送人 10 分钟内相邻的账号+短密码、同条消息、引用/转发、登录提示后的短串），读入、跨页、续接重整都会执行。`next` 输出前与来源引用生成前再用 `leaked_login` 检查，仍有疑似登录材料就报错停止，不带出原值。单独的邮箱或短串不遮。
   - 捕获用 `fetch-command --run <run>` 生成的原生DWS `--page-all` 整窗命令，不手抄游标；`capture` 按消息ID累积并集直到某次读取不再新增才提交，范围外边界消息丢弃并记数，paging 截断/未抓全不当空窗，5 次读取仍持续新增则报来源未收敛。续接即重抓同一固定窗口，无游标可丢。判断写UTF-8 decisions.json，经 `stage --run <run> --input <文件>` 自动保留原字段/来源、按messageIndexes生成消息依据及方向、登记实际核对；`finish --run <run>` 从固定候选完成合并与同ID读回。不再写临时候选拼接脚本。事项现状用 `fields.detail` 整段改写（两句以内），不用 `appendDetail` 追加经过。JSON及CLI明确UTF-8，回归覆盖C/ASCII语系完整流程。
5. **同步到两个远端**（用户要求每次修复都同步）：`git add -A && git commit`，再 `git push origin main && git push github main`。
   - `origin` 是内部 Gitea，`github` 是公开仓库 https://github.com/thinkingaboutzuy-nara/don-t-forgot ，地址见 `git remote -v`。
   - 提交身份已在本仓库设为 GitHub 账号的 noreply 信箱，不要改回公司信箱。
   - **公开仓库**：不要提交内部服务器地址、账号 ID、聊天内容或业务事实；这些只放在 `config.json`、`整理规则.md` 或本机记忆里。
   - 提交前用 `git status` 确认没有 `config.json`、`整理规则.md`、`work/` 等本机内容；这些由 `.gitignore` 排除，不要强行加入。
   - 改了 `config.json` 的字段时，同步更新 `config.example.json`。

日常整理不改这里的任何文件（见 `整理规则.md` 的边界）。

## 当前状态（2026-10-23）

- 2026-10-21 已完成长期化改造：
  - 迁到本目录；源码统一为一份
  - 定时任务改为每轮新开对话，并从每次全量回扫改为增量（每周一完整回扫，2026-11-02 起只回扫 7 天、只读相关的群）
  - 新增完成/忽略理由与完成动画、待确认分组（7 天无进展自动收起）、等回复天数、到期前 15 分钟通知、“交给 Codex”按钮、30 天封存
- 2026-11-02 起只看钉钉：不再读写日报平台；只来自日报平台的事项（来源都是 `report`）浮窗不显示、`--open` 不列出、必需核对不再有 `report`。旧数据里的 `reportTodo` 字段保留兼容。浮窗底部原本的“整理日报”按钮已于 2026-10-28 移除，改为“整理记录”。
- 2026-10-23 完成开发计划五项：稍后到点通知（可“完成”或“再推 1 小时”）、早上摘要、等回复满 3 天“催一下”与一次提醒、自己改期限（`dueOverride`）、ⓘ 里的通知开关与更新日志；点通知会定位到卡片。
- 自动派发已停用，改为浮窗按钮由用户发起。此前已派发的事项（Holy蟹 `dingtalk-todo-58113415434` 等）保留 `dispatch` 字段，整理时继续核对其进度。
- 旧路径 `Codex/2026-10-20/i-ll-start-by-loading-the/outputs/钉钉待办` 是指向本目录的链接，旧对话里的引用仍可打开。
