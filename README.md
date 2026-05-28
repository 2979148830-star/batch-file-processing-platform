# 批处理文件平台

一个面向学习、作业、文档和代码批量处理的 AI 文件处理平台。项目支持上传单文件、多文件、文件夹和 ZIP 压缩包，按自定义规则调用 AI 模型逐个处理文件，并导出处理结果和报告。

![项目预览](./frontend-preview.png)

## 这个项目能做什么

- 批量上传文件：支持单文件、多文件、文件夹、ZIP 压缩包。
- 自定义处理规则：支持文本分析、内容提取、代码批改、格式检查、分类标签和自定义操作。
- 接入多种 AI 服务：默认 DeepSeek，也支持 OpenAI 兼容接口、Anthropic Messages、Azure OpenAI 和自定义供应商。
- 可上传规则文件：批处理逻辑可以写在文本框里，也可以上传 PDF、Word、Markdown、TXT 等规则文件。
- 任务进度可视化：展示文件总数、处理进度、成功/失败状态、AI 工作事件和每个文件的处理结果。
- 结果可下载：支持下载单个处理结果、全部结果 ZIP，以及 JSON / HTML / PDF 报告。
- API Key 不落盘：前端输入的 Key 只用于当前调用，不写入任务 JSON、报告或配置示例。

## 适合的场景

- 批量分析文章、笔记、问卷、作业或文档。
- 批量提取文本中的关键信息。
- 批量检查代码文件，生成评分、评语和修改建议。
- 给多个文件统一打标签、分类或生成报告。
- 学生作品集、课程设计、AI 应用 demo 或小型定制项目起点。

## 技术栈

前端：

- Vue 3
- Vite
- lucide-vue-next

后端：

- FastAPI
- Pydantic
- httpx
- reportlab
- pypdf

## 快速启动

### Windows 一键启动

推荐直接双击项目根目录：

```text
一键启动应用.bat
```

或者使用 PowerShell：

```powershell
.\scripts\start_app.ps1
```

停止应用：

```powershell
.\scripts\stop_app.ps1
```

默认访问地址：

- 前端：http://127.0.0.1:5173
- 后端：http://127.0.0.1:8000
- 后端接口文档：http://127.0.0.1:8000/docs

### 手动启动

启动后端：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

启动前端：

```powershell
cd frontend
npm install
npm run dev
```

## AI 配置

默认供应商是 DeepSeek：

```text
API URL: https://api.deepseek.com
模型: deepseek-v4-pro
接口格式: OpenAI / Chat Completions
```

也可以在页面里切换到其他提供商，或者选择“自定义配置”手动填写：

- API URL
- API Key
- 模型名
- 接口格式
- 自定义请求头

注意：实际调用线上 AI 模型需要填写有效 API Key。请不要把真实 Key 写入代码、README、截图或提交记录。

## 使用流程

1. 进入首页，选择要处理的文件、文件夹或 ZIP。
2. 选择批处理操作，比如“文本分析”“内容提取”“代码批改”等。
3. 在“自定义批处理逻辑”里写清楚规则。
4. 可选：上传批处理逻辑文件，让 AI 同时参考规则文档。
5. 在 AI 配置区选择供应商，填写 API URL、模型和 API Key。
6. 点击“测试连通性”确认接口可用。
7. 点击“提交并开始处理”。
8. 等待任务完成后，下载处理结果或报告。

## 项目结构

```text
.
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── pages/
│   │   │   ├── HomePage.vue
│   │   │   ├── ApiDocsPage.vue
│   │   │   └── HelpPage.vue
│   │   ├── composables/
│   │   │   └── useBatchWorkspace.js
│   │   ├── context/
│   │   │   └── batchWorkspace.js
│   │   ├── main.js
│   │   └── style.css
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── processor.py
│   │   ├── ai_client.py
│   │   ├── reports.py
│   │   ├── models.py
│   │   ├── security.py
│   │   ├── settings.py
│   │   └── task_store.py
│   └── requirements.txt
├── config/
│   └── ai_config.example.json
├── scripts/
│   ├── start_app.ps1
│   └── stop_app.ps1
├── PROJECT_DOCUMENTATION.md
└── README.md
```

## 主要接口

- `GET /health`：健康检查。
- `GET /api/config`：获取操作类型、供应商预设和默认 AI 配置。
- `POST /api/ai/test`：测试 AI 接口连通性。
- `POST /api/tasks`：上传文件并创建批处理任务。
- `GET /api/tasks`：获取任务列表。
- `GET /api/tasks/{task_id}`：查看任务进度和结果。
- `POST /api/tasks/{task_id}/pause`：暂停任务。
- `POST /api/tasks/{task_id}/resume`：恢复任务。
- `DELETE /api/tasks/{task_id}`：删除任务。
- `GET /api/tasks/{task_id}/download`：下载全部输出 ZIP。
- `GET /api/tasks/{task_id}/report/{report_type}`：下载 JSON / HTML / PDF 报告。

## GitHub 上传前建议

上传前建议确认这些文件不要提交：

- `frontend/node_modules/`
- `frontend/dist/`
- `backend/.venv/`
- `backend/data/tasks/`
- `.runtime/`
- `.env`
- 真实 API Key
- 本地运行日志

项目已经在 `.gitignore` 中排除了常见运行产物。提交前可以再检查一次：

```powershell
git status
```

## 常见问题

### 端口被占用怎么办？

默认前端端口是 `5173`，后端端口是 `8000`。可以先运行停止脚本：

```powershell
.\scripts\stop_app.ps1
```

再重新启动。

### 为什么测试连通性失败？

常见原因：

- API Key 没填或填错。
- API URL 不正确。
- 模型名不是供应商支持的模型。
- 网络无法访问对应供应商。
- 供应商账号余额、权限或区域限制。

### 上传的 API Key 会保存吗？

不会。后端只在当前请求中使用 API Key，不会写入任务文件、报告或配置示例。

## 作者

作者：[@希望-之火](https://space.bilibili.com/675307549)

欢迎交流，也欢迎基于这个项目做批量文档处理、AI 批改、报告导出、私有部署等定制。
