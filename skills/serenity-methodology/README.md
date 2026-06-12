# Serenity Skill

<p align="center">
  <strong>Find the bottleneck before the market names it.</strong><br />
  <em>在市场命名它之前，先找到真正的瓶颈。</em>
</p>

<p align="center">
  <a href="#english"><strong>English</strong></a>
  ·
  <a href="#中文"><strong>中文</strong></a>
</p>

<p align="center">
  <strong>Unknown bottlenecks → evidence chains → scored research watchlists</strong><br />
  <strong>未知瓶颈 → 证据链 → 结构化研究清单</strong>
</p>

---

<a id="english"></a>

## English

**Serenity Skill** is an agent skill for researching AI and semiconductor supply-chain opportunities through a Serenity-inspired lens: hidden bottlenecks, functional monopolies, second-order beneficiaries, evidence chains, and thesis drift.

It is built for people who want to understand *how* a strong supply-chain thesis is formed — not blindly copy tickers from social media.

### Why this exists

Most AI investing content stops at the obvious names:

- GPUs
- hyperscalers
- data centers
- headline semiconductor winners

But the most interesting research often lives one or two layers deeper:

- Who makes the substrate?
- Who inspects the yield-critical component?
- Who owns the feedstock that constrains the substrate?
- Which old-economy company suddenly becomes strategic because architecture changed?
- Which “boring” supplier becomes impossible to ignore once capex flows through the stack?

This skill turns that style of research into a repeatable workflow.

### What it does

Serenity Skill helps an agent:

1. **Extract Serenity-style insights** from X.com / web research.
2. **Map hidden AI and semiconductor bottlenecks** across photonics, CPO, HBM, test, packaging, power, substrates, inspection, and data-center infrastructure.
3. **Separate social signal from evidence** using filings, earnings calls, product pages, grants, customer qualification, and credible market data.
4. **Score candidate theses** with a structured research rubric.
5. **Build public-friendly watchlists** that separate high-priority research candidates from case studies and hype-driven setups.

### The core idea

The target is not simply a “cheap semiconductor stock.”

The target is a company that sits on a constraint the market has not fully connected to the AI buildout:

```text
Mega-cap AI demand
        ↓
Architecture shift
        ↓
Supply-chain constraint
        ↓
Underfollowed supplier
        ↓
Evidence-backed thesis
```

The skill asks five questions for every candidate:

| Question | What it checks |
|---|---|
| **Real bottleneck** | What exact constraint does this company own? |
| **Second-order link** | How does AI capex flow into this supplier? |
| **Evidence chain** | What confirms the thesis beyond social posts? |
| **Valuation mismatch** | Why might the market still be missing it? |
| **Catalyst** | What could force discovery or re-rating? |

### Methodology lenses

#### Functional monopoly

Look for narrow control points where one company or a tiny oligopoly may control a mission-critical function.

Examples of the *type* of node:

- CPO inspection
- InP substrates
- glass core substrates
- SOI substrates
- HBM compression
- MBE / MOCVD tooling

#### Bottleneck within a bottleneck

Once you find a bottleneck, go one layer upstream.

```text
Optical interconnects
        ↓
Lasers
        ↓
InP substrates
        ↓
Laser-grade feedstock / refining
```

The best research often appears after asking: **what bottlenecks the bottleneck?**

#### Architecture-cycle sequencing

A theme like photonics is not one trade. It can move through phases:

```text
Early leaders → transitional bridge names → CPO / ELS pure plays → next-gen packaging variants
```

The skill asks which phase is currently priced — and which phase may be next.

#### Thesis drift

A great thesis can become invalid.

The skill forces each candidate to include:

- key risks
- what would disprove the thesis
- whether a recent social-media re-rating already pulled returns forward

### Example prompts

```text
Use serenity-skill to research hidden bottlenecks in the CPO supply chain.
```

```text
Build a Serenity-style watchlist for HBM test and advanced packaging suppliers.
```

```text
Map the bottleneck-within-bottleneck chain for silicon photonics and score the best research candidates.
```

```text
Update my watchlist and flag which names are now post-rerating caution cases.
```

### Example output

```markdown
## Serenity-style supplier research

### Ranked watchlist
| Rank | Ticker | Role | Score | Status | Why it matters | Main risk |
|---:|---|---|---:|---|---|---|
| 1 | EXAMPLE | CPO inspection | 8.4 | High-priority research candidate | Possible yield-critical control point | Evidence still needs primary-source confirmation |

### Theme map
- Core bottleneck layer: inspection / substrates / tooling
- Bottleneck-within-bottleneck layer: yield, qualification, feedstock, policy
- Second-order beneficiaries: upstream equipment and specialty materials
```

### Install

Copy or clone this repository into your agent's skills directory as `serenity-skill`.

```bash
git clone <your-repo-url> ~/.agents/skills/serenity-skill
```

If you keep the repo somewhere else, symlink it:

```bash
ln -s /path/to/serenity-skill ~/.agents/skills/serenity-skill
```

### Repository structure

```text
serenity-skill/
├── SKILL.md
├── workflows/
│   ├── discover-and-score-suppliers.md
│   ├── research-shortlist.md
│   └── update-watchlist.md
├── references/
│   ├── serenity-methodology.md
│   ├── evidence-standards.md
│   └── research-risk-and-sizing.md
└── templates/
    ├── candidate-scorecard.md
    └── watchlist-output.md
```

### What this is not

This is **not**:

- financial advice
- a buy/sell signal generator
- a copy-trading system
- an endorsement of any public investor
- a substitute for reading filings and doing your own work

This is a research workflow for building better questions.

### Disclaimer

This project is independent and unaffiliated with Serenity / `@aleabitoreddit`, X.com, or any company mentioned in generated research.

All outputs are for educational and research purposes only. Always verify claims with primary sources before making financial decisions.

### One-line philosophy

> Don’t chase the ticker. Map the constraint.

<p align="center"><a href="#serenity-skill">Back to top ↑</a> · <a href="#中文">中文 ↓</a></p>

---

<a id="中文"></a>

## 中文

**Serenity Skill** 是一个用于 AI 与半导体供应链研究的 agent skill。它借鉴 Serenity 风格的研究框架，关注隐藏瓶颈、功能性垄断、二阶受益者、证据链和 thesis drift。

它的目标不是让人照抄社交媒体上的 ticker，而是帮助你理解：一个有质量的供应链 thesis 是怎么被构建出来的。

### 为什么需要它

大多数 AI 投资内容停在显眼的一层：

- GPU
- hyperscaler
- 数据中心
- 头部半导体赢家

但真正有意思的研究，往往藏在更深一两层：

- 谁生产关键 substrate？
- 谁负责影响良率的 inspection？
- 谁控制了限制 substrate 的 feedstock？
- 哪家老经济公司因为架构变化突然变得战略重要？
- 哪个“无聊供应商”会在 capex 传导后变得无法忽视？

这个 skill 把这种研究方式变成可重复执行的流程。

### 它能做什么

Serenity Skill 可以帮助 agent：

1. **提取 Serenity 风格的研究线索**：从 X.com / web research 中抓取 thesis 组件。
2. **绘制 AI 与半导体隐藏瓶颈图谱**：覆盖 photonics、CPO、HBM、test、packaging、power、substrates、inspection、data-center infrastructure。
3. **区分社交信号和真实证据**：优先使用 filings、earnings calls、product pages、grants、customer qualification 和可信市场数据。
4. **结构化打分候选 thesis**：用固定 rubric 评估 thesis 质量。
5. **生成适合公开阅读的 watchlist**：区分高优先级研究候选、观察名单、case study 和 hype-driven setup。

### 核心思想

目标不是简单寻找“便宜半导体股票”。

目标是找到市场还没充分连接到 AI buildout 的供应链约束点：

```text
Mega-cap AI demand
        ↓
Architecture shift
        ↓
Supply-chain constraint
        ↓
Underfollowed supplier
        ↓
Evidence-backed thesis
```

每个候选都会被问五个问题：

| 问题 | 检查什么 |
|---|---|
| **真实瓶颈** | 这家公司到底控制了哪个具体约束？ |
| **二阶传导** | AI capex 如何传导到这个供应商？ |
| **证据链** | 除了社交媒体，还有什么能证明 thesis？ |
| **估值错配** | 为什么市场可能还没 price in？ |
| **催化剂** | 什么事件可能迫使市场发现或重估它？ |

### 方法论镜头

#### 功能性垄断

寻找非常窄、但任务关键的控制点：一家或极少数公司可能掌握整个环节。

典型节点包括：

- CPO inspection
- InP substrates
- glass core substrates
- SOI substrates
- HBM compression
- MBE / MOCVD tooling

#### 瓶颈中的瓶颈

找到 bottleneck 后，继续往上游追一层。

```text
Optical interconnects
        ↓
Lasers
        ↓
InP substrates
        ↓
Laser-grade feedstock / refining
```

很多好研究都来自这个问题：**是什么卡住了这个瓶颈本身？**

#### 架构周期排序

像 photonics 这样的主题不是单一交易，它可能分阶段演进：

```text
Early leaders → transitional bridge names → CPO / ELS pure plays → next-gen packaging variants
```

这个 skill 会问：当前市场正在 price 哪一阶段？下一阶段的 pure-play exposure 可能在哪里？

#### Thesis drift

好的 thesis 也会失效。

这个 skill 会要求每个候选都包含：

- 核心风险
- 什么会证伪 thesis
- 是否已经因为社交媒体传播而提前 re-rate

### 示例 prompts

```text
Use serenity-skill to research hidden bottlenecks in the CPO supply chain.
```

```text
Build a Serenity-style watchlist for HBM test and advanced packaging suppliers.
```

```text
Map the bottleneck-within-bottleneck chain for silicon photonics and score the best research candidates.
```

```text
Update my watchlist and flag which names are now post-rerating caution cases.
```

### 示例输出

```markdown
## Serenity-style supplier research

### Ranked watchlist
| Rank | Ticker | Role | Score | Status | Why it matters | Main risk |
|---:|---|---|---:|---|---|---|
| 1 | EXAMPLE | CPO inspection | 8.4 | High-priority research candidate | Possible yield-critical control point | Evidence still needs primary-source confirmation |

### Theme map
- Core bottleneck layer: inspection / substrates / tooling
- Bottleneck-within-bottleneck layer: yield, qualification, feedstock, policy
- Second-order beneficiaries: upstream equipment and specialty materials
```

### 安装

把这个 repo 复制或 clone 到你的 agent skills 目录，并命名为 `serenity-skill`。

```bash
git clone <your-repo-url> ~/.agents/skills/serenity-skill
```

如果你想把 repo 放在其他地方，可以使用 symlink：

```bash
ln -s /path/to/serenity-skill ~/.agents/skills/serenity-skill
```

### 仓库结构

```text
serenity-skill/
├── SKILL.md
├── workflows/
│   ├── discover-and-score-suppliers.md
│   ├── research-shortlist.md
│   └── update-watchlist.md
├── references/
│   ├── serenity-methodology.md
│   ├── evidence-standards.md
│   └── research-risk-and-sizing.md
└── templates/
    ├── candidate-scorecard.md
    └── watchlist-output.md
```

### 它不是什么

它**不是**：

- 财务建议
- 买卖信号生成器
- copy-trading 系统
- 对任何 public investor 的背书
- 阅读 filings 和独立研究的替代品

它是一个帮助你提出更好问题的研究流程。

### 免责声明

本项目与 Serenity / `@aleabitoreddit`、X.com 或任何被研究公司均无关联。

所有输出仅用于教育与研究。做任何财务决策前，请务必用 primary sources 独立验证。

### 一句话哲学

> 不要追 ticker。先画出 constraint。

<p align="center"><a href="#serenity-skill">返回顶部 ↑</a> · <a href="#english">English ↑</a></p>
