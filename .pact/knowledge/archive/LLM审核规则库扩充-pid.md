# PID Card — LLM审核规则库扩充

## 功能概述

**功能名称**：LLM审核规则库扩充
**类型**：数据插入（新增3条 LLM 审核规则）
**一句话描述**：新增3条泛商业合同 LLM 审核规则，覆盖履约能力、付款节点、违约责任对等性

---

## 核心行为（FC）

### 规则1：合同履约能力条款检查（llm_completeness）

| # | 行为描述 | 触发条件 | 预期结果 |
|---|----------|----------|----------|
| FC-01 | 合同中履约保障条款齐全时，审核通过 | 含保证金/担保/违约金等履约条款 | 风险列表为空或仅 low |
| FC-02 | 履约条款缺失或不完整时，产生风险 | 无保证金、无担保人、无违约金约定 | 命中风险，severity 至少 medium |
| FC-03 | LLM 返回 JSON 格式正确 | 正常调用 | `{"risks": [{"risk_type": "...", "description": "...", "severity": "..."}]}` |

### 规则2：付款节点清晰度检查（llm_completeness）

| # | 行为描述 | 触发条件 | 预期结果 |
|---|----------|----------|----------|
| FC-04 | 付款时间/金额/方式均明确时，审核通过 | 三要素齐全且无歧义 | 风险列表为空或仅 low |
| FC-05 | 付款条款模糊（时间不确定/金额浮动/方式不明确）时，产生风险 | 存在"届时协商""按实际情况""可能采用"等模糊表述 | 命中风险 |
| FC-06 | LLM 返回 JSON 格式正确 | 正常调用 | 同 FC-03 |

### 规则3：违约责任对等性检查（llm_risk）

| # | 行为描述 | 触发条件 | 预期结果 |
|---|----------|----------|----------|
| FC-07 | 甲乙双方违约责任对等时，审核通过 | 违约条款平衡 | 风险列表为空或仅 low |
| FC-08 | 单方违约责任明显不对等（仅乙方有责任）时，产生风险 | 甲方违约无后果，乙方违约承担全部责任 | 命中 high 级别风险 |
| FC-09 | LLM 返回 JSON 格式正确 | 正常调用 | 同 FC-03 |

---

## 非功能约束（NF）

| # | 约束 | 说明 |
|---|------|------|
| NF-01 | 复用现有 audit_engine 框架 | 不新增代码逻辑，只插入数据库规则记录 |
| NF-02 | 3条规则共存于同一审核流程 | 同时生效，无冲突 |
| NF-03 | 规则插入后立即生效（无需重启服务） | 由 get_enabled_rules 动态加载 |

---

## 实施方式

**仅数据写入**，3条 SQL：

```sql
-- 规则1：合同履约能力条款检查
INSERT INTO audit_rules (
    id, name, description, rule_type, enabled,
    params, severity, is_global, created_by, is_deleted, created_at, updated_at
) VALUES (
    lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6))),
    '合同履约能力条款检查',
    '检查合同是否包含充分的履约保障条款，包括：保证金/定金条款、担保人或抵押物约定、违约金条款。缺失任一部分则提示风险。',
    'llm_completeness',
    true,
    '{"prompt": "请检查合同正文的履约保障条款：\n1. 是否存在保证金/定金/预付款条款？金额或比例是否明确？\n2. 是否存在担保人、抵押物或质押条款？\n3. 是否约定了违约金或损失赔偿条款？\n4. 上述条款是否完整合理？\n5. 如果所有履约保障条款齐全且合理，返回空数组。\n\n返回格式：\n{"risks": [{"risk_type": "履约能力条款", "description": "具体描述", "severity": "high/medium/low"}]}"}',
    'medium',
    true,
    'system',
    0,
    datetime('now'),
    datetime('now')
);

-- 规则2：付款节点清晰度检查
INSERT INTO audit_rules (
    id, name, description, rule_type, enabled,
    params, severity, is_global, created_by, is_deleted, created_at, updated_at
) VALUES (
    lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6))),
    '付款节点清晰度检查',
    '检查合同付款条款是否明确，包括付款时间节点、具体金额或计算方式、付款方式。任何模糊表述（如"届时协商""按实际情况"）均视为不明确。',
    'llm_completeness',
    true,
    '{"prompt": "请检查合同正文的付款条款清晰度：\n1. 付款时间节点是否明确（具体日期或明确触发事件）？\n2. 付款金额是否确定（有具体数字或有明确计算方式）？\n3. 付款方式是否明确（转账/现金/票据等）？\n4. 如发现任何模糊表述（如"届时协商""根据实际情况""可能采用"等），视为不明确。\n5. 如果付款条款三要素（时间、金额、方式）均明确且无歧义，返回空数组。\n\n返回格式：\n{"risks": [{"risk_type": "付款节点清晰度", "description": "具体描述", "severity": "high/medium/low"}]}"}',
    'medium',
    true,
    'system',
    0,
    datetime('now'),
    datetime('now')
);

-- 规则3：违约责任对等性检查
INSERT INTO audit_rules (
    id, name, description, rule_type, enabled,
    params, severity, is_global, created_by, is_deleted, created_at, updated_at
) VALUES (
    lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6))),
    '违约责任对等性检查',
    '检查合同中甲乙双方的违约责任设置是否对等，防止仅单方承担违约责任的不对等条款。',
    'llm_risk',
    true,
    '{"prompt": "请分析合同正文的违约责任条款对等性：\n1. 甲方（出让方/服务方）的违约责任是什么？\n2. 乙方（受让方/客户）的违约责任是什么？\n3. 两者在严重程度、赔偿范围、触发条件上是否对等？\n4. 是否存在仅约束乙方而甲方无对应责任的不对等条款？\n5. 如果违约责任对等或基本平衡，返回空数组。\n6. 如果发现严重不对等（如甲方违约无后果、乙方违约承担全部责任），标注为高风险。\n\n返回格式：\n{"risks": [{"risk_type": "违约责任对等性", "description": "具体描述", "severity": "high/medium/low"}]}"}',
    'high',
    true,
    'system',
    0,
    datetime('now'),
    datetime('now')
);
```

---

## 验收标准

- [ ] 3条规则均写入 audit_rules 表，type 和 enabled 正确
- [ ] 3条规则均被 audit_engine 自动加载（查询验证）
- [ ] 审核流程包含这3条规则
- [ ] 与现有13条规则共存无冲突

---

## 状态

| 字段 | 值 |
|------|------|
| 功能名 | LLM审核规则库扩充 |
| 阶段 | pid |
| 依赖 | 无 |
| 风险 | 低（纯数据插入） |
