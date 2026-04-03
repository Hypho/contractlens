# -*- coding: utf-8 -*-
"""
合同审核模块测试
PACT Contract: .pact/contracts/合同审核.md

运行: pytest -v
"""
import pytest
from httpx import AsyncClient
from pathlib import Path
import sys
import os

# 添加 backend 到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "backend"))

BASE_URL = "http://localhost:8002"
FIXTURES_DIR = Path(__file__).parent


@pytest.fixture
def valid_contract_path() -> Path:
    """返回有效的测试合同文件路径"""
    return FIXTURES_DIR / "1.pdf"


class TestContractUpload:
    """FC-01: 合同上传与识别"""

    @pytest.mark.asyncio
    async def test_upload_valid_contract(self, valid_contract_path: Path):
        """FC-01: 上传有效合同应返回成功"""
        async with AsyncClient(base_url=BASE_URL, timeout=60) as client:
            with open(valid_contract_path, "rb") as f:
                files = {"file": ("test_contract.pdf", f, "application/pdf")}
                response = await client.post("/api/v1/contracts/upload", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "contract_id" in data["data"]

    @pytest.mark.asyncio
    async def test_upload_valid_contract_returns_contract_id(self, valid_contract_path: Path):
        """FC-01: 返回结果应包含合同 ID"""
        async with AsyncClient(base_url=BASE_URL, timeout=60) as client:
            with open(valid_contract_path, "rb") as f:
                files = {"file": ("test_contract.pdf", f, "application/pdf")}
                response = await client.post("/api/v1/contracts/upload", files=files)

        data = response.json()
        assert data["data"]["contract_id"] is not None


class TestFileValidation:
    """FC-09 ~ FC-10: 文件格式与大小校验"""

    @pytest.mark.asyncio
    async def test_reject_invalid_format(self):
        """FC-09: 上传非 PDF/JPG/PNG 应拒绝"""
        async with AsyncClient(base_url=BASE_URL, timeout=30) as client:
            files = {"file": ("test.doc", b"fake content", "application/msword")}
            response = await client.post("/api/v1/contracts/upload", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 40001
        assert "仅支持" in data["message"]

    @pytest.mark.asyncio
    async def test_reject_file_too_large(self):
        """FC-10: 上传 >20MB 文件应拒绝"""
        large_content = b"x" * (21 * 1024 * 1024)
        async with AsyncClient(base_url=BASE_URL, timeout=30) as client:
            files = {"file": ("large_file.pdf", large_content, "application/pdf")}
            response = await client.post("/api/v1/contracts/upload", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 40002
        assert "超出限制" in data["message"]


class TestApiResponseFormat:
    """NF-03: API 响应格式"""

    @pytest.mark.asyncio
    async def test_response_format(self, valid_contract_path: Path):
        """NF-03: 所有响应应符合 {code, message, data} 格式"""
        async with AsyncClient(base_url=BASE_URL, timeout=60) as client:
            with open(valid_contract_path, "rb") as f:
                files = {"file": ("test.pdf", f, "application/pdf")}
                response = await client.post("/api/v1/contracts/upload", files=files)

        data = response.json()
        assert "code" in data
        assert "message" in data
        assert "data" in data


class TestContractList:
    """合同列表 API"""

    @pytest.mark.asyncio
    async def test_list_contracts(self):
        """获取合同列表应成功"""
        async with AsyncClient(base_url=BASE_URL, timeout=30, follow_redirects=True) as client:
            response = await client.get("/api/v1/contracts/?page=1&page_size=10")

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "items" in data["data"]
        assert "total" in data["data"]


class TestHealthCheck:
    """健康检查"""

    @pytest.mark.asyncio
    async def test_health_check(self):
        """健康检查应返回 healthy"""
        async with AsyncClient(base_url=BASE_URL, timeout=10) as client:
            response = await client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
