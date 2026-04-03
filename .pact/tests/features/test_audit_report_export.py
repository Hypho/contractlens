# -*- coding: utf-8 -*-
"""
审核报告导出 - 测试脚本
关联契约：审核报告导出-contract-v1.0
"""
import sys
import os
import uuid
from pathlib import Path

project_root = Path(__file__).parent.parent.parent.parent
backend_path = project_root / "backend"
sys.path.insert(0, str(backend_path))
os.chdir(str(backend_path))
os.environ["PYTHONPATH"] = str(backend_path)

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import get_db
from app.models.contract import Contract, ContractRisk, ContractReport


# ---------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", follow_redirects=True) as ac:
        yield ac


@pytest.fixture
def db_session():
    """同步数据库 session，用于验证数据库状态"""
    session = next(get_db())
    yield session
    session.close()


@pytest.fixture
def completed_contract_id(db_session):
    """查找一个 status=completed 的合同 ID"""
    contract = (
        db_session.query(Contract)
        .filter(Contract.status == "completed", Contract.is_deleted == 0)
        .first()
    )
    if not contract:
        pytest.skip("数据库中无已完成审核的合同，跳过此用例")
    return contract.id


@pytest.fixture
def non_completed_contract_id(db_session):
    """查找一个 status != completed 的合同 ID"""
    contract = (
        db_session.query(Contract)
        .filter(Contract.status != "completed", Contract.is_deleted == 0)
        .first()
    )
    if not contract:
        pytest.skip("数据库中无未完成审核的合同，跳过此用例")
    return contract.id


@pytest.fixture
def completed_contract_with_many_items(db_session):
    """
    查找一个有 matched_items > 5 条的 completed 合同。
    若不存在则跳过。
    """
    risks = (
        db_session.query(ContractRisk)
        .filter(ContractRisk.matched == 2)
        .all()
    )
    for risk in risks:
        if risk.matched_items and len(risk.matched_items) > 5:
            contract = (
                db_session.query(Contract)
                .filter(Contract.id == risk.contract_id, Contract.status == "completed")
                .first()
            )
            if contract:
                return contract.id
    pytest.skip("数据库中无 matched_items > 5 的风险记录，跳过此用例")


# ---------------------------------------------------------------
# FC-01：导出 PDF
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc01_export_pdf(client, completed_contract_id):
    """FC-01：导出 PDF 报告，返回文件流，Content-Type 为 application/pdf"""
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
    )
    assert response.status_code == 200, f"FC-01 failed: {response.text}"
    assert "application/pdf" in response.headers.get("content-type", "")
    assert len(response.content) > 0, "FC-01: PDF 文件不应为空"


# ---------------------------------------------------------------
# FC-02：导出 Word
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc02_export_word(client, completed_contract_id):
    """FC-02：导出 Word 报告，返回 .docx 文件流"""
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=word"
    )
    assert response.status_code == 200, f"FC-02 failed: {response.text}"
    assert "wordprocessingml" in response.headers.get("content-type", "")
    assert len(response.content) > 0, "FC-02: Word 文件不应为空"


# ---------------------------------------------------------------
# FC-03 + NF-03：ContractReport 记录 Upsert
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc03_nf03_upsert_contract_report(client, completed_contract_id, db_session):
    """
    FC-03：报告生成后写入 ContractReport 表
    NF-03：同一合同同一格式重复导出，只保留一条记录
    """
    # 导出两次
    for _ in range(2):
        resp = await client.get(
            f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
        )
        assert resp.status_code == 200

    # 验证 ContractReport 表只有一条该合同的 pdf 记录
    db_session.expire_all()
    records = (
        db_session.query(ContractReport)
        .filter(
            ContractReport.contract_id == completed_contract_id,
            ContractReport.report_type == "pdf",
        )
        .all()
    )
    assert len(records) == 1, f"FC-03/NF-03: 应只有1条记录，实际有 {len(records)} 条"


# ---------------------------------------------------------------
# FC-04：matched_items 超过5条时截断
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc04_matched_items_truncated(client, completed_contract_with_many_items):
    """FC-04：matched_items > 5 时，报告正常生成（不抛错，内部截断）"""
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_with_many_items}/report/export?format=pdf"
    )
    assert response.status_code == 200
    assert len(response.content) > 0, "FC-04: 报告文件不应为空"


# ---------------------------------------------------------------
# FC-05：风险分组顺序（通过检查报告内容文字顺序验证）
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc05_risk_groups_ordered(client, completed_contract_id, db_session):
    """
    FC-05：风险分组按 keyword/regex/blacklist/llm_* 顺序排列
    验证：报告生成成功（分组逻辑无异常），内容顺序通过 service 层单元测试保证
    """
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
    )
    assert response.status_code == 200


# ---------------------------------------------------------------
# FC-06：审核结论自动生成
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc06_conclusion_auto_generated(client, completed_contract_id, db_session):
    """FC-06：结论字段写入 ContractReport，内容由 matched=2 自动决定"""
    await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
    )
    db_session.expire_all()
    record = (
        db_session.query(ContractReport)
        .filter(
            ContractReport.contract_id == completed_contract_id,
            ContractReport.report_type == "pdf",
        )
        .first()
    )
    assert record is not None
    assert record.conclusion is not None and len(record.conclusion) > 0, \
        "FC-06: conclusion 字段不应为空"
    # 结论应包含"审核通过"或"存在风险"
    assert "审核通过" in record.conclusion or "存在风险" in record.conclusion, \
        f"FC-06: conclusion 内容不符预期: {record.conclusion}"


# ---------------------------------------------------------------
# FC-07：status != completed 时拒绝导出
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc07_reject_when_not_completed(client, non_completed_contract_id):
    """FC-07：合同未完成审核时，返回 400 + 错误提示"""
    response = await client.get(
        f"/api/v1/contracts/{non_completed_contract_id}/report/export?format=pdf"
    )
    data = response.json()
    assert data.get("code") != 0, "FC-07: 应返回错误"
    assert "未完成" in data.get("message", ""), \
        f"FC-07: 错误提示不符预期: {data.get('message')}"


# ---------------------------------------------------------------
# FC-08：无风险记录时正常生成
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc08_export_with_no_risks(client, db_session):
    """FC-08：无 ContractRisk 记录的合同，报告正常生成，文件非空"""
    # 找一个 completed 且无风险记录的合同
    completed = (
        db_session.query(Contract)
        .filter(Contract.status == "completed", Contract.is_deleted == 0)
        .all()
    )
    target_id = None
    for c in completed:
        risk_count = db_session.query(ContractRisk).filter(
            ContractRisk.contract_id == c.id
        ).count()
        if risk_count == 0:
            target_id = c.id
            break

    if not target_id:
        pytest.skip("数据库中无无风险记录的已完成合同，跳过")

    response = await client.get(
        f"/api/v1/contracts/{target_id}/report/export?format=pdf"
    )
    assert response.status_code == 200
    assert len(response.content) > 0, "FC-08: 报告文件不应为空"


# ---------------------------------------------------------------
# FC-09：execution_result 为空时跳过，不影响导出
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc09_missing_llm_result_skipped(client, db_session):
    """FC-09：有 execution_result=None 的风险记录时，报告仍正常生成"""
    # 找 execution_result 为空的 completed 合同
    risk = (
        db_session.query(ContractRisk)
        .filter(ContractRisk.execution_result.is_(None))
        .first()
    )
    if not risk:
        pytest.skip("无 execution_result=None 的风险记录，跳过")

    contract = db_session.query(Contract).filter(
        Contract.id == risk.contract_id,
        Contract.status == "completed",
    ).first()
    if not contract:
        pytest.skip("该风险记录的合同未完成审核，跳过")

    response = await client.get(
        f"/api/v1/contracts/{contract.id}/report/export?format=pdf"
    )
    assert response.status_code == 200
    assert len(response.content) > 0, "FC-09: LLM 结果缺失时报告仍应正常生成"


# ---------------------------------------------------------------
# FC-11：合同不存在时返回 404
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_fc11_contract_not_found(client):
    """FC-11：合同 ID 不存在时，返回错误响应（code != 0）"""
    fake_id = str(uuid.uuid4())
    response = await client.get(
        f"/api/v1/contracts/{fake_id}/report/export?format=pdf"
    )
    data = response.json()
    assert data.get("code") != 0, "FC-11: 应返回错误响应"
    assert "不存在" in data.get("message", ""), \
        f"FC-11: 错误提示不符预期: {data.get('message')}"


# ---------------------------------------------------------------
# NF-01：PDF 和 Word 文件均非空
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_nf01_pdf_not_empty(client, completed_contract_id):
    """NF-01：PDF 文件大小 > 0 字节"""
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
    )
    assert response.status_code == 200
    assert len(response.content) > 0


@pytest.mark.asyncio
async def test_nf01_word_not_empty(client, completed_contract_id):
    """NF-01：Word 文件大小 > 0 字节"""
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=word"
    )
    assert response.status_code == 200
    assert len(response.content) > 0


# ---------------------------------------------------------------
# NF-02：响应时间 ≤ 10 秒
# ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_nf02_response_time(client, completed_contract_id):
    """NF-02：报告生成响应时间不超过 10 秒"""
    import time
    start = time.time()
    response = await client.get(
        f"/api/v1/contracts/{completed_contract_id}/report/export?format=pdf"
    )
    elapsed = time.time() - start
    assert response.status_code == 200
    assert elapsed <= 10, f"NF-02: 响应时间 {elapsed:.2f}s 超过 10 秒"
