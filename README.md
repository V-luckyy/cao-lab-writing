# cao-lab-writing

课题组（控制科学与工程方向）科研训练与英文论文写作 Agent Skill，覆盖文献检索与方向建立、控制领域工程化论文精读、顶刊写作规范（IEEE TAC / Automatica / IEEE Transactions）与初稿提交前自动化自查。

## 目录结构

```text
cao-lab-writing/
├── SKILL.md                               # 核心入口、交互总则与十条写作红线
├── references/
│   ├── 01_search_and_direction.md         # 文献检索七步法、研究地图与方向确立
│   ├── 02_paper_reading_and_gap.md        # 控制论文六站（+⑦）工程化带读与 Research Gap 挖掘
│   ├── 03_writing_standards.md            # 结构、数学符号、假设、定理、图表、时态与 LaTeX 规范
│   ├── 04_lab_top_journal_style.md        # 顶刊真实写作风格与高复用句式范式
│   ├── 05_presubmission_checklist.md      # 提交导师前五维自查与 Agent 审稿流程
│   └── 06_english_writing_ref.md          # 通用科技英文结构与高频动词参考
└── scripts/
    └── check_manuscript.py                # 纯 Python 标准库初稿静态自检脚本
```

## 快速安装（组内成员）

> 本仓库为私有仓库，首次拉取前请联系管理员添加你的 GitHub 账号为 Collaborator，并确保已登录 GitHub（SSH 或 `gh auth login`）。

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
- **初稿自查 / 改稿**：「用 `cao-lab-writing` 检查一下我的 `main.tex` 初稿，先跑自检脚本再像审稿人一样给修改建议和改写句子。」

## 单独运行初稿自检脚本

仅依赖 Python 3 标准库（无第三方包）：

```bash
python3 scripts/check_manuscript.py <你的稿件.tex/.md/.txt>
# 或使用 uv，并导出 JSON 报告：
uv run scripts/check_manuscript.py <你的稿件.tex> --output report.json
```

脚本会检测夸张词、空泛 AI 腔、第一人称单数 `I`、分析类 `We`、冗余连接词、常见中式搭配、文献流水账、`diag` 正体、`\triangleq`、省略号位置、范围短横线、段首孤立公式、摘要与正文缩写独立性及参考文献数量提示。

> 提示：脚本仅做规则初筛，论证逻辑、公式推导严谨性与图表归因仍需结合 `references/05_presubmission_checklist.md` 完成审查。
