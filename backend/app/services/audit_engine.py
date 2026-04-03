# -*- coding: utf-8 -*-
"""
审核执行引擎
规则引擎 + LLM语义审核 合并执行
"""
import time
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.audit_rule import AuditRule
from app.services.rule_engine import RuleEngine, RuleMatchResult
from app.utils.llm.client import llm_client


# LLM 风险检测提示词
RISK_DETECTION_PROMPT = """你是一个合同风险审核专家。请根据以下合同内容，判断是否存在以下风险：

风险类型：
- 免责声明：合同中存在对一方不利的免责条款
- 霸王条款：合同中存在明显不公平的条款
- 违规条款：合同中存在违反监管规定的条款

合同内容：
{contract_text}

规则命中结果（供参考）：
{rule_matches}

请以JSON格式返回审核结果：
{{"risks": [
  {{
    "risk_type": "风险类型",
    "description": "风险描述",
    "severity": "high/medium/low",
    "location": "风险位置或上下文"
  }}
]}}

如果没有发现风险，返回空的risks数组。
只返回JSON，不要返回其他内容。
"""


class AuditEngine:
    """审核执行引擎"""

    def __init__(self):
        pass

    def execute_audit(
        self,
        db: Session,
        contract_text: str,
        rule_results: List[RuleMatchResult],
        llm_rules: List[Dict],
    ) -> Dict:
        """
        执行完整审核流程

        Args:
            db: 数据库会话
            contract_text: 合同文本
            rule_results: 规则引擎执行结果
            llm_rules: 需要LLM处理的规则配置

        Returns:
            审核结果
        """
        start_time = time.time()

        # 1. 规则引擎结果
        rule_risks = self._process_rule_results(rule_results)

        # 2. LLM 语义审核
        llm_risks = self._execute_llm_audit(contract_text, rule_results, llm_rules)

        # 3. 合并结果
        all_risks = rule_risks + llm_risks

        elapsed_time = time.time() - start_time

        return {
            "total_risks": len(all_risks),
            "high_risks": len([r for r in all_risks if r["severity"] == "high"]),
            "medium_risks": len([r for r in all_risks if r["severity"] == "medium"]),
            "low_risks": len([r for r in all_risks if r["severity"] == "low"]),
            "risks": all_risks,
            "rule_matches": [
                {
                    "rule_id": r.rule_id,
                    "rule_name": r.rule_name,
                    "rule_type": r.rule_type,
                    "severity": r.severity,
                    "matched": r.matched,
                    "details": r.details,
                    "matched_items": r.matched_items,
                }
                for r in rule_results
            ],
            "execution_time_ms": int(elapsed_time * 1000),
        }

    def _process_rule_results(
        self,
        rule_results: List[RuleMatchResult],
    ) -> List[Dict]:
        """处理规则匹配结果，转换为风险列表"""
        risks = []

        for result in rule_results:
            if result.matched:
                risks.append({
                    "risk_type": result.rule_name,  # 使用规则名称而非规则类型
                    "description": result.details or f"命中规则: {result.rule_name}",
                    "severity": result.severity,
                    "location": ", ".join(result.matched_items[:3]) if result.matched_items else None,
                    "source": "rule",
                    "rule_id": result.rule_id,
                    "rule_type": result.rule_type,  # 保留规则类型以便分类统计
                })

        return risks

    def _execute_llm_audit(
        self,
        contract_text: str,
        rule_results: List[RuleMatchResult],
        llm_rules: List[Dict],
    ) -> List[Dict]:
        """执行LLM语义审核"""
        if not llm_rules or not contract_text.strip():
            return []

        # 构建规则命中的摘要（供LLM参考）
        matched_rules = [
            f"- {r.rule_name}({r.severity}): {r.details}"
            for r in rule_results
            if r.matched
        ]
        rule_summary = "\n".join(matched_rules) if matched_rules else "无"

        risks = []

        for llm_rule in llm_rules:
            try:
                rule_risks = self._call_llm_for_rule(
                    contract_text,
                    rule_summary,
                    llm_rule,
                )
                risks.extend(rule_risks)
            except Exception as e:
                print(f"LLM审核失败 {llm_rule['name']}: {e}")

        return risks

    def _call_llm_for_rule(
        self,
        contract_text: str,
        rule_summary: str,
        llm_rule: Dict,
    ) -> List[Dict]:
        """调用LLM处理单个规则"""
        import json

        rule_type = llm_rule["rule_type"]
        params = llm_rule.get("params", {})
        prompt_template = params.get("prompt", "")

        if not prompt_template:
            # 使用默认提示词
            if rule_type == "llm_risk":
                prompt_template = "检测合同中是否存在风险条款"
            elif rule_type == "llm_compliance":
                prompt_template = "检测合同是否符合监管合规要求"
            elif rule_type == "llm_completeness":
                prompt_template = "检测合同是否完整，必要条款是否缺失"
            else:
                return []

        prompt = f"""
合同内容：
{contract_text[:3000]}

参考信息：
{rule_summary}

审核要求：
{prompt_template}

请以JSON格式返回审核结果，如果没有发现问题返回空的risks数组：
{{"risks": [{{"risk_type": "类型", "description": "描述", "severity": "high/medium/low"}}]}}
"""

        try:
            response = llm_client.chat([{"role": "user", "content": prompt}])

            # 解析JSON响应
            json_str = response.strip()
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]

            result = json.loads(json_str)
            risks = result.get("risks", [])

            # 添加规则ID、名称和来源
            for risk in risks:
                risk["source"] = "llm"
                risk["rule_id"] = llm_rule["id"]
                risk["rule_type"] = llm_rule["rule_type"]
                # 如果LLM没有返回risk_type，使用规则名称
                if not risk.get("risk_type"):
                    risk["risk_type"] = llm_rule["name"]

            return risks

        except Exception as e:
            print(f"LLM解析失败: {e}")
            print(f"  llm_rule keys: {llm_rule.keys() if isinstance(llm_rule, dict) else type(llm_rule)}")
            print(f"  response snippet: {response[:200] if response else 'empty'}")
            return []


# 单例
audit_engine = AuditEngine()
