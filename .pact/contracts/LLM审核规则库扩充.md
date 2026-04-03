# 行为契约 — LLM审核规则库扩充
版本：v1.0 | 关联 PID：LLM审核规则库扩充-pid | 日期：2026-04-03

## 功能契约（FC）

### 规则1：合同履约能力条款检查

FC-01：当合同中履约保障条款（保证金/担保/违约金）齐全且合理时，系统应该返回空风险列表或仅 low 级别风险

FC-02：当合同中缺少履约保障条款时，系统应该在 contract_risks 中产生风险记录，risk_type 包含"履约能力条款"，severity 至少为 medium

FC-03：当 LLM 返回非 JSON 格式或解析失败时，系统应该记录错误日志并返回空风险列表，不崩溃

### 规则2：付款节点清晰度检查

FC-04：当合同的付款条款（时间节点、金额、方式）三要素均明确且无歧义时，系统应该返回空风险列表或仅 low 级别风险

FC-05：当合同付款条款存在模糊表述（"届时协商""按实际情况""可能采用"等）时，系统应该产生风险记录，risk_type 包含"付款节点清晰度"，severity 至少为 medium

FC-06：当 LLM 返回非 JSON 格式或解析失败时，系统应该记录错误日志并返回空风险列表，不崩溃

### 规则3：违约责任对等性检查

FC-07：当合同甲乙双方违约责任基本对等时，系统应该返回空风险列表或仅 low 级别风险

FC-08：当合同存在明显不对等违约条款（仅乙方有责任或甲方责任远轻于乙方）时，系统应该产生 high 级别风险记录，risk_type 包含"违约责任对等性"

FC-09：当 LLM 返回非 JSON 格式或解析失败时，系统应该记录错误日志并返回空风险列表，不崩溃

## 非功能契约（NF）

### 可自动化测试

NF-01：当 audit_rules 表中存在3条新规则（rule_type 为 llm_completeness 或 llm_risk，name 包含"履约能力"或"付款节点"或"违约责任对等"）时，audit_engine 在执行审核时应自动加载这些规则

NF-02：3条新规则应与现有13条 LLM 规则共存于同一审核流程，总计16条 LLM 规则

NF-03：规则插入后立即生效，无需重启服务

## 测试覆盖范围

自动化：NF-01（数据库验证）、NF-02（规则加载验证）、NF-03（插入即生效）
人工验收：FC-01/02/04/05/07/08（需准备含特定条款的测试合同）

## 实施要点

本功能为纯数据插入，3条 SQL 写入 audit_rules 表。每条规则使用 SQLite `lower(hex(randomblob(4))) || ...` 生成 UUID。

```sql
-- 规则1：合同履约能力条款检查
INSERT INTO audit_rules (id, name, description, rule_type, enabled, params, severity, is_global, created_by, is_deleted, created_at, updated_at)
VALUES (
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
INSERT INTO audit_rules (id, name, description, rule_type, enabled, params, severity, is_global, created_by, is_deleted, created_at, updated_at)
VALUES (
    lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6))),
    '付款节点清晰度检查',
    '检查合同付款条款是否明确，包括付款时间节点、具体金额或计算方式、付款方式。任何模糊表述均视为不明确。',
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
INSERT INTO audit_rules (id, name, description, rule_type, enabled, params, severity, is_global, created_by, is_deleted, created_at, updated_at)
VALUES (
    lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6))),
    '违约责任对等性检查',
    '检查合同中甲乙双方的违约责任设置是否对等，防止仅单方承担违约责任的不对等条款。',
    'llm_risk',
    true,
    '{"prompt": "请分析合同正文的违约责任条款对等性：\n1. 甲方（出让方/服务方）的违约责任是什么？\n2. 乙方（受让方/客户）的违约责任是什么？\n3. 两者在严重程度、赔偿范围、触发条件上是否对等？\n4. 是否存在仅约束乙方而甲方无对应责任的不对等条款？\n5. 如果违约责任对等或基本平衡，返回空数组。\n6. 如果发现严重不对等，标注为高风险。\n\n返回格式：\n{"risks": [{"risk_type": "违约责任对等性", "description": "具体描述", "severity": "high/medium/low"}]}"}',
    'high',
    true,
    'system',
    0,
    datetime('now'),
    datetime('now')
);
```
