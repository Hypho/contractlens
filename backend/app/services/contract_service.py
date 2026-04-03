# -*- coding: utf-8 -*-
"""
合同服务（核心业务逻辑）
"""
import os
import time
import uuid
from pathlib import Path
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from fastapi import UploadFile

from app.core.config import settings
from app.models.contract import Contract, ContractElement, ContractRisk
from app.utils.file_validator import validate_file, FileValidationError
from app.utils.ocr.engine import ocr_engine
from app.utils.llm.client import llm_client
from app.services.rule_engine import RuleEngine
from app.services.audit_engine import audit_engine
from app.services.audit_rule_service import audit_rule_service


class ContractService:
    """合同服务"""

    def upload_contract(self, file: UploadFile, db: Session, created_by: str = None) -> dict:
        """
        上传并处理合同
        """
        contract_id = str(uuid.uuid4())

        file_ext = Path(file.filename).suffix.lower().lstrip(".")
        saved_filename = f"{contract_id}.{file_ext}"
        file_path = settings.UPLOAD_DIR / saved_filename

        settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        content = file.file.read()
        file_size = len(content)
        with open(file_path, "wb") as f:
            f.write(content)

        validate_file(str(file_path), file_size)

        contract = Contract(
            id=contract_id,
            file_name=file.filename,
            file_path=str(file_path),
            file_type=file_ext,
            file_size=file_size,
            status="created",
            created_by=created_by,
        )
        db.add(contract)
        db.commit()

        return {
            "contract_id": contract_id,
            "status": "created",
            "file_name": file.filename,
        }

    def process_contract(self, contract_id: str, db: Session) -> dict:
        """
        处理合同：OCR + LLM 提取要素和风险 + 审核规则引擎
        """
        contract = db.query(Contract).filter(
            Contract.id == contract_id,
            Contract.is_deleted == 0
        ).first()

        if not contract:
            raise ValueError("合同不存在")

        contract.status = "processing"
        db.commit()

        try:
            file_path = contract.file_path

            # 1. OCR 识别
            ocr_results, avg_confidence, page_count = ocr_engine.recognize(file_path)
            contract.confidence = avg_confidence
            contract.page_count = page_count

            # 拼接完整文本
            full_text = "\n".join([item["text"] for item in ocr_results])

            # 2. LLM 提取要素
            elements_data = {}
            try:
                elements_data = llm_client.extract_contract_elements(full_text)
                for elem_type, elem_value in elements_data.items():
                    if elem_value and elem_value not in ["未知", "未提及", ""]:
                        contract_element = ContractElement(
                            contract_id=contract_id,
                            element_type=elem_type,
                            element_value=str(elem_value),
                            confidence=0.9,
                        )
                        db.add(contract_element)
            except Exception as e:
                print(f"LLM 要素提取失败: {e}")

            # 3. 执行审核规则引擎 (FC-08, FC-11)
            enabled_rules = audit_rule_service.get_enabled_rules(db)
            rule_engine = RuleEngine(enabled_rules) if enabled_rules else None

            rule_results = []
            llm_rules = []
            if rule_engine:
                rule_results = rule_engine.execute_all(full_text)
                # 分离需要LLM处理的规则
                llm_rule_types = ["llm_risk", "llm_compliance", "llm_completeness"]
                for rule in enabled_rules:
                    if rule["rule_type"] in llm_rule_types:
                        llm_rules.append(rule)

            # 4. 执行LLM语义审核 (FC-09, FC-11)
            audit_result = audit_engine.execute_audit(
                db, full_text, rule_results, llm_rules
            )

            # 5. 保存所有规则执行结果（FC-06: 未命中显示"通过"，FC-11: 完整规则信息）
            # 先按 rule_id 建立 lookup
            rule_lookup = {r.rule_id: r for r in rule_results}

            # 保存规则引擎的执行结果
            for rule_result in rule_results:
                # 获取对应的规则配置
                rule_config = next((r for r in enabled_rules if r["id"] == rule_result.rule_id), None)

                contract_risk = ContractRisk(
                    contract_id=contract_id,
                    risk_type=rule_result.rule_name,  # 使用规则名称作为风险类型
                    risk_level=rule_result.severity,
                    location={"x": 0, "y": 0, "width": 100, "height": 20},
                    description=rule_result.details or (f"命中规则: {rule_result.rule_name}" if rule_result.matched else f"规则执行: {rule_result.rule_name}"),
                    rule_id=rule_result.rule_id,
                    rule_name=rule_result.rule_name,
                    rule_type=rule_result.rule_type,
                    rule_params=rule_config.get("params", {}) if rule_config else {},
                    matched=2 if rule_result.matched else 1,  # 2=风险 1=通过
                    matched_items=rule_result.matched_items if rule_result.matched else [],
                    execution_result=rule_result.details if rule_result.matched else "执行通过",
                )
                db.add(contract_risk)

            # 保存LLM规则的执行结果
            for risk in audit_result.get("risks", []):
                if risk.get("source") == "llm":
                    rule_config = next((r for r in llm_rules if r["id"] == risk.get("rule_id")), None)

                    contract_risk = ContractRisk(
                        contract_id=contract_id,
                        risk_type=risk.get("risk_type", "llm_risk"),
                        risk_level=risk.get("severity", "low"),
                        location={"x": 0, "y": 0, "width": 100, "height": 20},
                        description=risk.get("description", ""),
                        rule_id=risk.get("rule_id"),
                        rule_name=risk.get("rule_type", "LLM规则"),  # 使用规则类型作为名称
                        rule_type=risk.get("rule_type", "llm_risk"),
                        rule_params=rule_config.get("params", {}) if rule_config else {},
                        matched=2,  # LLM命中的都是风险
                        matched_items=[],
                        execution_result=risk.get("description", ""),
                    )
                    db.add(contract_risk)

            # 7. LLM 合同类型识别
            try:
                contract_type = llm_client.identify_contract_type(full_text)
                contract.contract_type = contract_type
            except Exception as e:
                print(f"LLM 合同类型识别失败: {e}")

            contract.status = "completed"
            db.commit()

            return {
                "status": "completed",
                "contract_id": contract_id,
                "confidence": avg_confidence,
                "elements_count": len(elements_data),
                "risks_count": len(audit_result.get("risks", [])),
                "rule_matches_count": len([r for r in rule_results if r.matched]),
                "audit_execution_time_ms": audit_result.get("execution_time_ms", 0),
            }

        except Exception as e:
            contract.status = "failed"
            db.commit()
            raise e

    def get_contract(
        self, contract_id: str, db: Session,
        current_user_id: str = None, role: str = "admin"
    ) -> Optional[Contract]:
        """获取合同详情，manager 只能访问自己的合同（含历史 null 合同）"""
        query = db.query(Contract).filter(
            Contract.id == contract_id,
            Contract.is_deleted == 0,
        )
        if role == "manager" and current_user_id:
            from sqlalchemy import or_
            query = query.filter(
                or_(Contract.created_by == current_user_id, Contract.created_by.is_(None))
            )
        return query.first()

    def list_contracts(
        self, db: Session, page: int = 1, page_size: int = 20,
        current_user_id: str = None, role: str = "admin"
    ) -> Tuple[List[Contract], int]:
        """获取合同列表，manager 只能看自己上传的合同（含历史 null 合同）"""
        query = db.query(Contract).filter(Contract.is_deleted == 0)
        if role == "manager" and current_user_id:
            from sqlalchemy import or_
            query = query.filter(
                or_(Contract.created_by == current_user_id, Contract.created_by.is_(None))
            )

        total = query.count()
        contracts = query.order_by(Contract.created_at.desc()) \
            .offset((page - 1) * page_size) \
            .limit(page_size) \
            .all()

        return contracts, total

    def delete_contract(self, contract_id: str, db: Session) -> bool:
        """删除合同（软删除）"""
        contract = db.query(Contract).filter(
            Contract.id == contract_id,
            Contract.is_deleted == 0
        ).first()

        if not contract:
            return False

        contract.is_deleted = 1
        db.commit()

        return True


# 单例
contract_service = ContractService()
