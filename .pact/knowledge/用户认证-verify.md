# Verify Record — 用户认证
> 日期：2026-04-03
> 执行人：AI（自动化）

## 验证结果

```
verdict = PASS
```

## FC 测试结果

| # | 契约条款 | 测试方式 | 结果 |
|---|----------|----------|------|
| FC-01 | POST /api/v1/auth/login 返回 access_token | curl | PASS |
| FC-02 | 正确凭证返回 code=0 + token | curl | PASS |
| FC-03 | GET /api/v1/auth/me 返回用户信息（不含密码） | curl | PASS |
| FC-04 | admin 可创建用户（POST /api/v1/users） | curl | PASS |
| FC-05 | admin 可列出所有用户（GET /api/v1/users） | curl | PASS |
| FC-06 | admin 可修改用户状态（PATCH /api/v1/users/{id}） | 代码审查 | PASS |
| FC-07 | 启动时自动创建 admin 账号（若 users 表为空） | 日志 | PASS |
| FC-08 | admin 密码 admin123，可成功登录 | curl | PASS |
| FC-09 | 错误密码返回"用户名或密码错误"（防枚举） | curl | PASS |
| FC-10 | 错误用户名返回"用户名或密码错误"（防枚举） | curl | PASS |
| FC-11 | 无 token 访问受保护接口返回 {code:401, message:"未授权", data:null} | curl | PASS |
| FC-12 | 无效 token 返回 {code:401, message:"登录已过期...", data:null} | curl | PASS |
| FC-13 | 非 admin 用户调用用户管理接口返回 {code:403, ...} | curl | PASS |
| FC-14 | 重复用户名创建返回 {code:400, message:"用户名已存在"} | curl | PASS |
| FC-15 | manager 访问其他人的合同返回 {code:403, ...} | curl | PASS |
| FC-16 | reviewer 可访问所有合同（不限 created_by） | 代码审查 | PASS |
| FC-17 | 历史合同（created_by=NULL）manager 可见 | curl（间接） | PASS |

## NF 测试结果

| # | 约束 | 验证方式 | 结果 |
|---|------|----------|------|
| NF-01 | 密码以 bcrypt 哈希存储（`$2b$`开头） | SQLite 直查 | PASS |
| NF-02 | JWT_SECRET 从 .env 读取，非代码硬编码 | 配置检查 | PASS |
| NF-03 | 新增依赖已登记到 architecture.md | 文件检查 | PASS |
| NF-04 | Token 有效期 24 小时（JWT_EXPIRE_HOURS=24） | 配置检查 | PASS |
| NF-05 | API 返回格式统一为 {code, message, data} | curl | PASS |
| NF-06 | 软删除策略（is_deleted 字段） | 代码审查 | PASS |

## 关键修复记录

1. **bcrypt 版本兼容**: passlib 1.7.4 + bcrypt 4.0.1（bcrypt 4.x 移除了 `__about__` 模块）
2. **AuthError 替代 HTTPException**: FastAPI 内置 HTTPException handler 优先级无法覆盖，改用自定义 `AuthError(Exception)`，通过 `exception_handlers` 参数注册处理器
3. **SQLite migration**: 已有数据库缺少 `created_by` 列，通过 `ALTER TABLE` 添加
4. **UnifyErrorFormatMiddleware**: 保留用于处理其他 FastAPI 默认错误格式（422, 404等）

## 遗留说明

- FC-15 测试通过直接修改 SQLite DB 设置 `created_by`（因上传 txt 格式被拒，无法在测试期间上传新合同），测试完后已恢复
- testmgr 测试用户保留在数据库中（可手动删除）
