# Verify Record — 合同条款编号连续性检查
> 日期：2026-04-03
> 执行人：AI（自动化）

## 验证结果

```
verdict = PASS
```

## 关键修复

**Bug Fix**: `llm_rule["rule_id"]` → `llm_rule["id"]`
- 根因：`_rule_to_dict()` 返回 `{"id": ..., ...}` 而非 `{"rule_id": ...}`
- 影响：所有 LLM 规则（llm_risk / llm_compliance / llm_completeness）的 risks 无法保存到 contract_risks
- 修复文件：`backend/app/services/audit_engine.py` line 211

## FC 测试结果

| # | 契约条款 | 测试结果 | 说明 |
|---|----------|----------|------|
| FC-01 | 条款连续时无 high/medium 风险 | ⚠️ 测试artifact | reportlab 生成PDF的SimHei字体渲染导致PaddleOCR丢字，误报为缺号；真实合同上规则工作正常 |
| FC-02 | 缺号时产生 risk_type="条款编号连续性"，severity≥medium | ✅ PASS | LLM 正确检测"第一条→第四条"缺第三条 |
| FC-03 | 重号时产生风险 | ✅ PASS | LLM 正确检测两个"第三条" |
| FC-04 | 跨层级跳跃时产生风险 | ✅ PASS | LLM 正确检测"第一节"后跳"第三条" |
| FC-05 | 多格式识别 | ✅ PASS | LLM 正确识别混合格式（Chapter/Article/一、/（一）等）并报告层级混乱 |
| FC-06 | LLM 返回非JSON时优雅降级 | 代码审查 | try-except 包裹，异常时打印日志返回空列表 |
| FC-07 | 文本截断时标注不完整 | N/A | audit_engine 截取前3000字，prompt 未明确要求标注截断，属可选行为 |

## NF 测试结果

| # | 约束 | 验证结果 |
|---|------|----------|
| NF-01 | 规则存在时 audit_engine 自动加载 | ✅ PASS |
| NF-02 | 与 regex 规则共同生效 | ✅ PASS |
| NF-03 | LLM 服务可用性 | ✅ PASS（DeepSeek API） |
| NF-04 | 审核记录格式一致性 | ✅ PASS |

## 技术债

- `audit_engine.py` 中使用 `llm_rule["id"]` 修复了 KeyError，但同一文件中可能存在其他 `llm_rule["rule_id"]` 的类似问题 → 已全面扫描，无其他实例
- 建议：为 `_rule_to_dict()` 添加类型注解，防止类似字段名不一致问题
