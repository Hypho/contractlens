# -*- coding: utf-8 -*-
"""
合同模板比对模块测试
PACT Contract: .pact/contracts/模板比对.md

运行: pytest -v
"""
import pytest
from httpx import AsyncClient
from pathlib import Path
import sys
import os

# 添加 backend 到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "backend"))

BASE_URL = "http://localhost:8006"
FIXTURES_DIR = Path(__file__).parent


@pytest.fixture
def template_path() -> Path:
    """返回有效的测试模板文件路径"""
    return FIXTURES_DIR / "1.pdf"


@pytest.fixture
def contract_path() -> Path:
    """返回有效的测试合同文件路径"""
    return FIXTURES_DIR / "2.pdf"


class TestTemplateComparisonUpload:
    """FC-01: 模板比对上传"""

    @pytest.mark.asyncio
    async def test_upload_both_files(self, template_path: Path, contract_path: Path):
        """FC-01: 同时上传模板和合同应返回比对任务 ID"""
        async with AsyncClient(base_url=BASE_URL, timeout=120) as client:
            with open(template_path, "rb") as tf, open(contract_path, "rb") as cf:
                files = {
                    "template_file": ("template.pdf", tf, "application/pdf"),
                    "contract_file": ("contract.pdf", cf, "application/pdf"),
                }
                response = await client.post("/api/v1/contracts/compare", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "comparison_id" in data["data"]


class TestFileValidation:
    """FC-08 ~ FC-10: 文件格式与大小校验"""

    @pytest.mark.asyncio
    async def test_reject_invalid_template_format(self, contract_path: Path):
        """FC-08: 模板文件格式不符应拒绝"""
        async with AsyncClient(base_url=BASE_URL, timeout=30) as client:
            with open(contract_path, "rb") as cf:
                files = {
                    "template_file": ("template.doc", b"fake content", "application/msword"),
                    "contract_file": ("contract.pdf", cf, "application/pdf"),
                }
                response = await client.post("/api/v1/contracts/compare", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 40001

    @pytest.mark.asyncio
    async def test_reject_invalid_contract_format(self, template_path: Path):
        """FC-09: 合同文件格式不符应拒绝"""
        async with AsyncClient(base_url=BASE_URL, timeout=30) as client:
            with open(template_path, "rb") as tf:
                files = {
                    "template_file": ("template.pdf", tf, "application/pdf"),
                    "contract_file": ("contract.doc", b"fake content", "application/msword"),
                }
                response = await client.post("/api/v1/contracts/compare", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 40001

    @pytest.mark.asyncio
    async def test_reject_file_too_large(self):
        """FC-10: 单文件超过 20MB 应拒绝"""
        large_content = b"x" * (21 * 1024 * 1024)
        async with AsyncClient(base_url=BASE_URL, timeout=30) as client:
            files = {
                "template_file": ("template.pdf", large_content, "application/pdf"),
                "contract_file": ("contract.pdf", b"test", "application/pdf"),
            }
            response = await client.post("/api/v1/contracts/compare", files=files)

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 40002


class TestComparisonResult:
    """FC-03 ~ FC-06: 比对结果"""

    @pytest.mark.asyncio
    async def test_comparison_returns_differences(self, template_path: Path, contract_path: Path):
        """FC-03: 比对应返回差异列表"""
        # TODO: 实现测试
        pass

    @pytest.mark.asyncio
    async def test_comparison_returns_location(self, template_path: Path, contract_path: Path):
        """FC-04: 比对应返回差异位置"""
        # TODO: 实现测试
        pass

    @pytest.mark.asyncio
    async def test_comparison_returns_similarity(self, template_path: Path, contract_path: Path):
        """FC-05: 比对应返回相似度"""
        # TODO: 实现测试
        pass


class TestWarningCases:
    """FC-11 ~ FC-12: 警告和差异报告"""

    @pytest.mark.asyncio
    async def test_low_similarity_warning(self):
        """FC-11: 相似度过低应返回警告"""
        # TODO: 使用完全不相关的两份文档测试
        pass

    @pytest.mark.asyncio
    async def test_page_count_difference(self):
        """FC-12: 页数不同应在报告中标注"""
        # TODO: 使用不同页数的文档测试
        pass


class TestApiResponseFormat:
    """NF-03: API 响应格式"""

    @pytest.mark.asyncio
    async def test_response_format(self):
        """NF-03: 所有响应应符合 {code, message, data} 格式"""
        # TODO: 实现测试
        pass
