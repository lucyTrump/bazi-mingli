# Python Backend API

**Description**: 使用 Python 3 开发后端 API（推荐 FastAPI 或 Flask），为四柱预测系统提供服务。

**When to use**: 创建/修改后端接口、数据库操作、计算逻辑、认证等。

**Instructions**:
1. 使用 FastAPI（如果项目已用）或 Flask，Pydantic 做数据验证。
2. 若项目无既定约定，可统一返回格式；本仓库 FastAPI 多为直接 Pydantic 模型 / dict，遵循现有路由即可。
3. 本项目主要接口：`/api/report/create`（含可选 `ziwei` 紫微 JSON）、`/api/report/by-id/{id}`、`/api/report/generate` 等；见 `backend/api/report.py`。
4. 类型提示严格，使用 typing 和 Pydantic models。
5. 错误处理：统一异常处理，返回友好错误信息。
6. 安全性：验证输入时间格式，防止注入。
7. 文档：使用 FastAPI 的自动 Swagger。

**Notes**:
- 复杂命理计算放在后端，减少前端负担。
- 本项目路由以 `/api/report/*` 为主（非 `/api/pillars/*`）；创建报告时可带可选字段 `ziwei`（前端 iztro 紫微 JSON）。
- 注意性能（排盘算法可缓存）。