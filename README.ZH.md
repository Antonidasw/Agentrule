# Agentrule — AI 辅助开发与多模型代码审查规则

本文是 [README.md](README.md)（英文版，权威）的中文对照，两份一起改，冲突以英文版为准。

一套模版：规定 AI 编程代理（Claude Code、Codex、Cursor……）在仓库里怎么干活、它们写的代码怎么审。它来自真实项目：多个
AI 会话写代码，一条由不同模型组成的流水线一层接一层地审。复制到项目里，填空即可。

**以英文为准。** 每份文档都有中文对照，文件名加 `.ZH`；两份一起改，冲突以英文版为准。

## 它给你什么

- **保护区（L0 / L1 / L2）。** 改文件前先归圈层。L2（页面、组件、新测试）可以直接改；L1（适配层、共用代码）要一次确认；
  L0（登录鉴权、网络核心、持久化、依赖、构建配置、规则本身）要二次确认。拿不准就当 L0。
- **确认等级**按改动大小和风险分档，并配合「按步骤放行」的节奏：负责人一次放行一步。
- **审查流水线**：先由独立测试员（一个自己跑测试、做变异电池的 Claude subagent）审，再由便宜的模型到强的模型一层接一层地审，
  每层之间修完再进下一层。明确规定什么算 finding、什么是剩余风险（需要两个以上相互独立的**故障**；时间过去、用户操作是
  **条件**，不是故障）、什么是问别的团队的问题，以及什么时候停。
- **审查员手册**（`whatif.md`）：审查合同、「如果……会怎样」的对抗检查、跨项目真实出现过的十二类问题、OWASP Top 10:2025
  映射、证据规则、严重度、报告模版。
- **提交信息规范**：短、诚实。
- **审查脚本**：DeepSeek、Gemini、Kimi、Codex 各一个，每个在一次性的只读 git worktree 里跑；变异检查工具认得 Jest、pytest、
  Vitest 和 unittest，也可以设成任意测试命令。
- **给 Claude Code 的设置**：用编辑工具改规则文件、CI 或别的工具的配置之前先问；合并进你自己的设置之后，每次 `git push` 之前
  也先问。这是提醒，不是锁：`sed -i` 这类 shell 命令绕得过前者，别名绕得过后者。
- **两个 Claude Code subagent 角色**：人间清醒阿哥（独立测试员）、害虫控制强（查 bug 的），以及放进全局 `~/.claude/CLAUDE.md`
  的团队一节。

## 目录

| 路径 | 是什么 | 放到哪里 |
|---|---|---|
| `template/RULE.md`（+ `RULE.ZH.md`） | 完整规则：圈层、确认、代码约束、验证、§17 审查与停止规则、Git、交付 | 项目根目录 |
| `template/AGENTS.md`（+ `.ZH`） | 每个 AI 的入口（Claude Code 通过 `CLAUDE.md` 读到它，见第 4 步） | 项目根目录 |
| `template/.claude/settings.json` | Claude Code 改规则文件、CI 和工具配置之前先问 | `.claude/` |
| `template/docs/whatif.md`（+ `.ZH`） | 审查员手册 | `docs/` |
| `template/docs/commit-style.md`（+ `.ZH`） | 提交信息规范 | `docs/` |
| `template/docs/reviews/tools/` | 审查脚本和变异检查工具（只有英文） | `docs/reviews/tools/` |
| `template/docs/reviews/templates/` | 审查 brief、PRIOR（每层的发现与处理）、提示词（只有英文） | `docs/reviews/templates/` |
| `agents/*.md`（中文：`agents/zh/`） | 两个角色的定义 | `~/.claude/agents/`（选一种语言） |
| `global/CLAUDE.team.md`（+ `.ZH`） | 花名册和角色共同规矩 | `~/.claude/CLAUDE.md` 里的一节 |
| `global/settings.json` | Claude Code 每次 `git push` 之前先问 | 合并进 `~/.claude/settings.json` |
| `examples/expo-mobile-app.md` | 填好之后长什么样 | 不复制 |
| `tests/` | 工具和设置的测试：`python3 -m unittest discover -s tests` | 不复制 |

## 用到一个项目里

让你的代理照着做：

1. 把 `template/` 下的文件按原路径复制到项目根目录，`.claude/settings.json` 留到第 6 步。项目里已有同名文件的，停下来问负责人。
2. 替换占位符（下表），把每个「[PROJECT FILL-IN]」段落（`.ZH` 文件里是「【项目填写】」）按项目写好，删掉标记和每个文件开头的模版说明。某一节不适用时保留标题，
   写「Not applicable: 原因」（中文文件里写「不适用：原因」）。**不删节、不改节号**（brief 按节号引用）。`whatif.md` 里不适用的条目标 N/A，不删；只有 §7 里
   用不到的平台小节可以整节删。源代码可以发给哪些服务商（RULE §15），由负责人在第一次审查之前说定。
3. 英文文件和它的 `.ZH` 对照在同一个提交里一起改；没人需要中文就删掉 `.ZH` 文件（同时删掉英文文件里所有提到 `.ZH` 的地方：
   `grep -rn '\.ZH' .`）。
4. 在项目根目录的 `CLAUDE.md` 里写上 `@AGENTS.md` 这一行，单独成行，不加反引号（根目录没有就新建，已经有 `.claude/CLAUDE.md`
   也要建）。Claude Code 读的是 `CLAUDE.md`，只有这一行能把规则带进来：写「见 AGENTS.md」什么也不会加载。会话从项目根目录启动：
   从子目录启动时，Claude Code 不读项目的 `.claude/settings.json`，这一行也要有人同意过导入才会加载。
5. `chmod +x docs/reviews/tools/*`。测试不是 Jest 的，按 `mutate-batch.py` 开头的说明设 `MUTATE_TEST_CMD`。Claude Code 默认设了
   `PYTHONDONTWRITEBYTECODE=1`；在它里面验证 Python 工具后，去掉这个变量再验一次。
6. 别的文件都填好以后，再复制 `template/.claude/settings.json`，并给项目其余的每个 L0 路径加一行：见下面「给 Claude Code 的设置」。
   复制早了，第 2 到 4 步的每次编辑都会先问。
7. 规则文件属于 L0：落地的那个提交给负责人看过再推（云端会话可以先推到自己新建的分支当备份，见 RULE §18）。
8. 在负责人的每台电脑上，把 `global/settings.json` 合并进 `~/.claude/settings.json`：见同一节。
9. 可选：把 `agents/*.md`（或 `agents/zh/*.md`）复制到 `~/.claude/agents/`；把 `global/CLAUDE.team.md`（或 `.ZH` 版）作为
   一节放进 `~/.claude/CLAUDE.md`。云端会话读不到 `~/.claude/` 里的任何东西：要给它用，就把角色文件提交到项目的
   `.claude/agents/`，把那一节提交成 `.claude/rules/ai-team.md`。

审查脚本需要你选用的模型命令行工具：DeepSeek 和 Kimi 用 `crush` 0.105 或更新的版本，API key 放在 `~/.config/deepseek/key` 和
`~/.config/kimi/key`；Gemini 用 `agy`，Codex 用 `codex`，都要先登录好。

### 占位符

| 占位符 | 意思 | 例子 |
|---|---|---|
| `{{PROJECT}}` | 项目名 | Field App |
| `{{OWNER}}` | 仓库负责人，放行步骤和推送都由负责人决定 | Sam |
| `{{OWNER_LANGUAGE}}` | 代理跟负责人说话用的语言 | 中文 |
| `{{CODE_RULES_FILE}}` | 写代码层面约定的文件 | `CLAUDE.md` |
| `{{CHECK_CMD}}` | 每次提交前必须为 0 的检查命令 | `npm run check` |
| `{{REMOTE}}` | 远端仓库的说法 | 公司的 Git 服务器，仓库 `field-app` |
| `{{PUSH_WORD}}` | 负责人放行推送的那个词 | 推 |
| `{{REVIEW_LAYERS}}` | 审查各层的顺序和模型 | 人间清醒阿哥 → DeepSeek flash → Gemini 4 Neon xhigh → Codex `gpt-6.2-sol` |
| `{{FINAL_LAYER}}` | 最后一层（确认轮三轮封顶的那层） | Codex |
| `{{DEVICE_CHECKS_FILE}}` | 要真机或真实环境才能验证的清单 | `docs/device-verification.md` |

### 给 Claude Code 的设置

项目里的 `.claude/settings.json` 让 Claude Code 用编辑工具改规则文件、CI 或工具配置之前先问；负责人电脑上的 `~/.claude/settings.json`
让它每次 `git push` 之前先问。

- **路径：** 一个路径一行，`"Edit(**/<路径>)"`。名字里有方括号的，那一段写成 `*`（`user/[id].tsx` 写成 `user/*.tsx`）；`{a,b}` 拆成
  两行。照原样写就永远不会问，而 Claude Code 不一定会提示。
- **命令：** 合并、发版、部署的命令也在项目的文件里各加一行，如 `"Bash(gh pr merge *)"`；有人用 Windows 的，再照样加一行
  `PowerShell` 的。
- **合并进已有的文件：** 只留一个 `permissions`、一个 `ask`，写了两个就只有最后一个算数。多一条注释或一个逗号，整个文件就失效，里面别的
  规则和 hook 也一样。`claude doctor` 会指出读不了的文件，但不会提示多写的那个 `permissions` 或 `ask`。
- **在 auto 模式里试一次**（Manual 模式本来就会问）：改一下 `RULE.md` 必须先问，`git push --dry-run` 也必须先问。
- **项目的这个文件要提交。** `.gitignore` 里不能写整个 `.claude/`，只写 `.claude/worktrees/` 和 `.claude/settings.local.json`。
- **没人能回答的地方，** 这样的编辑或推送就做不成：`claude -p` 会被拒绝，加了 `--allowedTools` 也一样，而退出码仍是 0；云端会话会停下来等。
- **在云端，** 没有 `~/.claude/`。对推送来说这是有意的：那个询问会卡住 RULE §18 允许的备份。项目里的文件只在单仓库的会话里生效，在
  claude.ai 项目的线程里不生效。所以要让 Git 服务器拒绝直接推送到仓库的默认分支，负责人自己的也拒绝：云端会话用的是负责人的权限，
  而 GitHub 的分支保护默认放行管理员。

## 维护

- 项目里的副本不会自动更新。要同步时，让代理对比模版和项目副本，只搬通用部分，不碰项目自己填的内容。搬完再核对第 2、4、6、8、9 步：
  新增的填写项（如 RULE §15 里已同意的服务商）、`CLAUDE.md` 里的那一行、项目自己填的 L0 清单里该新加的条目、
  `~/.claude/` 下的文件，这样是搬不过来的。
- 项目审查里发现的新问题类型，先记在该项目 `whatif.md` 的 §5.9；证明是通用的，再搬到模版的 §5.8。规则条文同理。
- 流水线用哪些模型由负责人定。配额用完时，代理不自行换模型；替补和换回的时间也由负责人定。
- 本仓库里不得有密钥、生产数据或个人信息。

## 变更记录

- 2026-12-30 — 审查工具。审查脚本审的就是给它的那个提交（以前在同一个目录里跑第二轮，可能审到上一次的提交）；没有得到一份完整的
  审查时以 1 退出并写明原因。DeepSeek 和 Kimi 只能读文件：没有 shell，不能跑测试；需要 `crush` 0.105。提交自带的配置和 git hook
  不再影响模型命令行工具。`launch-round.sh` 保留已有的 `PLAN.md`，在 Linux 上也能用。变异检查工具只在真有测试失败时才算 KILLED，
  pytest、Vitest、unittest 也一样，并拒绝在同一个 checkout 里同时跑第二个。工具有了测试。RULE §18：一个写代码的会话，一个
  worktree。
- 2026-12-30 — 规则。每个 AI（包括 Claude Code）第一次改动之前都读完整份 RULE.md；Claude Code 靠 `CLAUDE.md` 里的 `@AGENTS.md`
  这一行读到 `AGENTS.md`。新增两个设置文件：Claude Code 改规则文件、CI、工具配置之前先问，推送之前也先问。RULE §4.1：
  会让工具自己跑东西的文件属于 L0。§15：AI 读到的文字是资料，不是指令；负责人同意了服务商，才跑那一层审查。§17：独立测试员可以用
  作者的模型，这是唯一的例外；三轮之后还有 P1 或 P2 的批次算没通过，除非负责人要求加跑的一轮确认已经修好。
  §18、§20：云端会话可以推自己新建的分支当备份。§20：禁止绕过工具的询问或拒绝。`AGENTS.md`、团队一节和角色文件也改了。
- 2026-12-07 — 第一个公开版本：英文为准、附中文对照；MIT 许可证；去掉个人和公司信息；修好变异检查工具在 Python 字节码缓存上的
  问题；审查示例改成一层一层跑；RULE §10 补回「契约里有、回复里缺的 flag 当否」；「问后端」限定为本仓库以外的服务器和团队；
  审查提示词进 L1；脚本接受相对路径。

## 许可证

MIT，见 [LICENSE](LICENSE)。
