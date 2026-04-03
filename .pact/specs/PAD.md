# PAD — 合同审核产品结构文档
版本：v2.0 | 最后更新：2026-04-02

## 产品定位
**ContractLens** — 合同智能审核开源框架：面向开发者和企业团队的智能化合同审查与凭证处理框架，提供可开箱即用的 OCR 识别、要素提取、风险检测、报告导出能力，支持二次开发与行业定制。

**核心用户（两类）：**
- **框架使用者**：希望快速搭建合同审核系统的开发者/技术团队
- **最终使用者**：通过框架搭建的系统进行合同审核的业务人员（审核员/客户经理等）

## 核心实体

### Contract（合同）
| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| id | uuid | 唯一标识 | 是 |
| file_name | string | 文件名 | 是 |
| file_path | string | 存储路径 | 是 |
| file_type | string | 文件类型（pdf/jpg/png） | 是 |
| file_size | integer | 文件大小（字节） | 是 |
| page_count | integer | 页数 | 否 |
| status | string | 状态 | 是 |
| contract_type | string | 合同类型 | 否 |
| confidence | float | OCR 置信度 | 否 |
| is_deleted | integer | 软删除标记（0=正常，1=已删除） | 是 |
| created_at | datetime | 创建时间 | 是 |
| updated_at | datetime | 更新时间 | 是 |

状态机：created（待处理） → processing（处理中） → completed（已完成） → failed（失败）

关联：一份合同有多个 ContractElement（要素）和多个 ContractRisk（风险标注）

### ContractElement（合同要素）
| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| id | uuid | 唯一标识 | 是 |
| contract_id | uuid | 关联合同 ID | 是 |
| element_type | string | 要素类型 | 是 |
| element_value | text | 要素值 | 是 |
| location | json | 位置坐标（x, y, width, height） | 否 |
| confidence | float | 置信度 | 否 |
| created_at | datetime | 创建时间 | 是 |

要素类型枚举：
- party_a（甲方）
- party_b（乙方）
- amount（合同金额）
- signing_date（签约时间）
- contract_no（合同编号）
- payment_method（付款方式）
- payment_cycle（付款周期）
- subject_matter（交易标的）
- validity_period（有效期）
- signature_text（签章文字）

### ContractRisk（合同风险标注）
| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| id | uuid | 唯一标识 | 是 |
| contract_id | uuid | 关联合同 ID | 是 |
| risk_type | string | 风险类型/规则名称 | 是 |
| risk_level | string | 风险等级（low/medium/high） | 是 |
| location | json | 风险位置 | 是 |
| description | text | 风险描述 | 否 |
| rule_id | uuid | 关联规则 ID | 否 |
| rule_name | string | 规则名称 | 否 |
| rule_type | string | 规则类型（keyword/regex/llm_risk等） | 否 |
| rule_params | json | 规则参数 | 否 |
| matched | integer | 执行结果（0=未执行 1=通过 2=风险） | 否 |
| matched_items | json | 命中内容列表 | 否 |
| execution_result | text | LLM分析结果或执行说明 | 否 |
| created_at | datetime | 创建时间 | 是 |

风险类型枚举：
- keyword（关键词规则）
- regex（正则规则）
- blacklist（黑名单规则）
- llm_risk（LLM风险检测）
- llm_compliance（LLM合规检查）
- llm_completeness（LLM完整性检查）
- 其他自定义规则名称

### ContractComparison（合同比对记录）
| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| id | uuid | 唯一标识 | 是 |
| contract_id | uuid | 待审合同 ID | 是 |
| template_id | uuid | 模板合同 ID | 是 |
| differences | json | 差异详情 | 是 |
| summary | text | 差异摘要 | 否 |
| created_at | datetime | 创建时间 | 是 |

### ContractReport（审核报告）
| 字段 | 类型 | 说明 | 必填 |
|------|------|------|------|
| id | uuid | 唯一标识 | 是 |
| contract_id | uuid | 关联合同 ID | 是 |
| report_path | string | 报告文件路径 | 是 |
| report_type | string | 报告类型（pdf） | 是 |
| conclusion | text | 审核结论 | 否 |
| created_at | datetime | 创建时间 | 是 |

## 全局规则
- 删除策略：软删除（is_deleted = 0 表示正常，= 1 表示已删除）
- 时间格式：ISO 8601（YYYY-MM-DDTHH:MM:SS）
- 状态变更：记录操作人和时间
- 错误展示：对用户显示友好提示，不暴露技术细节
- 文件存储：本地文件系统，路径存入数据库

## 权限模型
| 角色 | 数据范围 | 限制 |
|------|---------|------|
| 审核员 | 所有合同 | 只能审核，不能删除 |
| 客户经理 | 自己上传的合同 | 可上传、查看、申请审核 |
| 管理员 | 所有数据 | 全部权限 |

## 开源框架附加要求
- 无硬编码敏感信息（API Key、密码等），一律通过环境变量配置
- 系统名称、LLM 服务、审核规则均可通过配置文件定制
- 代码注释和文档面向二次开发者
- 提供 `.env.example` 模板和部署说明

## 明确不做
- 不做电子签章（数字签名）
- 不做多文件批量上传
- 不做并发冲突处理
- 不做移动端适配

## 版本历史
| 版本 | 日期 | 变更 |
|------|------|------|
| v1.0 | 2026-03-31 | 初始版本（成都银行 Demo） |
| v2.0 | 2026-04-02 | 定位变更为开源框架，去品牌化，移除硬编码 |
