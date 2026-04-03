# /pact.pid — 功能意图定义

依据开发者描述，生成当前功能的 PID Card，并执行边界检测。

执行内容：
  1. 读取 .pact/scope/boundaries.md，执行边界检测
  2. 若 specs/FDG.md 已存在，读取确认当前功能依赖关系
  3. 若队列中有 3+ 个未开始功能且 FDG 未生成，提示执行 /pact.scope

输出路径：.pact/specs/[功能名]-pid.md（严格遵守文件命名规范）
更新 state.md：功能名字段写入与文件名完全一致的功能名
