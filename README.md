# cao-lab-writing

课题组（控制科学与工程方向）科研训练与中英文论文写作 Agent Skill，覆盖文献检索与方向建立、控制领域工程化论文精读、英文顶刊写作规范（IEEE TAC / Automatica / IEEE Transactions）、中文控制期刊与硕士学位论文规范，以及初稿提交前自动化自查。

## 一键安装（发给你的 AI Agent 即可自动安装）

直接复制下面整段话发给你的 AI Agent（Antigravity / Codex / Claude Code 等），它会帮你自动克隆并配置好：

```text
请帮我安装课题组技能 cao-lab-writing，步骤如下：
1. 将公开仓库 https://github.com/V-luckyy/cao-lab-writing.git 克隆到合适位置（如 ~/skills/cao-lab-writing；如果目录已存在且是该仓库，则执行 git pull 更新，不要覆盖或删除其他无关文件）。
2. 自动检测我当前使用的工具（Antigravity: ~/.gemini/skills/、Codex: ~/.codex/skills/、Claude Code: ~/.claude/skills/；若不确定，先问我安装到哪个工具），将 cao-lab-writing 链接（Linux/macOS 用软链接 ln -s，Windows 用目录联接或复制）到对应的 skills 目录下（目标已存在时先提示我，不要直接删除）。
3. 核验目标目录中已存在 SKILL.md、references/（01–08）和 scripts/check_manuscript.py，并告诉我安装路径以及后续如何更新。
```

## 目录结构

```text
cao-lab-writing/
├── SKILL.md                               # 核心入口、交互总则与十条写作红线
├── references/
│   ├── 01_search_and_direction.md         # 文献检索七步法、研究地图与方向确立
│   ├── 02_paper_reading_and_gap.md        # 控制论文六站（+⑦）工程化带读与 Research Gap 挖掘
│   ├── 03_writing_standards.md            # 结构、数学符号、假设、定理、图表、时态与 LaTeX 规范
│   ├── 04_lab_top_journal_style.md        # 顶刊真实写作风格与高复用句式范式
│   ├── 05_presubmission_checklist.md      # 英文初稿提交导师前五维自查与 Agent 审稿流程
│   ├── 06_english_writing_ref.md          # 通用科技英文结构与高频动词参考
│   ├── 07_chinese_writing_standards.md    # 中文论文（控制期刊 & 硕士学位论文）规范、差异与自查
│   └── 08_zh_to_en_translation.md         # 中文初稿转课题组顶刊英文翻译规范（术语锁定、句法重构与语义保真）
└── scripts/
    └── check_manuscript.py                # 纯 Python 标准库中英文初稿静态自检脚本
```

## 手动安装

本仓库为公开仓库，可直接克隆使用：

```bash
# 克隆仓库
git clone https://github.com/V-luckyy/cao-lab-writing.git
```

按你使用的 AI 工具，将仓库目录复制到对应 Skills 目录（或建立软链接，方便后续 `git pull` 更新）：

- **Antigravity**：`~/.gemini/skills/cao-lab-writing`（或项目内 `.gemini/skills/cao-lab-writing`）
- **Codex**：`~/.codex/skills/cao-lab-writing`
- **Claude Code**：`~/.claude/skills/cao-lab-writing`

软链接示例（推荐）：

```bash
ln -s /你的路径/cao-lab-writing ~/.codex/skills/cao-lab-writing
```

## 日常更新

```bash
cd /你的路径/cao-lab-writing && git pull
```

## 常用开场白示例

- **确立方向 / 查文献**：「我刚进组，导师给了方向『网络攻击下 Markov 跳变系统的滑模控制』，帮我用 `cao-lab-writing` 搭第一版研究地图和核心文献清单。」
- **工程化精读论文**：「用 `cao-lab-writing` 带我读这篇论文 `<PDF 路径>`，不要用比喻，按工程逻辑一步步讲。」
- **初稿自查 / 改稿（英文）**：「用 `cao-lab-writing` 检查一下我的 `main.tex` 初稿，先跑自检脚本再像审稿人一样给修改建议和改写句子。」
- **初稿自查 / 改稿（中文期刊或硕士学位论文）**：「用 `cao-lab-writing` 按中文硕士学位论文规范检查我的 `chap01.tex`，重点帮我去掉翻译腔、统一术语并查标点与公式格式。」
- **中文初稿转英文投稿**：「用 `cao-lab-writing` 把这段中文初稿翻译成符合课题组顶刊风格的英文，注意专业术语全篇统一、按英文学术句式地道重构且不改变原意与实验边界。」

## 单独运行初稿自检脚本

仅依赖 Python 3 标准库（无第三方包），支持自动识别中英文，且对同类提示（>3 处）自动聚合防刷屏：

```bash
python3 scripts/check_manuscript.py <你的稿件.tex/.md/.txt>
# 传入 main.tex 会自动递归展开 \input/\include 并检查跨章一致性（加 --no-follow 可仅扫单文件）
# 强制指定中文、展开全部行号并导出 JSON 报告：
uv run scripts/check_manuscript.py <你的中文稿件.tex> --lang zh --verbose --output report.json
```

脚本刻意聚焦 **A 类确定性形式规则**（中英文标点双向误用与标点前后空格、`\ref`/`\eqref`/`\cite` 引用格式与空格一致性、未闭合 `$`、专有名词/缩写/标题大小写一致性、缩写重复定义及定义后复用全拼、术语译名与「等/等人」混用、硬拼写/硬语法错、`\mathrm{diag}` / `--` / `\ldots` / LaTeX 空行拆句与换段、摘要格式与缩写独立性），力求极低误报。

> 提示：凡依赖上下文语义的判断（如 `=` 是定义还是赋值、程度词是否已有量化支撑、公式叙事连贯性、文献流水账、AI 腔、去翻译腔、Remark 价值与推导严谨性）均由 Agent 结合 `references/05_presubmission_checklist.md`（英文）或 `references/07_chinese_writing_standards.md`（中文）完成语义审稿。
