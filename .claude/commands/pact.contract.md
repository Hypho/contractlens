# /pact.contract — 行为契约生成

依据当前功能的 PID Card，生成行为契约文件。

入口检查：
  1. .pact/specs/[功能名]-pid.md 必须存在（或 PID Card 已在本会话确认）
  2. 若 specs/PAD.md 存在，检查占位符状态（见 CLAUDE.md PAD 占位符警告）

输出路径：.pact/contracts/[功能名].md（严格遵守文件命名规范）
