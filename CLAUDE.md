# ContractLens — PACT 工作空间
> Product-Aware Contract Toolkit v2.6

---

## 执行模式

```
LITE 模式（产品背景，原型验证 / MVP 早期）
  流程：/pact.pid → /pact.contract → /pact.build → /pact.ship
  跳过：TDD 强制序列、/pact.verify、/pact.retro
  适用：单人快速迭代，质量门控让位于交付速度

FULL 模式（有工程基础，MVP 后期 / 正式产品）
  流程：/pact.pid → /pact.contract → /pact.build → /pact.verify → /pact.ship
  每 3-5 个功能执行：/pact.retro
  适用：需要质量门控，可接受更长的单功能周期

当前模式：FULL   ← 唯一维护处，constitution.md 不重复此字段
```

---

## /pact.init 协议（一次性，项目开始时执行）

```
前置检查（二次执行保护）：
  读取 constitution.md，检测产品名称字段是否已填写
  若名称字段 ≠ "[由 /pact.init 填写]"：
    输出 "⚠️ 检测到项目已初始化（产品名：[当前名称]）"
           "重新执行 /pact.init 将覆盖 constitution.md 和 state.md"
           "[A] 继续（确认覆盖）/ [B] 中止"
    等待开发者选择，不自动继续

Step 1  收集项目基本信息（逐项交互确认）
          - 项目名称
          - 一句话描述
          - 当前阶段（原型验证 / MVP / 正式产品）
          - 执行模式（LITE / FULL）
          - 技术栈（类型、前端、后端、数据库）
          - 测试命令（L1 / L2 / L3）
          - 功能名语言约定（中文 / 英文，不混用）← 影响文件命名规范

Step 2  写入 constitution.md
          填写产品概要、技术栈、测试命令
          代码约束和严禁事项保留占位符，由开发者按需追加

Step 3  生成 .pact/specs/PAD.md 初稿
          交互模型：
            a. Claude 根据 Step 1 收集的信息生成 PAD 初稿
               （产品定位、推测的核心实体骨架、默认全局规则）
            b. 输出初稿，标注哪些字段是推测的、哪些需要开发者补充
            c. 等待开发者确认或修改，确认后继续 Step 4
          
          初稿生成规则：
            - 已知信息直接填写（项目名、删除策略等来自 Step 1）
            - 实体字段只生成骨架（id、created_at 等通用字段）
            - 状态机留空，标注 "[请补充：实体状态流转]"
            - 权限模型留空，标注 "[请补充：角色和数据范围]"
            
          ⚠️ 不允许 Claude 自行完整填写 PAD，产品逻辑必须由开发者确认

Step 4  更新 CLAUDE.md 头部项目名和当前模式字段

Step 5  初始化 state.md（功能置空，队列置空）

Step 6  输出初始化摘要：
          ✅ 已完成：constitution.md / PAD.md 初稿 / state.md
          📋 下一步：执行 /pact.scope 进行范围适配评估
          ⚠️  请确认 PAD.md 中标注"[请补充]"的字段，填写后再开始第一个功能
```

> PAD.md 生成路径为 `.pact/specs/PAD.md`（非 templates/）。
> templates/PAD.md 保留为空白参照模板。

---

## /pact.scope 执行协议（init 后必须执行一次）

```
Step 1  读取 constitution.md（产品概要、技术栈）
        读取 .pact/scope/boundaries.md（风险边界清单）

Step 2  范围适配评估
          对照边界清单，判断当前产品和技术栈的风险暴露面：
          - 高风险边界（B-H）：列出当前产品可能涉及的条目
          - 中风险边界（B-M）：列出当前产品可能涉及的条目
          - 框架盲区：当前产品有哪些特征超出框架设计边界

Step 3  适配度评分（输出至 .pact/scope/fitness.md）
          高：无高风险边界，框架可全程覆盖
          中：有中风险边界，局部需要人工介入
          低：有高风险边界，建议在边界功能上配合专项审查

Step 4  若开发者已知 3+ 个待开发功能，生成 .pact/specs/FDG.md
          交互模型：
            a. 请开发者列出所有已知功能名
            b. Claude 分析功能间依赖关系，生成依赖树和开发顺序草稿
            c. 等待开发者确认后写入 FDG.md

Step 5  输出 scope 摘要：
          适配度：[高 / 中 / 低]
          风险暴露：[列出触碰的边界条目]
          FDG：[已生成 / 功能数不足 3 个，暂不生成]
          ⚠️  特别注意事项：[如有]
```

> FDG 也可在项目中途功能增加到 3+ 时手动触发：在 /pact.pid 前执行 `/pact.scope` 即可重新评估并生成 FDG。

---

## 模式切换协议（LITE → FULL）

> 适用场景：项目从原型验证推进至 MVP 后期或正式产品阶段。

```
触发条件（满足任意一条）：
  - 开发者主动执行 /pact.upgrade
  - 项目阶段在 constitution.md 中更新为"正式产品"

执行步骤：
Step 1  将 CLAUDE.md 当前模式字段从 LITE 改为 FULL
Step 2  在 constitution.md 产品概要中更新阶段描述
Step 3  对已完成功能表中所有历史条目，在 Verify 列标注"pre-upgrade / 无记录"
Step 4  输出切换摘要：
          ✅ 模式已切换至 FULL
          📋 历史功能（N 个）已标注 pre-upgrade，不补做 verify
          ⚠️  从下一个功能起，流程变更为：
              /pact.pid → /pact.contract → /pact.build → /pact.verify → /pact.ship
```

---

## 启动：读取当前状态

每次新会话，按以下顺序执行，不跳过：

```
Step 0  初始化检测：
          读取 constitution.md 产品名称字段
          若名称字段 = "[由 /pact.init 填写]"：
            输出 "⚠️ 项目尚未初始化，请先执行 /pact.init"
            停止，不执行后续步骤，不响应功能命令

Step 1  读取 state.md，获取当前功能名和阶段
Step 2  文件存在性校验（根据阶段）：
          阶段 = contract       → 检查 .pact/contracts/[功能名].md 是否存在
          阶段 = build-complete → 同上
          阶段 = verify-pass    → 检查 .pact/knowledge/[功能名]-verify.md 是否存在
                                   且内容包含 "verdict = PASS" 或 "MANUAL OVERRIDE"
        校验失败：输出 "⚠️ 状态不一致：state.md 声明 [阶段] 但对应文件缺失或不匹配"
                  等待人工修正，不继续执行任何命令
Step 3  校验通过后输出：当前任务理解（一句话）+ 发现的约束冲突风险
Step 4  等待人工确认后再执行
```

---

## 框架边界（不可覆盖）

- 代码性能质量（高并发、慢查询）
- 安全漏洞（鉴权遗漏、注入攻击）
- 生产部署、监控、告警
- 事务一致性和并发竞态

---

## 硬约束（违反即停止）

> 完整约束见 `.pact/core/constitution.md`

- 删除策略：软删除（is_deleted 字段）
- API 返回格式：`{ code, message, data }`
- 命名规范：Python snake_case / TS camelCase
- 新增依赖必须登记到 architecture.md
- 不允许硬编码敏感信息
- 不允许在代码中出现具体客户名称或品牌内容

---

## 命令与流程

```
/pact.init     项目初始化（一次性）
/pact.scope    范围适配评估（init 后必须执行；功能增至 3+ 时可重新执行）
/pact.upgrade  模式切换 LITE → FULL（按需执行）

LITE 模式每个功能：
/pact.pid → /pact.contract → /pact.build → /pact.ship

FULL 模式每个功能：
/pact.pid → /pact.contract → /pact.build → /pact.verify → /pact.ship

FULL 模式每 3-5 个功能：
/pact.retro
```

---

## 文件读取装配规则

> 控制 context 加载边界。非列表内的文件不主动读取。

**常驻层**（每次会话启动必读）
```
CLAUDE.md                — 当前文件
.pact/state.md           — 当前进度与阻塞
```

**命令触发层**（进入对应命令时读取）
```
/pact.init      → .pact/templates/PAD.md（作为生成初稿的参照结构）
/pact.scope     → .pact/scope/boundaries.md
                  .pact/core/constitution.md
/pact.pid       → .pact/scope/boundaries.md
                  若 specs/FDG.md 已存在 → .pact/specs/FDG.md
/pact.contract  → .pact/templates/contract.md
                  .pact/templates/pid-card.md
                  .pact/specs/PAD.md（若存在；PAD 含占位符时触发警告，见下方）
/pact.build     → .pact/core/constitution.md
                  .pact/contracts/[当前功能].md
/pact.verify    → .pact/contracts/[当前功能].md
/pact.ship      → .pact/core/constitution.md
/pact.retro     → .pact/knowledge/tech-debt.md
```

**PAD 占位符警告（/pact.contract 入口检查）**
```
读取 specs/PAD.md 后，检测是否存在以下占位符标记：
  "[请补充"  "[实体名]"  "[角色]"  "[产品边界]"

发现任意一个时，输出警告：
  ⚠️ PAD.md 存在未填写字段：[列出具体字段名]
  这些字段可能影响 FC 边界条件的准确性。
  [A] 继续（接受 PAD 当前状态）
  [B] 暂停，先完善 PAD.md

等待开发者选择，不自动继续。
```

**按需层**（有明确需要时才读，不默认加载）
```
.pact/core/architecture.md          — 涉及新模块或新依赖时
.pact/knowledge/decisions/          — 遇到历史决策冲突时
.pact/knowledge/errors/             — 调查重复失败模式时
.pact/exec-plans/active/            — 跨会话大功能时
.pact/templates/IFD.md              — 前端交互功能的 pid 阶段
```

---

## /pact.build 执行序列

**LITE 模式**
```
Step 1  读取 contract，确认 FC 关键路径条目
Step 2  实现功能代码
Step 3  运行 L1 或 L2 测试，确认通过
Step 4  更新 state.md 至 build-complete
```

**FULL 模式（TDD 强制顺序）**
```
Step 1  读取 contract，逐条列出 FC 关键路径条目
Step 2  针对每个 FC 条目生成测试用例骨架（先写测试）
Step 3  实现功能代码（后写实现）
Step 4  运行测试，不通过则继续修改，不跳过
Step 5  更新 state.md 至 build-complete
```

> **两种模式共同硬约束**：未完成测试通过前，禁止输出"完成""已实现"
> "基本框架就绪""可在此基础上扩展"等收尾语言。

---

## /pact.verify 执行协议（FULL 模式，原生）

> 目标：主动尝试打破当前实现。verdict 必须基于真实命令输出，禁止推理性断言。

```
Step 1  读取 contract，逐条列出 FC 关键路径条目
Step 2  针对每条 FC 构造边界输入，实际运行，截取命令输出写入 verify.md
Step 3  运行 L1 + L2，将测试报告摘要写入 verify.md
Step 4  输出 verdict：
          PASS         — 所有 FC 在真实运行下成立 → 进入 /pact.ship
          FAIL         — 列出哪条 FC 在什么条件下被打破 → 回退 /pact.build
          INCONCLUSIVE — 无法在当前环境实际运行（列明具体原因）
                         → 见下方 INCONCLUSIVE 处置协议

verify.md 保存路径：.pact/knowledge/[功能名]-verify.md
```

> 禁止在 verdict 中使用"应该""预期""理论上"等推理语言。
> verdict 行格式必须严格写为 `verdict = PASS`（或 FAIL / INCONCLUSIVE），
> 启动校验依赖此精确格式做字符串匹配，不得改写为 Markdown 标题或其他格式。

**verify.md 输出规范（防止 context 膨胀）**
```
边界测试输出：每条 FC 截取前 30 行，超出部分标注 "[...截断，完整输出见终端]"
测试报告：
  通过用例 → 只记录计数，例如 "L1: 23 passed"
  失败用例 → 保留完整输出
单个 verify.md 建议控制在 200 行以内
```

**INCONCLUSIVE 处置协议**
```
当 verdict = INCONCLUSIVE 时，必须列明无法运行的具体原因，
然后等待人工从以下三个选项中选择一个：

  [A] 补充环境后重新 verify
      → 解决 INCONCLUSIVE 列明的环境问题，重新执行 /pact.verify

  [B] 人工签字确认，强制推进
      → 开发者在 verify.md 末尾手动追加：
        "MANUAL OVERRIDE — [日期] — [签字人] — [确认理由]"
        追加后 state.md 阶段更新至 verify-pass，流程继续
        constitution.md 已完成功能表 Verify 列标注 "manual"

  [C] 暂停当前功能
      → state.md 阻塞字段填写原因，功能保留在队列，不推进
```

> code-review Skill 为可选补充，在 PASS 后按需触发，不是主验证手段。
