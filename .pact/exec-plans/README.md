# 执行计划目录

大功能（跨 3+ 模块 / Schema 变更 / 2+ 会话 / 3+ 上游依赖）的计划文件。

由 `/pact.pid` 自动生成草稿，人工确认后才能进入 `/pact.contract`。
功能完成归档后，将计划文件从 `active/` 移入 `completed/`。
