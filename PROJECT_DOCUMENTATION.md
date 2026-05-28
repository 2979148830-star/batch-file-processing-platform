# 通用批量文件处理项目完成文档

本文档记录当前工作区已经生成的完整项目结构、关键文件路径、文件职责和运行方式。源码已按路径落盘，可直接打开、修改和运行。

## 已完成功能

- 前端 Vue 页面：文件上传、文件夹上传、ZIP 上传、图文下拉式批处理操作选择、自定义批处理逻辑填写、AI 参数配置、任务表格、结果表格、AI 详细工作面板和报告下载按钮。
- 后端 FastAPI 服务：接收多文件上传、保存相对路径、ZIP 安全解压、按文件顺序逐个调用 AI、本地回退处理、任务状态持久化。
- AI 接口：支持 OpenAI / Anthropic / Azure OpenAI 风格接口，以及自定义 `API URL + API Key + 模型 + 自定义请求头`；API Key 只在任务运行时使用，不写入任务 JSON 或报告。
- 输出能力：生成处理后的文件、`report.json`、`report.html`、`report.pdf`，并支持打包下载 ZIP。
- 任务管理：后端已实现真实任务列表、任务详情、任务删除、单个处理文件下载、全部结果 ZIP 下载。
- 前端联动：最近任务/全部任务表已接入后端 `/api/tasks`，结果表中的输出文件路径已接入单文件下载接口。
- 稳定性增强：上传重复路径检查、上传体积限制、ZIP 单文件/总量限制、ZIP 路径穿越防护、AI JSON 容错解析均已实现。
- DeepSeek 修复：后端已支持 DeepSeek OpenAI 格式和 DeepSeek Anthropic 格式；`https://api.deepseek.com/anthropic` 不再被错误拼接成 `/chat/completions`。
- AI 配置优化：前端 AI 配置区改为更接近 Cline 的兼容结构，支持更多 provider 预设、显式接口格式切换、自定义请求头和“测试连通性”按钮。
- 模型名清洗：后端会自动移除模型名中混入的 `[1m]`、`[0m]` 等终端控制字符，避免请求模型名错误。
- 报告增强：HTML/PDF 报告新增任务操作、规则名称、文件总数、完成数和失败数摘要。
- 启动脚本：Windows PowerShell 和 macOS/Linux Shell 脚本均已提供。
- 一键启动应用：已新增 `一键启动应用.bat` / `start_app.bat`，会自动检查依赖、启动前后端、等待服务就绪并打开前端。
- 前端端口策略：前端固定使用 `http://127.0.0.1:5173`；如果 5173 已经是本项目页面则直接复用，如果被其他服务占用则提示先释放端口。
- 停止应用：已新增 `停止应用.bat` / `stop_app.bat`，可停止由一键启动器拉起的后台服务。
- 前端结构优化：`App.vue` 已收敛为应用外壳和页面导航，首页、API 文档、帮助页拆到独立页面组件，工作台状态与接口调用集中到 `useBatchWorkspace.js`。

## 项目结构

```text
D:\Batch file
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── .env.example
│   └── src/
│       ├── App.vue
│       ├── pages/
│       │   ├── HomePage.vue
│       │   ├── ApiDocsPage.vue
│       │   └── HelpPage.vue
│       ├── composables/
│       │   └── useBatchWorkspace.js
│       ├── context/
│       │   └── batchWorkspace.js
│       ├── main.js
│       └── style.css
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       ├── models.py
│       ├── settings.py
│       ├── security.py
│       ├── task_store.py
│       ├── processor.py
│       ├── ai_client.py
│       └── reports.py
├── config/
│   └── ai_config.example.json
├── scripts/
│   ├── start_app.ps1
│   ├── stop_app.ps1
│   ├── start_all.ps1
│   ├── start_backend.ps1
│   ├── start_frontend.ps1
│   ├── start_backend.sh
│   └── start_frontend.sh
├── .gitignore
├── start_app.bat
├── stop_app.bat
├── 一键启动应用.bat
├── 停止应用.bat
├── README.md
└── PROJECT_DOCUMENTATION.md
```

## 文件内容索引

| 路径 | 内容与职责 |
| --- | --- |
| `frontend/index.html` | Vite 单页应用入口，挂载 `#app`。 |
| `frontend/package.json` | Vue 3、Vite、lucide 图标依赖；包含 `dev`、`build`、`preview` 脚本。 |
| `frontend/vite.config.js` | Vite + Vue 插件配置。 |
| `frontend/.env.example` | 前端 API 地址示例：`VITE_API_BASE=http://127.0.0.1:8000`。 |
| `frontend/src/main.js` | 创建 Vue 应用并引入全局样式。 |
| `frontend/src/App.vue` | 应用外壳、侧边栏、顶部导航和页面切换入口；业务页面已拆到 `pages/`。 |
| `frontend/src/pages/HomePage.vue` | 首页工作台页面：总览、流程卡、上传、规则、AI 配置、任务队列、AI 工作流和结果导出。 |
| `frontend/src/pages/ApiDocsPage.vue` | API 文档页面：国产 AI 服务速查、官方文档链接、模型示例和 cURL 示例。 |
| `frontend/src/pages/HelpPage.vue` | 帮助页面：操作步骤、图文引导和新手提示。 |
| `frontend/src/composables/useBatchWorkspace.js` | 工作台状态与业务逻辑：上传/拖拽、AI 配置测试、任务提交、轮询状态、暂停继续、重批、删除结果和下载链接。 |
| `frontend/src/context/batchWorkspace.js` | 页面组件共享工作台上下文的 provide/inject 入口，避免跨页面层层传参。 |
| `frontend/src/style.css` | 前端完整布局和组件样式，覆盖侧边栏、上传区、统计卡片、表格、进度条和导出面板。 |
| `backend/requirements.txt` | FastAPI、Uvicorn、python-multipart、httpx、Pydantic、ReportLab 依赖。 |
| `backend/app/main.py` | FastAPI 路由入口：健康检查、配置接口、任务列表、创建任务、查询任务、删除任务、单文件下载、下载报告、下载 ZIP。 |
| `backend/app/models.py` | Pydantic 数据模型：AI 配置、接口风格、任务配置、文件结果、任务摘要、操作类型。 |
| `backend/app/settings.py` | 项目路径、任务目录、并发数、文本读取限制、上传限制、ZIP 限制、CORS 白名单。 |
| `backend/app/security.py` | 上传路径清洗和安全拼接，阻止目录穿越。 |
| `backend/app/task_store.py` | 内存任务存储、`task.json` 持久化、历史任务扫描、任务删除。 |
| `backend/app/processor.py` | 保存上传文件、重复路径检查、ZIP 安全解压、文件发现、逐文件顺序处理、记录 AI 工作事件并写入输出文件。 |
| `backend/app/ai_client.py` | 构造 AI Prompt、调用 OpenAI / Anthropic / Azure OpenAI 兼容接口、测试连通性、解析多种 AI JSON 响应、本地无 Key 回退处理。 |
| `backend/app/reports.py` | 生成含统计摘要的 JSON / HTML / PDF 报告，并打包输出目录。 |
| `config/ai_config.example.json` | AI API 配置示例和 API Key 安全建议。 |
| `start_app.bat` / `一键启动应用.bat` | Windows 双击启动入口，会调用 `scripts/start_app.ps1`。 |
| `stop_app.bat` / `停止应用.bat` | Windows 双击停止入口，会调用 `scripts/stop_app.ps1`。 |
| `scripts/start_app.ps1` | 一键启动主脚本，自动检查 Python/npm、安装依赖、处理端口、启动服务、打开浏览器。 |
| `scripts/stop_app.ps1` | 根据 `.runtime/app.json` 记录的进程号停止前端和后端。 |
| `scripts/start_backend.ps1` | Windows 后端启动脚本，自动创建虚拟环境并安装依赖。 |
| `scripts/start_frontend.ps1` | Windows 前端启动脚本，自动安装 npm 依赖并注入 API 地址。 |
| `scripts/start_all.ps1` | Windows 一键启动前后端。 |
| `scripts/start_backend.sh` | macOS/Linux 后端启动脚本。 |
| `scripts/start_frontend.sh` | macOS/Linux 前端启动脚本。 |
| `README.md` | 项目运行说明、接口说明、AI Key 安全说明和操作流程。 |

## 快速运行

Windows PowerShell:

```powershell
.\scripts\start_app.ps1
```

Windows 双击启动：

```text
一键启动应用.bat
```

停止应用：

```text
停止应用.bat
```

旧版分窗口启动：

```powershell
.\scripts\start_all.ps1
```

或分别启动：

```powershell
.\scripts\start_backend.ps1
.\scripts\start_frontend.ps1
```

默认访问地址：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

## 端到端流程

1. 前端选择单文件、多文件、ZIP 或文件夹。
2. 配置操作类型，例如文本分析、内容提取、代码批改、格式检查、分类标签或自定义操作。
3. 填写自定义批处理逻辑。
4. 填写 AI 提供商、接口格式、API URL、API Key、模型和可选自定义请求头；不填写 Key 时自动使用本地回退处理。
5. 可先点击“测试连通性”验证接口可用性。
6. 提交批处理任务。
7. 前端轮询 `/api/tasks/{task_id}` 展示进度，并通过 `/api/tasks` 刷新真实任务列表，同时展示 AI 逐文件工作流。
8. 任务完成后下载单个处理文件、处理文件 ZIP、JSON 报告、HTML 报告或 PDF 报告。

## 本次后端完善内容

- 新增 `GET /api/config`：给前端提供操作类型、报告类型和默认 AI 配置。
- 新增 `POST /api/ai/test`：测试 AI 配置连通性，返回接口格式、模型和延迟信息。
- 新增 `GET /api/tasks`：返回真实任务列表，支撑最近任务/全部任务表。
- 新增 `DELETE /api/tasks/{task_id}`：删除任务记录和运行产物。
- 新增 `GET /api/tasks/{task_id}/files/{file_id}/download`：按文件结果 ID 下载单个处理后文件。
- 增强 `POST /api/tasks`：校验操作类型、记录规则名称、AI 元数据、ZIP 解压警告和任务元信息。
- 增强任务执行过程：改为逐文件顺序处理，并在任务详情里记录 `current_file` 与 `work_events`，供前端展示 AI 实时工作过程。
- 增强 ZIP 处理：限制单文件大小、解压总量，保留路径穿越防护。
- 增强 AI 调用：支持 OpenAI、Anthropic、Azure OpenAI 兼容返回、直接 JSON 返回、`output_text/content/response/result` 等常见自定义返回字段。
- 修复 DeepSeek AI 调用失败：根据 API URL/provider 自动切换 OpenAI Chat Completions 或 Anthropic Messages；DeepSeek Anthropic URL 会调用 `/v1/messages`。
- 优化前端 AI 配置：新增 OpenRouter、Azure OpenAI、Ollama、LM Studio 等 provider 预设，并支持显式接口格式、自定义请求头和连通性测试。
- 优化主页面规则区：移除评分标准 JSON，放大自定义批处理逻辑输入框，并新增 AI 详细工作板块。
- 增强报告：HTML/PDF 报告包含任务摘要、规则名称和处理统计。

## 验证状态

- 前端生产构建已通过：`npm run build`。
- 后端源码编译已通过：`python -m py_compile app\*.py`。
- 后端完整功能测试已通过：多文件上传、真实任务列表、单文件下载、JSON/HTML/PDF 报告、ZIP 下载、API Key 不落盘、任务删除。
- ZIP 功能测试已通过：上传 ZIP 后自动安全解压并处理压缩包内文件。
- AI 端点辅助测试已通过：DeepSeek OpenAI endpoint、DeepSeek Anthropic endpoint、provider 自动识别和模型名清洗均通过。
- PowerShell 启动/停止脚本语法解析已通过。
- `start_app.bat -NoBrowser` 已实测通过：前端固定使用并复用 `http://127.0.0.1:5173`，并正确写入 `.runtime/app.json`。
- `stop_app.bat` 已实测通过：可停止本次启动的 Vite 进程；如果 5173 是外部已有服务，停止脚本不会误杀。
- 后端依赖已在 `backend/.venv` 安装并可导入 FastAPI、httpx、Pydantic、ReportLab。
- 已用 `README.md` 作为测试文件完成一次端到端批处理：任务完成率 100%，JSON / HTML / PDF / ZIP 下载接口均返回 200。
- 已在浏览器打开 `http://127.0.0.1:5173` 检查页面，上传区、处理规则区、AI 配置区、AI 详细工作区和输出区可正常呈现。
