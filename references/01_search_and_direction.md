# 文献检索与研究方向建立（Agent 执行手册）

当新入组同学只拿到一个模糊主题或大方向，不知道从哪查文献、怎么看清领域或如何锁定选题时，Agent 遵循本手册**主动代为拆解、检索、分层并产出第一版研究地图**，不向用户抛出一堆检索术语细节问题。

---

## 1. Agent 启动策略（少提问，先产出）

- 如果用户只给了一个中文大方向（例如「通信受限下的无人车编队控制」或「网络攻击下 Markov 跳变系统滑模控制」），**不要追问**“你想用哪些英文同义词 / 哪个数据库 / 检索运算符怎么写”。
- Agent 直接完成：四维问题拆解 → 英文同义词簇与检索式 → 三轮检索策略（若当前环境具备 `literature-search-openalex` 等学术检索工具则直接执行真实查询；下载合法全文时调用 `paper-finder`） → 输出第一版**研究地图**和 **A/B/C 文献清单**。
- 完成后只用 1 句大白话确认方向是否贴合（例如：「我先按以上 3 个子方向搭出了第一版研究地图，你目前更偏理论分析还是带具体物理场景仿真，或者有导师已经指定的种子论文发我吗？」）。

---

## 2. 检索必须回答的 5 个核心问题

检索的终点不是塞满 PDF 的文件夹，而是一张能回答以下 5 个问题的研究地图：
1. **领域**：这个方向具体研究什么对象与问题？
2. **进展**：已经解决了哪些成熟情形？
3. **方法**：主流方法体系分哪几类？
4. **团队**：哪几个课题组在持续深耕该方向？
5. **缺口**：在哪些现实约束或强假设下还存在明确不足？

> **信息源分工硬规则**：通用搜索引擎与 AI 仅提供线索与术语入口；**正式文献、作者机构、卷期页码与引用关系必须回到学术数据库**（如 OpenAlex、IEEE Xplore、ScienceDirect、Web of Science、Google Scholar、SpringerLink）核验，严禁凭记忆编造文献或 DOI。

---

## 3. 文献检索七步法（Agent 标准化工作流）

按顺序推进，每一步产出清晰可见的中间结果：

### 第 1–2 步：四维拆解问题 + 构建同义词簇
绝不把中文题目直译成一个孤立英文词去搜，必须拆解为 4 个维度并补齐控制领域高频同义表达：

| 维度 | 界定内容 | 控制领域典型同义词簇示例 |
| :--- | :--- | :--- |
| **System（研究对象）** | 研究什么被控系统？ | `Markov jump systems` / `Markovian switching` / `sampled-data systems` / `autonomous vehicles` / `vehicle platoon` |
| **Problem（核心问题）** | 要实现什么性能或应对什么异常？ | `stabilization` / `finite-time control` / `formation control` / `tracking` / `state estimation` / `security control` |
| **Method（核心方法）** | 拟采用或调研哪类控制/调度思想？ | `sliding mode control` / `event-triggered` / `event-based` / `self-triggered` / `adaptive gain-scheduling` / `scheduling protocol` |
| **Constraint & Scenario（约束场景）** | 在哪些网络或物理非理想条件下？ | `deception attacks` / `DoS attacks` / `fading channels` / `randomly perturbed sampling` / `packet dropout` / `bandwidth constraint` |

### 第 3 步：三轮由宽到窄的检索式迭代
- **运算符原则**：跨维度用 `AND` 收窄、同义词簇内用 `OR` 扩展、固定短语加 `" "`、词形变化慎用 `*`、尽量少用 `NOT` 防止误杀。
- **三轮节奏**：
  1. **第一轮（摸领域，宽）**：仅组合核心对象 + 问题，确认领域真正在用的规范术语。
  2. **第二轮（找核心，适度收窄）**：加入核心方法，锁定顶刊综述、高影响代表作与核心团队。
  3. **第三轮（找缺口，窄而准）**：叠加具体网络约束/攻击/随机性条件，聚焦到自己的潜在选题边界。

### 第 4–6 步：综述 → 种子论文 → 双向追引 + 追团队
1. **先锁定 1–3 篇高质量综述**：快速抽取问题分类、方法谱系、发展阶段与公开的 Open Problems（综述只给全景，不替代原始论文细节）。
2. **挑选 3 类种子论文（Seed Papers）**：
   - 经典奠基论文（基础模型、核心定义与理论源头）；
   - 代表性顶刊论文（**优先 IEEE TAC、Automatica、IEEE Transactions**，看清成熟证明范式与评价标准）；
   - 近 2–3 年最新顶刊工作（高引用 ≠ 最值得读，新论文引用低但最贴近当前问题与最新约束）。
3. **双向引用追踪**：
   - **Backward Search（查 References）**：找出反复被引用的基础模型与早期方法；
   - **Forward Search（查 Cited by）**：看后续工作新增了哪些约束、改进了哪些假设或提出了什么新算法。
4. **追踪核心团队**：沿 `相关论文 → 作者 → 课题组 → 持续研究主线 → 合作网络` 找出 3 个左右长期产出该方向的稳定团队。
   - **SMC 方向代表性种子学者参考**：`V. I. Utkin`, `L. Fridman`, `Xinghuo Yu`, `M. V. Basin`, `Weixin Zheng`, `Ligang Wu`, `Xinggang Yan`, `Xiaojie Su`
   - **NCS（网络化控制系统）方向代表性种子学者参考**：`W. P. M. H. Heemels`, `E. Fridman`, `Qing-Long Han`, `Peng Shi`, `H. R. Karimi`, `Lixian Zhang`, `Ming Liu`
   - *(以上学者仅作新生检索经典奠基与前沿工作的高效学术入口，检索时按相关性与时效性客观筛选。)*

### 第 7 步：建立三种视图的研究地图
**严禁按论文编号整理流水账**（Paper 1 做了什么，Paper 2 做了什么），必须围绕**问题结构**组织研究地图：

1. **演进时间线**：`基础问题 → 引入新约束 → 方法扩展 → 通信/随机/安全耦合 → 学习或优化联合设计 → 当前开放问题`。
2. **方法—问题覆盖矩阵**：行放约束/问题（如不确定性、通信约束、随机采样/切换、网络攻击、故障），列放方法（如鲁棒、滑模、自适应、事件/自触发、调度协议、优化协同），依据实际查到的论文填入文献标识，直观暴露研究密集区与真实空白。
3. **领域结构总图**：围绕中心 `Research Topic` 汇总五大块：`Problems`、`Methods`、`Key Papers`、`Leading Groups`、`Open Questions`。

---

## 4. A / B / C 文献分层与留痕

按 **相关性（Relevance）、质量（Quality）、影响力（Influence）、时效性（Recency）** 四维筛选，帮用户把查到的文献直接分为三层：

- **A 类｜必须精读（3–5 篇）**：直接支撑当前拟研究问题的顶刊论文（优先 IEEE TAC / Automatica / IEEE Transactions），进入精读与重推阶段。
- **B 类｜核心参考（10–15 篇）**：用于搭建综述分类框架、比较不同方法假设与边界。
- **C 类｜扩展文献（按需调用）**：背景补充、特定引理工具或仿真对象参考。

### 检索留痕与文献库建议（Agent 自动生成记录表）
每次帮用户检索后，顺手给出一张可复现留痕表，方便后续写论文和回溯：

| 日期 | 数据库 | 检索式 | 命中量 | 保留论文（A/B/C） | 新发现关键词 |
| :--- | :--- | :--- | :--- | :--- | :--- |

推荐在 Zotero / EndNote / Mendeley 中按**主题建 Collection**，并用四类可交叉标签管理：
- 方法：`sliding-mode` / `event-triggered` / `self-triggered` / `gain-scheduling`
- 问题：`attack` / `packet-loss` / `fading` / `random-sampling` / `switching`
- 状态：`to-read` / `reading` / `core` / `finished`
- 角色：`review` / `seminal` / `baseline` / `competitor`

---

## 5. 从想法到可推进选题的阶段产物清单

协助新生把方向落地到具体课题时，确保每个阶段都沉淀可检查产物，避免只停留在“看了很多论文”：

| 阶段 | 核心产出 |
| :--- | :--- |
| **方向启动** | 1 个明确研究主题 + 3–5 组关键词簇 + ≥2 组检索式 + 1–2 篇综述 + ~10 篇核心论文 + 3 个核心团队 + 第 1 版研究地图 |
| **问题界定（Idea）** | 明确的研究问题说明（区分研究对象与研究问题，过「重要 / 新意 / 可行 / 可验证」四关） |
| **数学建模（Model）** | 完整系统方程、约束模型与精简前提说明 |
| **方法与推导（Method）** | 控制器/协议设计、定理推导与求解算法 |
| **验证与结果（Simulation）** | 公平对照仿真与量化结果图表 |
| **成文（Paper）** | 符合课题组规范的完整初稿 |

### 选题价值与目标期刊定位双维判据（Novelty + Solid）

评估一个选题是否具备冲击顶级期刊的潜力，从两个维度把关：
1. **Novelty（创新性）**：优先瞄准「已有重要问题但现有方法解决不了」或「尚未充分研究的现实多约束耦合问题」（多维创新冲击顶刊 / IEEE Transactions，避免简单局部修补）；可从 *IEEE TAC*、*Automatica* 近期新问题中提炼切入思路。
2. **Solid（扎实度）**：理论分析与方法设计具备足够深度（sufficient depth），而非轻易可做的平凡推广（extension is not too easy）。
3. **顶刊侧重参考**：*IEEE TAC* 长文尤重理论扎实度与深度（solid），*Automatica* 极重核心思想与建模的新颖性（novel）。
