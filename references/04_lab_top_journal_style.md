# 课题组顶刊写作风格与高复用范式（IEEE TAC / Automatica / IEEE Transactions）

本手册提炼自课题组在 **IEEE Transactions on Automatic Control**、**Automatica** 及 **IEEE Transactions on Cybernetics** 等控制领域顶刊发表的多篇代表作，供 Agent 在起草、改写与润色英文论文时直接对齐课题组的真实结构与表达风格。

---

## 1. Abstract 五步模板（目标长度：120–180 词，一般现在时为主）

标准 5 步信息流：
1. **研究问题与系统约束**：
   > `This article investigates/addresses the [控制方法，如 sampled-data sliding-mode control (SMC)] problem for a class of [系统类型，如 uncertain / Markovian jump systems] with [不确定性/扰动], where [网络约束/攻击特征].`
2. **建模转化或核心控制器构造**：
   > `By applying the [核心变换/方法，如 coordinate transformation and input delay techniques], the underlying system with [随机/采样特征] is converted into [可分析模型].`
3. **理论充分条件（核心结果）**：
   > `With the aid of [Lyapunov 泛函/分析工具], a sufficient condition is established to ensure the [稳定性/有界性指标，如 mean-square exponential ultimate boundedness (MSEUB)] of the resultant closed-loop system and the [可达性/性能指标].`
4. **优化问题与求解算法（若含优化协同设计）**：
   > `Furthermore, an optimization problem is formulated with the objective of simultaneously achieving [性能指标 1], [指标 2], and [指标 3], and a [优化算法，如 genetic algorithm / improved differential evolution algorithm] is utilized to solve such an optimization problem.`
5. **物理算例验证收束**：
   > `Finally, the proposed [控制方案] is illustrated through simulation studies on [具体物理对象，如 a mobile robot / DC chopper circuit / single-link robot-arm model].`

---

## 2. Introduction 漏斗、挑战清单与贡献写法

### 2.1 文献分类综述、同义替换与动机锚定（统一现在完成时 + 被动为主）
- **引出研究热度与背景**：
  - `... has received / gained / drawn / attracted considerable research interest / attention due to its successful application in both academia and industry.`
  - `An ever-increasing / growing amount of research attention has been devoted to ...`
  - `... has become an emerging research frontier in the past few decades.`
  - `As such, ... technique has come into being for its distinctive advantages in dealing with ...` / `... serves as an ideal candidate for ...`
  - `To date, the analysis and synthesis issues have been investigated for systems experiencing various ... phenomena.`
  - `Up to now, the [方法] problems have been extensively investigated for a variety of systems, including [类别 1] [X], [类别 2] [Y], and [类别 3] [Z].`
- **避免重复的同义多样性替换**：
  - 系统与约束连接：`system with / under / subject to / experiencing / in the presence of ...`
  - 采样发生动词：`sampling occurs / happens / undergoes ...`
  - 状态/输出分量表述：`individual component of the state/output`、`different measurement components`、`the $i$th measurement component`
  - 专用控制律：`dedicated SMC law` / `specified SMC law`
- **指出具体研究缺口并显式标出动机**：
  - `The assumption is, however, likely to be violated / ignored in the case of ...`
  - `... is no longer applicable to ...` / `(*) distinguish themselves from (**) in ...`
  - `... has received very little attention due mainly to the mathematical complexity.`
  - `Unfortunately, when it comes to the [关键约束 A] issue (especially [具体情形]), the corresponding results have been very few, let alone the investigation further complicated by [关键约束 B].`
  - `Unfortunately, when it comes to [具体问题], some important issues still remain open.`
  - `As such, it is of both theoretical importance and practical significance to look into how [约束/现象] affects the overall control performance, which constitutes the first motivation of the current investigation.`
  - `Though the dynamics analysis for [领域] has been a rather active topic, the [具体问题] still remains less investigated, which constitutes another motivation for this article.`
  - 衔接缺口与本文目标：`This article aims to narrow / shorten such a gap by dealing with ...`

### 2.2 标志性「动机 → 三大挑战 → 三条贡献」与高阶难点句式
适用于与高水平控制顶刊对齐的清晰论证接口：

- **多种自然过渡开场**：`Motivated by the above discussion,` / `Summarizing the above discussion,` / `Based on the above discussion,` / `In accordance with the aforementioned considerations,`
- **从简单介词短语升级为高阶定语从句（突出技术难度）**：
  - 普通写法：`... for discrete-time systems with [约束 1] and [约束 2].`
  - 升级写法：`In this paper, we endeavor to devise a ... for a general class of discrete-time systems that encompasses the complexities brought from [约束 1] and [约束 2].` *(注：`endeavor to + v.`，而 `be devoted to + n./v.-ing`)*
- **描述多因素耦合带来的数学难点（高频黄金句式）**：
  - `Due to the intricate couplings among [因素 1，如 communication protocols], [因素 2，如 cyber-attacks], and [因素 3，如 state saturations], it is mathematically difficult to pin down the boundedness of ...`
  - `With many kinds of [方法/规则] in hand, it is non-trivial to justify the proper one that facilitates the algorithm development and the subsequent performance assessment.` *(善用 `facilitates` 表达“便于”，用 `non-trivial` 克制表达“重要且不易”)*
  - `It is worth noticing that the addressed problem is by no means straightforward due mainly to the technical challenges identified as follows: ...`
  - `The fundamental difficulties encountered in ... lie in the following two aspects: ...`
  - `A natural yet fundamental research topic is to develop ..., which is deemed to be a fairly challenging topic with the following essential difficulties: ...`
- **网络约束、攻击与采样转时滞常用表述**：
  - 采样转时滞：`By converting the sampling periods into bounded time-delays, the problem of ... amounts to solving the ... problem for a class of stochastic systems with multiple bounded time-delays.`
  - 性能退化与发散：`A crucial issue is that the variation of sampling periods may drastically deteriorate the desired performance of the controlled system.` / `Such a phenomenon, if not properly considered, is likely to result in performance degradation or even algorithm divergence.`
  - 通信减负：`In order to prevent data collisions and alleviate the communication overhead for the shared network with limited resources, ...`
  - 攻击与概率建模：`The multiple attacks launched by adversaries, which take place in a random manner, ... hijack and falsify the measurement outputs (or control commands).` / `The random occurrences of ... are characterized by a series of Bernoulli-distributed stochastic variables with known probability distributions.` / `The occurrence of measurement outliers would pose serious threats to system reliability.`
- **三大挑战（疑问句式，极利于审稿人抓住难点）**：
  > `Motivated by the above discussion, we aim to address the [控制问题] for a class of [系统] subject to [约束/攻击]. Along with its theoretical importance and practical significance, the addressed problem exhibits several fundamental challenges listed as follows:`
  > `1) How to characterize/model [约束与系统耦合] within a unified framework that facilitates subsequent analysis and synthesis?`
  > `2) How to design [控制器/触发/调度机制] to cope with [不确定性/攻击] and ensure [稳定性/可达性指标]?`
  > `3) How to achieve satisfactory closed-loop performance by formulating and solving an optimization problem for optimal design parameters?`
  > `The purpose of the current study is to answer the above questions via a systematic investigation.`

- **三条高亮贡献（真实、技术导向、不按章节列流水账）**：
  > `The main contributions of this article are highlighted as follows:`
  > `1) [问题/建模创新] This article represents one of the first attempts to investigate [具体新问题], where a dedicated [新建模/变换技术] is exploited to handle [具体耦合现象].`
  > `2) [理论创新] Through using [分析工具/坐标变换/分阶段策略], sufficient conditions are established to simultaneously guarantee [稳定性/有界性] and [滑模可达性/抗干扰水平].`
  > `3) [算法/优化创新] An optimization problem is formulated and solved via [算法名称] to achieve an adequate tradeoff between [指标 1] and [指标 2] while reducing design conservatism.`

### 2.3 本文结构段取舍规律
- **8–10 页紧凑顶刊（如 IEEE TAC Technical Note / Automatica）**：通常**直接省略**组织结构段，由贡献列表直接衔接 `Notation` 或 `Section II`。
- **12–14 页长文（如 IEEE Transactions Regular Paper）**：若保留，采用紧凑写法：
  > `The remaining part of this article proceeds as follows. In Section II, the considered ... problem is formulated for ... In Section III, ... Furthermore, sufficient conditions are provided to ensure ... In Section IV, a [物理对象] example is utilized to illustrate the effectiveness of the proposed ... scheme. Concluding remarks are finally provided in Section V.`

---

## 3. Notation 与 Problem Formulation 范式

### 3.1 标准 Notation 段
置于 Introduction 末尾，按需裁剪保留：
> `*Notation*: $\mathbb{R}^n$ and $\mathbb{R}^{n\times m}$ refer to, respectively, the $n$-dimensional Euclidean space and the set of all $n\times m$ real matrices. $X > 0$ ($X < 0$) denotes a symmetric positive-definite (negative-definite) matrix. $\lambda_{\max}(\cdot)$ and $\lambda_{\min}(\cdot)$ denote the maximum and minimum eigenvalues of the corresponding matrix, respectively. $\|\cdot\|$ represents the Euclidean vector norm. In symmetric block matrices, the symbol “$\ast$” is used as an ellipsis for terms induced for symmetry. $(\Omega, \mathcal{F}, \Pr)$ is a probability space, and $\mathbb{E}\{\cdot\}$ denotes the expectation operator with respect to probability measure $\Pr$. $\mathrm{diag}\{\cdots\}$ refers to a block-diagonal matrix. $X^{\mathrm{T}}$ represents the transpose of the matrix $X$, and $\mathrm{He}(X) \triangleq X + X^{\mathrm{T}}$.`

### 3.2 引入系统与自然融入前提（避免空列 Assumption 堆砌）
- **文字铺垫引出方程（绝不以公式开段）**：
  > `Consider the system described by the following dynamics: ... where $x(T_k) \in \mathbb{R}^n$ is the system state; $u(T_k) \in \mathbb{R}^m$ is the control input with $m \le n$; $\mathcal{A}$, $\mathcal{B}$, and $\mathcal{D}$ are known matrices with appropriate dimensions; ...`
- **常规前提融入正文**：
  > `In this article, the system state is assumed to be completely measurable.`
- **引出新记号（使用 `\triangleq`；避免反复只用 `define/denote`，可交替使用 `be put forward to describe`）**：
  > `Inspired by [X] and [Y], we define $\theta_j(T_k) \triangleq \frac{T_k - s_j^i}{\hbar}$, $s_j^i \le T_k < s_j^{i+1}$, where $\theta_j(T_k)$ takes values in $\mathbb{S}_j \triangleq \{0, 1, \ldots, N_j - 1\}$.`
  > `Without loss of generality, let $\Pi_j \triangleq [\pi_{(g_j+1)(h_j+1)}^{(j)}]_{N_j \times N_j}$ be the transition probability matrix of $\theta_j(T_k)$ with ...`
  > `A [模型/变量 A] is put forward to describe [物理或随机现象].`

---

## 4. Remark 五大高复用范式（一篇顶刊通常配置 3–7 个）

1. **解释理想假设为何在当前场景下不成立（建模动机）**：
   > `*Remark 1*: In engineering applications, imprecision in realizing constant sampling periods is often inevitable due to a variety of reasons, such as saturations of samplers, A/D and D/A conversions, finite word length, as well as fluctuations of network loads. Therefore, in this article, the [现象] is taken into consideration and its random nature is captured by [模型] in the sequel.`
   > *(或连续→采样场景)* `It is well known that, for continuous-time systems, ideal reachability of the sliding surface $s(t) = 0$ is attained if ... Unfortunately, such ideal reachability might not be attained for sampled-data systems due mainly to the discretized control updates.`

2. **对比已有文献假设 + 给出特例退化关系**：
   > `*Remark 2*: It is worth noting that the considered [攻击/约束] are [本文特征]. In most available literature on [领域], such as [X] and [Y], a common assumption is that [旧假设]. This assumption is, however, not always reasonable because [实际工程反例]. In this article, we focus on investigating ..., in which the obtained results reduce to the case of [旧假设特例] when [参数取特殊值].`

3. **解释定理条件与随机参数对可行性/滑模界的实际影响**：
   > `*Remark K*: As can be seen from (XX), the sliding region $\Omega_s$ is attractive to the system state, and such attractiveness stems from the effects of stochastic variables ... Furthermore, the statistical characteristics ... play key roles in sufficient condition (XX) and sliding bound (XX), which implies that [随机因素] directly affects the feasibility of the solution and closed-loop performance. For example, a larger attack occurrence probability leads to a larger sliding bound.`

4. **解释优化目标参数物理意义与算法改进机制**：
   > `*Remark K*: It should be noted that, different from the traditional [传统算法] with a constant factor $F$, the proposed [改进算法] employs an adaptive factor $F$ that decreases with the generation $q$, preserving population diversity in the early stage and improving convergence precision in the late stage.`
   > `*Remark K*: In the objective function $\mathfrak{F}$, the parameters $\check{\varepsilon}$ and $\hat{\omega}$ have clear physical meanings: they represent the ultimate bound of the system state and the sliding bound, respectively. Accordingly, by solving OP (XX), the obtained gains balance convergence speed and bound tightness.`

5. **综合总结相对现有工作的优势（常用于 Main Results 结尾）**：
   > `*Remark K*: Compared with the existing results, our developed scheme exhibits the following merits: 1) [建模/方法优势]; 2) [性能/保守性优势，并指向对应条件或对比]; 3) [协同优化/实现优势].`

---

## 5. Main Results 开篇、Theorem / Proof / Corollary 与分情况讨论范式

- **Main Results 章节开篇总起（统一用将来时交代路线与难点）**：
  > `In this section, we will first derive [前置稳定性/可达性条件], then design [控制器/调度律], and finally investigate [联合优化求解]. In doing so, we will deal with the following emerging difficulties: 1) ...; 2) ...; and 3) ...`
- **定理前引出目标与求解表述**：
  > `In the following theorem, a sufficient condition is established to simultaneously ensure the MSEUB of the closed-loop system (XX) and the $\hat{\omega}$-reachability of the specified sliding surface $s(T_k) = 0$.`
  > `The filters / controller gains are designed in terms of the solution to a set of linear matrix inequalities.`
- **分情况讨论（Case 讨论与汇总）**：
  > `We will discuss [问题/条件] in the following two cases. ... Summarizing the above two cases, it is obtained that ...`
- **Theorem 主体骨架**：
  > `*Theorem K*: Consider system (1) with the sliding function (XX) and the sliding mode controller (XX). For given nonnegative scalars ..., suppose that there exist matrices $P_g > 0$, ... satisfying (XX), where ... Then, the closed-loop system (XX) is ... Furthermore, the controller gain is given by ...`
- **Proof 回调编号与显式声明工具**：
  > `*Proof*: It is straightforward to see that inequalities (XX) in Theorem 1 and (XX) in Theorem 2 are simultaneously guaranteed by (XX). Let $\vec{P}_g \triangleq P_g^{-1}$ for $g \in \mathbb{S}$. For a given scalar $\kappa > 0$, one obtains that ... which further implies ... By applying the Schur Complement Lemma, (XX) is ensured by (XX), which completes the proof. $\blacksquare$`
- **定理 → 推论 / 优化问题 OP 过渡**：
  > `It is observed that the feasibility of (XX) depends on the selection of parameters $\gamma$, $\kappa$, and sliding gain matrix $G$. To reduce conservatism and facilitate practical implementation, we formulate an optimization problem (OP) to search for $(\gamma, \kappa, G)$ minimizing the composite bound index. The following corollary follows directly.`

---

## 6. Simulation 与 Conclusion 范式

### 6.1 Simulation 四步叙事与多 Case 对比
- **多子图 Caption**：
  > `Fig. X. Simulation results of the closed-loop system. (a) State responses. (b) Illustration of ultimate boundedness. (c) Sliding variables and sliding domain. (d) Control input.`
- **四步分析串联**：
  > `Fig. X(b) shows that the state trajectory enters and remains within the theoretical bound $\check{\varepsilon}$, confirming the MSEUB of the closed-loop system. Fig. X(c) exhibits the evolution of the sliding variable $s(T_k)$, which enters the sliding domain $[-0.0026, 0.0026]$ and stays inside thereafter. The control input is plotted in Fig. X(d), where the chattering arises from the switching term in (XX), an inherent feature of SMC.`
- **仿真引入与实例验证收束**：
  > `Finally, an illustrative example regarding the [具体物理对象，如 target tracking problem] is provided to verify the feasibility and effectiveness of the developed ... scheme.`
  > `An application to [物理系统] is elaborated to verify the viability of the proposed ... scheme.`
- **参数影响与对照实验 Case 结构**：
  > `To further investigate the impact of [关键参数/攻击强度] on closed-loop performance, simulation results under different parameter settings are compared as follows.`
  > `*Case 1*: Effect of attack occurrence probabilities $(\bar{\beta}_1, \bar{\beta}_2)$. Keeping the decay rate $\gamma$ and matrix $G$ identical, Figs. X–Y indicate that as attack probability increases, the chattering amplitude and ultimate bound increase from [数值 A] to [数值 B]; nevertheless, the proposed scheme maintains the required boundedness.`

### 6.2 Conclusion 收束与诚实展望（统一现在完成时或一般过去时）
标准三段式结构：
1. **核心回顾**：`In this article, the [控制问题] has been investigated for a class of [系统] subject to [约束].`
2. **方法与结果概括**：2–3 句简洁回顾建模转化、充分条件与优化设计（不照抄 Abstract 原句）。
3. **适用边界与未来方向（顶刊加分项）**：
   > `Note that [诚实说明本文的一个边界/未解情形，如 the packet disordering phenomenon or unknown transition rates has not been explicitly considered]. Future work will focus on: 1) [延伸方向 1]; and 2) [延伸方向 2].`

---

## 7. 高频自然动词搭配备忘（规避中式表达）

- **`We` 合法高频搭配**：`we consider`, `we address`, `we define`, `we denote`, `we derive`, `we obtain`, `we give`, `we provide`, `we focus on`, `we prove`, `we formulate`（**不用 `we analyze`，不用 `I`**）。
- **需规避的常见中式英文表达**：
  - 避用 `well proposed` / `well used` → 改用 `proposed` / `exploited`
  - 避用 `we devote to investigating` → 改用 `we focus on investigating` / `we devote our efforts to investigating`
  - 避用 `to be called as` → 改用 `referred to as` / `called`
  - 避用 `difficultly solved` → 改用 `difficult to solve` / `computationally intractable`
  - 避用 `large otherness` → 改用 `significant differences` / `substantial discrepancies`
  - 核对拼写易错词：`linear matrix inequalities (LMIs)`（勿误拼为 `liner`）、`let alone`、`asymptotic` / `asymptotically`。
