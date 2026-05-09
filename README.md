# 四柱预测（FastAPI + Vue3）

基于邵伟华《四柱预测学》与 `data/data.json` 规则库，采用**前后端分离**架构：四柱与大运等由后端 Python 计算；**紫微斗数本命盘**由前端使用 [iztro](https://github.com/SylarLong/iztro) 依出生资料排盘，随创建报告一并提交后端落盘，供报告页展示及 LLM（命理师专业分析、人生 K 线等）参考。

- 后端：`FastAPI`（`backend/`：HTTP 层 + `backend/core/` 命理算法）
- 前端：`Vue3 + TypeScript`（`frontend/`，依赖 `iztro` 排紫微盘）

## 项目初始化

克隆仓库后，先完成依赖与环境文件（**Windows / macOS / Linux** 通用）。

### 一键安装（推荐）

需已安装 **Python 3.9+** 与 **Node.js（含 npm）**。在项目根目录执行：

```bash
python setup_env.py
```

常用参数：

- `python setup_env.py --check-only`：只检测版本与依赖是否就绪，不执行安装。
- `python setup_env.py --init-env`：若不存在则从 `.env.example` 创建根目录 `.env` 与 `frontend/.env`（已存在则跳过）。
- `python setup_env.py --skip-pip` / `--skip-npm`：跳过对应安装步骤。

Windows 上若 `python` 不可用，可尝试 `py -3 setup_env.py`。

### 手动安装（与一键等价）

```bash
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

### 环境与 API 地址

- 默认开发环境下，前端请求 **`http://localhost:8000`**。若需修改后端地址，在 **`frontend/.env`** 中设置 `VITE_API_BASE_URL`（Vite 只读取 `frontend/` 下的 `.env`）。
- 将 `.env.example` 复制到 `frontend/.env`（macOS / Linux：`cp .env.example frontend/.env`；Windows PowerShell：`Copy-Item .env.example frontend/.env`），再按需编辑。
- 根目录 **`.env`** 供后端读取 `DEEPSEEK_API_KEY` 等；使用 `./dev.sh` 时会自动 `source` 该文件。

初始化完成后，见下文 **「启动」**。

## 架构

```text
frontend(Vue3+TS + iztro 紫微)
    --HTTP JSON（含可选 ziwei）-->  backend(FastAPI + core/)
    -->  data/*（规则库、报告 JSON、游客索引等）
```

## 功能

- 排四柱（阳历/阴历输入）
- **紫微斗数**：前端 iztro 安星，报告页「排盘结果」内与四柱同级切换查看（十二宫与 `ziweiPromptText` 文本摘要）；**不参与四柱数值计算**
- 大运/流年分析
- 胎元、命宫（四柱体系下的命宫表 + 年上起月法）
- 旺衰、格局、用神、神煞、专题预测
- 完整文本报告 / JSON 报告
- 可选 **DeepSeek**：人生 K 线（`chartPoints`）、命理师专业分析（长文）；需配置 `DEEPSEEK_API_KEY`

## 目录结构

```text
bazi-mingli/
├── backend/                # 后端（FastAPI + 命理核心）
│   ├── main.py
│   ├── schemas.py
│   ├── core/               # 四柱/报告等纯算法与数据层（原根目录 src/）
│   ├── api/
│   └── services/
├── frontend/               # Vue3 + TypeScript 前端（含 iztro 紫微排盘）
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
├── data/                   # 数据与报告、游客索引落盘
├── scripts/                # setup_env.py、start_prod.py（跨平台）
├── setup_env.py            # 根目录入口 → scripts/setup_env.py
├── start_prod.py           # 根目录入口 → scripts/start_prod.py（生产式启动）
├── dev.sh                  # 开发：前后端热重载（需 Bash：macOS / Linux / Git Bash）
├── main.py                 # CLI 四柱排盘入口（可选；无紫微）
├── requirements.txt
└── .env.example
```

## 启动

### 开发模式（热重载）

**后端（8000）**

```bash
uvicorn backend.main:app --reload --port 8000
python3 -m uvicorn backend.main:app --reload --port 8000
```

**前端**

```bash
cd frontend
npm run dev
```

macOS / Linux 可在项目根目录执行 `./dev.sh`，同时启动前后端（Bash）。Windows 请开两个终端分别运行上述两条，或使用 Git Bash 执行 `./dev.sh`。

### 生产式启动（非 dev：无 `--reload`，单端口托管构建后的前端）

会先执行 `npm run build`，再以本机默认方式启动 `uvicorn`（由 `backend/main.py` 在存在 `frontend/dist` 时托管静态站点）：

```bash
python start_prod.py
```

常用参数：`--host 0.0.0.0`、`--port 8000`、`--skip-build`（已有 `frontend/dist` 时）、`--workers 1`。启动前会读取根目录 `.env` 并入进程环境（不覆盖已导出的变量），便于配置 `DEEPSEEK_API_KEY` 等。

等价命令：`python scripts/start_prod.py ...`。

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| POST | `/api/report/create` | 创建完整报告（body 含 `guestId` 及四柱输入；**可选 `ziwei`** 为 iztro 星盘 JSON） |
| GET | `/api/report/by-id/{report_id}` | 按 ID 取已持久化报告（含 `ziwei`、`ziweiPromptText` 等） |
| POST | `/api/report/by-id/{report_id}/kline` | 异步生成人生 K 线（DeepSeek） |
| POST | `/api/report/by-id/{report_id}/pro-analysis` | 异步生成命理师专业分析（DeepSeek） |
| POST | `/api/report/generate` | 仅四柱等核心 JSON（调试用，不含紫微落盘） |
| POST | `/api/report/text` | 生成完整文本报告 |
| GET | `/guest/{guest_id}/reports` | 列出某游客的报告 ID |

完整契约见 `backend/schemas.py` 与 FastAPI `/docs`。

## 参考

- 邵伟华《四柱预测学》
- 项目内 `data/data.json`、`data/minggong.json`、排盘与 LLM 提示相关说明见 `ai-any-template.md`
