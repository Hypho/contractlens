# constitution.md — 项目宪法
> 温层：build / ship 时读取。只放不变的硬约束。
> 最后更新：2026-04-03

## 产品概要
名称：ContractLens（合同智能审核开源框架）
描述：面向开发者的智能化合同审查与凭证处理框架，支持 OCR 识别、文档比对、要素提取、语义识别，可二次开发与行业定制
阶段：开源框架

## 技术栈
```
项目类型：Python 全栈
前端：React 18 + TypeScript + Vite
后端：FastAPI (Python 3.11+)
数据库：SQLite + SQLAlchemy (ORM)
AI能力：PaddleOCR + DeepSeek V3 (兼容 OpenAI API)
```

## 测试命令
```
L1（单元，~10s）：pytest -k "unit" -v
L2（冒烟，~30s）：pytest -k "fc01 or fc02" -v
L3（完整，~60s+）：pytest -v && npm run test:e2e
```

## 代码约束
- 删除策略：软删除（is_deleted 字段，WHERE is_deleted = 0）
- API 返回格式：统一 Response[T] 模型
  ```json
  {
    "code": 0,        // 0=成功，非0=失败
    "message": "",    // 提示信息
    "data": {}        // 数据体，可为 null
  }
  ```
- 命名规范：
  - Python：snake_case（变量/函数/方法）
  - TypeScript：camelCase（变量/函数）+ PascalCase（组件/类）
  - 数据库表：snake_case（如 contract_info）
  - 数据库字段：snake_case
- 错误处理：对外显示友好提示，内部日志记录详细堆栈
- 新增依赖：必须在 architecture.md 登记

## 严禁事项
- 不允许修改已完成功能的数据库字段名或表结构
- 不允许新增顶级目录而不更新 architecture.md
- 不允许直接删除数据库记录（必须软删除）
- 敏感信息（密钥、凭据）不得硬编码，需通过环境变量管理
- 不允许在代码中出现具体客户名称或品牌内容（开源框架要求）

## 已完成功能
| 功能 | 完成日期 | 契约文件 | Verify |
|------|---------|---------|---------|
| 合同上传 | 2026-03-31 | - | 手动验证 |
| 合同列表 | 2026-03-31 | - | 手动验证 |
| 合同审核（OCR+要素+风险） | 2026-03-31 | - | 手动验证 |
| 模板比对 | 2026-03-31 | .pact/contracts/模板比对.md | 手动验证 |
| 凭证处理（分类+要素） | 2026-03-31 | .pact/contracts/凭证分类.md, 凭证要素抽取.md | 手动验证 |
| 审核点配置化 | 2026-04-01 | .pact/contracts/审核点配置化.md | 手动验证 |
| 审核结果详尽呈现 | 2026-04-01 | .pact/contracts/审核结果详尽呈现.md | 自动化+手动 |
| 审核报告导出 | 2026-04-02 | .pact/contracts/审核报告导出.md | 自动化+手动 |
| 用户认证 | 2026-04-03 | .pact/contracts/用户认证.md | 自动化 |
| 合同条款编号连续性 | 2026-04-03 | .pact/contracts/合同条款编号连续性.md | 人工验收 |
| LLM审核规则库扩充（+3条） | 2026-04-03 | .pact/contracts/LLM审核规则库扩充.md | LLM直接验证 |
