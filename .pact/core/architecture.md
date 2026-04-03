# architecture.md — 项目架构
> 冷层：按需读取，不在会话启动时强制加载。
> 最后更新：2026-04-03

## 目录结构
```
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── v1/
│   │   │   │   ├── contract/  # 合同审核 API
│   │   │   │   ├── document/  # 文档处理 API
│   │   │   │   └── auth/      # 认证 API
│   │   │   └── deps.py        # 依赖注入
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── database.py
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── schemas/           # Pydantic 请求/响应模型
│   │   ├── services/          # 业务逻辑层
│   │   ├── utils/             # 工具函数
│   │   │   ├── ocr/           # PaddleOCR 封装
│   │   │   └── llm/           # DeepSeek LLM 封装
│   │   └── main.py
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   ├── requirements.txt
│   ├── .env.example           # 环境变量模板
│   ├── Dockerfile             # 容器镜像
│   └── init_db.py
│
├── frontend/                   # React 前端
│   ├── src/
│   │   ├── components/        # 通用组件
│   │   ├── pages/             # 页面
│   │   ├── services/          # API 调用
│   │   ├── stores/            # 状态管理
│   │   ├── types/             # TypeScript 类型
│   │   └── utils/
│   ├── public/
│   ├── nginx.conf             # Nginx 配置（容器部署）
│   ├── Dockerfile             # 容器镜像
│   ├── package.json
│   └── vite.config.ts
│
├── data/                       # 数据目录（SQLite DB）
├── uploads/                    # 上传文件临时目录
├── exports/                    # 导出报告目录
│
└── docker-compose.yml           # 容器编排
│
└── docs/                       # 项目文档
```

## 模块划分
| 模块 | 路径 | 职责 |
|------|------|------|
| 合同审核 | backend/app/api/v1/contract | 合同比对、完整性检查、条款提取 |
| 凭证分类 | backend/app/api/v1/document | 证件/凭证 OCR 识别与分类 |
| 语义识别 | backend/app/services/llm | 复杂文档语义分析、关键要素提取 |
| OCR 引擎 | backend/app/utils/ocr | PaddleOCR 封装与调用 |
| 报告生成 | backend/app/services/report | 审核报告生成与导出 |
| 前端 UI | frontend/src/pages | 界面展示与交互 |

## 外部依赖
| 库名 | 用途 | 版本 | 引入日期 |
|------|------|------|---------|
| fastapi | Web 框架 | 0.109+ | 2026-03-31 |
| uvicorn | ASGI 服务器 | 0.27+ | 2026-03-31 |
| sqlalchemy | ORM | 2.0+ | 2026-03-31 |
| pypaddleocr | OCR 识别 | 2.7+ | 2026-03-31 |
| openai | LLM 调用（DeepSeek 兼容） | 1.0+ | 2026-03-31 |
| pydantic | 数据验证 | 2.0+ | 2026-03-31 |
| python-multipart | 文件上传 | 0.0.6+ | 2026-03-31 |
| reportlab | PDF 报告生成 | 4.1+ | 2026-03-31 |
| python-docx | Word 报告生成 | 1.1+ | 2026-04-02 |
| python-jose[cryptography] | JWT 生成与验证 | 3.3.0 | 2026-04-03 |
| passlib[bcrypt] | 密码哈希 | 1.7.4 | 2026-04-03 |

## 架构决策
| 日期 | 决策 | 原因 |
|------|------|------|
| 2026-03-31 | 使用 SQLite 数据库 | MVP 阶段轻量级、快速启动 |
| 2026-03-31 | OCR 使用 PaddleOCR | 开源、支持多种文档类型 |
| 2026-03-31 | LLM 使用 DeepSeek V3 | 中文理解强、兼容 OpenAI 协议 |
| 2026-04-03 | Docker 容器化部署 | 标准化交付，一键启动，支持生产环境 |
