# -*- coding: utf-8 -*-
"""
PaddleOCR API 封装
使用远程 API 服务
"""
import json
import time
from typing import Tuple, List, Optional
import requests
from app.core.config import settings


class OCREngine:
    """PaddleOCR API 引擎封装"""

    _instance: Optional["OCREngine"] = None

    API_URL = "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs"
    TOKEN = "e8c7498562477729c776e4d029681a8040193678"
    MODEL = "PaddleOCR-VL-1.5"

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        print("PaddleOCR API 引擎初始化完成")
        self._initialized = True

    def recognize(self, file_path: str) -> Tuple[List[dict], float, int]:
        """
        识别图片中的文字，直接返回原始文本

        Returns:
            (
                results: List[{"text": str, "confidence": float, "bbox": ...}],
                avg_confidence: float,
                page_count: int
            )
        """
        headers = {"Authorization": f"bearer {self.TOKEN}"}

        optional_payload = {
            "useDocOrientationClassify": False,
            "useDocUnwarping": False,
            "useChartRecognition": False,
        }

        data = {
            "model": self.MODEL,
            "optionalPayload": json.dumps(optional_payload)
        }

        with open(file_path, "rb") as f:
            files = {"file": f}
            job_response = requests.post(
                self.API_URL,
                headers=headers,
                data=data,
                files=files,
                timeout=120
            )

        if job_response.status_code != 200:
            raise RuntimeError(f"OCR API 请求失败: {job_response.status_code} - {job_response.text}")

        job_id = job_response.json()["data"]["jobId"]

        # 轮询结果
        while True:
            job_result = requests.get(f"{self.API_URL}/{job_id}", headers=headers, timeout=30)
            if job_result.status_code != 200:
                raise RuntimeError(f"OCR 结果查询失败: {job_result.status_code}")

            state = job_result.json()["data"]["state"]

            if state == "done":
                result_url = job_result.json()["data"]["resultUrl"]["jsonUrl"]
                jsonl_response = requests.get(result_url, timeout=30)
                jsonl_response.raise_for_status()

                # 解析每页结果，保留页码信息
                all_items = []
                page_count = 0
                for line in jsonl_response.text.strip().split("\n"):
                    line = line.strip()
                    if not line:
                        continue
                    result_data = json.loads(line)["result"]
                    page_count += 1
                    for layout_result in result_data.get("layoutParsingResults", []):
                        markdown_text = layout_result.get("markdown", {}).get("text", "")
                        if markdown_text:
                            all_items.append({
                                "text": markdown_text,
                                "page": page_count,
                                "confidence": 0.9,
                            })

                return all_items, 0.9, page_count

            elif state == "failed":
                error_msg = job_result.json()["data"].get("errorMsg", "未知错误")
                raise RuntimeError(f"OCR 处理失败: {error_msg}")

            elif state in ("pending", "running"):
                print(f"OCR 处理中... state: {state}")
                time.sleep(5)
            else:
                raise RuntimeError(f"OCR 未知状态: {state}")

    def is_original(self, file_path: str) -> Tuple[bool, float]:
        """
        判断文档是原件还是复印件
        """
        from PIL import Image, ImageFilter
        import numpy as np

        try:
            img = Image.open(file_path).convert("L")
            img_array = np.array(img)

            laplacian = img.filter(ImageFilter.Kernel(
                size=(3, 3),
                kernel=[-1, -1, -1, -1, 8, -1, -1, -1, -1],
            ))
            laplacian_array = np.array(laplacian)
            sharpness = np.var(laplacian_array)

            is_original = sharpness > 1000

            return is_original, float(sharpness)
        except Exception as e:
            print(f"原件/复印件判断失败: {e}")
            return True, 0.0


# 单例
ocr_engine = OCREngine()
