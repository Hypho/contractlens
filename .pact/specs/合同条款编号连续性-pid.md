# PID Card — 合同条款编号连续性检查

## 功能概述

**功能名称**：合同条款编号连续性检查
**类型**：LLM completeness 审核规则
**一句话描述**：通过 LLM 分析合同文本中的条款编号体系，检测编号跳跃、层级混乱等结构性问题

---

## 核心行为（FC）

| # | 行为描述 | 触发条件 | 预期结果 |
|---|----------|----------|----------|
| FC-01 | 条款编号连续时，审核通过 | 合同条款编号连续 | 风险列表为空或仅 low 级别 |
| FC-02 | 条款编号跳跃（缺号） | 出现"第1条、第2条、第4条"缺第3条 | 命中风险，描述缺号位置 |
| FC-03 | 条款编号跳跃（重号） | 同一层级出现重复编号 | 命中风险 |
| FC-04 | 层级体系混乱 | "第一节"后直接跳"第三条"（跨层级跳跃） | 命中风险 |
| FC-05 | 编号格式识别 | 支持：第一章/第1条/第一节/一、/（一）/1.1/Article 3 等 | 全部识别并分析 |
| FC-06 | LLM 返回 JSON 格式正确 | 正常调用 | `{"risks": [{"risk_type": "...", "description": "...", "severity": "..."}]}` |
| FC-07 | LLM 不可用时优雅降级 | LLM 服务异常 | 不崩溃，返回空风险列表，记录错误日志 |

---

## 非功能约束（NF）

| # | 约束 | 说明 |
|---|------|------|
| NF-01 | 复用现有 audit_engine 框架 | 不新增代码逻辑，只插入数据库规则记录 |
| NF-02 | 与现有 regex 规则结果协同 | LLM 接收正则命中的摘要作为参考上下文 |
| NF-03 | 不修改现有 contract_service | 通过规则引擎集成，不改调用方 |
| NF-04 | 审核记录写入 contract_risks 表 | 格式与其他 llm_completeness 规则一致 |

---

## 交互模型

```
触发时机：合同审核流程中，audit_engine 执行 llm_completeness 规则时自动调用
输入：contract_text（合同全文，截取前 3000 字）+ rule_summary（正则命中摘要）
输出：risks 列表，写入 contract_risks 表
集成方式：SQL 插入 audit_rules 表（rule_type=llm_completeness），params.prompt 承载审核逻辑
```

---

## 实施方式

**仅数据写入**，无需代码修改：

```sql
INSERT INTO audit_rules (
    id, name, description, rule_type, enabled,
    params, severity, is_global, created_by, is_deleted, created_at, updated_at
) VALUES (
    generate_uuid(),
    '合同条款编号与结构连续性检查',
    '检测合同条款编号是否连续、层级是否混乱，包括：缺号检测、重号检测、跨层级跳跃检测、编号格式识别',
    'llm_completeness',
    true,
    '{"prompt": "请分析合同正文的条款编号体系：\n1. 识别所有条款编号（支持格式：第一章/第1条/第一节/一、/（一）/1.1/Article 3 等）\n2. 检查同层级编号是否连续（有无缺号、重号）\n3. 检查层级跳转是否合理（如同层级内第一节后跳到第三节）\n4. 如发现编号跳跃或层级混乱，指出具体位置和内容\n5. 如果一切正常返回空数组\n\n返回格式：\n{"risks": [{"risk_type": "条款编号连续性", "description": "具体描述", "severity": "high/medium/low"}]}"}',
    'medium',
    false,
    'system',
    0,
    NOW(),
    NOW()
);
```

---

## 验收标准

- [ ] 条款编号连续时，审核结果无 high/medium 风险
- [ ] 存在缺号/重号/层级混乱时，审核结果包含对应风险
- [ ] 风险描述包含具体位置信息（如"第X条"）
- [ ] 与现有规则共存于同一审核流程，无冲突
- [ ] 审核记录正确写入 contract_risks 表

---

## 状态

| 字段 | 值 |
|------|------|
| 功能名 | 合同条款编号连续性检查 |
| 阶段 | pid |
| 依赖 | 无（独立规则） |
| 风险 | 低（纯数据插入） |
