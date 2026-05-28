# 批处理文件平台

一个面向学习、作业、文档和代码场景的 AI 批量文件处理平台。它可以一次上传多个文件、文件夹或 ZIP 压缩包，按照你写好的处理规则调用 AI 模型逐个处理，并生成可下载的结果文件和报告。

默认支持 DeepSeek，也可以接入 OpenAI 兼容接口、Claude、Azure OpenAI 或自定义模型服务。适合用来做作业批改、代码检查、文本分析、信息提取、分类打标和批量报告生成。

![首页预览](./docs/images/home.png)

## 项目亮点

- 多种上传方式：支持单文件、多文件、文件夹和 ZIP 压缩包。
- 批量 AI 处理：同一套规则可以自动应用到多个文件，减少重复操作。
- 处理规则灵活：内置文本分析、内容提取、代码批改、格式检查、分类标签和自定义操作。
- 规则文件上传：支持把 PDF、Word、Markdown、TXT 等文件作为批处理逻辑一起发送给 AI。
- 多模型接入：默认 DeepSeek `deepseek-v4-pro`，也可切换到其他国内外模型供应商或自定义接口。
- 任务过程可视化：展示文件数量、任务状态、处理进度、AI 工作事件和每个文件的处理结果。
- 多格式导出：支持单个结果下载，以及 ZIP、JSON、HTML、PDF 报告导出。
- API Key 不落盘：前端填写的 Key 只用于当前请求，不写入任务文件、报告或配置示例。

## 界面预览

### 工作台总览

首页把上传文件、处理规则、AI 配置、任务统计和结果区域放在同一个工作台里，适合快速完成一次批处理任务。

![工作台总览](./docs/images/home.png)

### 上传文件

支持拖拽上传，也可以手动选择文件或文件夹。适合批量导入代码、文档、表格、压缩包等材料。

![上传文件](./docs/images/upload.png)

### 处理规则

可以选择预设的批处理操作，也可以写自定义说明，必要时还能上传一份规则文件作为 AI 的参考。

![处理规则](./docs/images/rules.png)

### AI 配置

内置多种模型供应商入口，默认使用 DeepSeek。填写 API URL、模型名和 API Key 后，可以先测试连通性，再提交任务。

![AI 配置](./docs/images/ai-config.png)

### 结果导出

任务完成后可以查看每个文件的状态、分数、评语和输出路径，并导出 ZIP、JSON、HTML 或 PDF 报告。

![结果导出](./docs/images/results.png)

### 帮助页面

帮助页把一次批处理拆成上传文件、填写规则、配置 AI、查看结果四个步骤，方便第一次使用时快速上手。

![帮助页面](./docs/images/help.png)

## 适合场景

- 学生作业、课程设计、实验报告或文档材料的批量分析。
- 多份代码文件的批改、评分、问题检查和修改建议生成。
- 多个文本文件的关键词提取、摘要生成、分类标签和结构化整理。
- 问卷、笔记、文章、Markdown 文档或资料包的批量处理。
- AI 应用 Demo、个人作品集、小型定制系统或本地工具项目。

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

推荐直接双击项目根目录中的启动脚本：

```text
一键启动应用.bat
```

也可以使用 PowerShell：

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

也可以在页面中切换到其他提供商，或者选择“自定义配置”手动填写：

- API URL
- API Key
- 模型名
- 接口格式
- 自定义请求头

注意：真实调用线上 AI 模型需要填写有效 API Key。请不要把真实 Key 写入代码、README、截图或提交记录。

## 使用流程

1. 进入首页，选择需要处理的单文件、多文件、文件夹或 ZIP。
2. 选择批处理操作，例如文本分析、内容提取、代码批改、格式检查或分类标签。
3. 在自定义批处理逻辑中写清楚处理要求、评分标准或输出格式。
4. 可选：上传批处理规则文件，让 AI 同时参考规则文档。
5. 在 AI 配置区选择供应商，填写 API URL、模型名和 API Key。
6. 点击“测试连通性”确认接口可用。
7. 点击“提交并开始处理”创建任务。
8. 等待任务完成后，查看结果并导出报告。

## 项目结构

```text
.
|-- frontend/
|   |-- src/
|   |   |-- App.vue
|   |   |-- pages/
|   |   |   |-- HomePage.vue
|   |   |   |-- ApiDocsPage.vue
|   |   |   `-- HelpPage.vue
|   |   |-- composables/
|   |   |   `-- useBatchWorkspace.js
|   |   |-- context/
|   |   |   `-- batchWorkspace.js
|   |   |-- main.js
|   |   `-- style.css
|   `-- package.json
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |   |-- processor.py
|   |   |-- ai_client.py
|   |   |-- reports.py
|   |   |-- models.py
|   |   |-- security.py
|   |   |-- settings.py
|   |   `-- task_store.py
|   `-- requirements.txt
|-- config/
|   `-- ai_config.example.json
|-- docs/
|   `-- images/
|-- scripts/
|   |-- start_app.ps1
|   `-- stop_app.ps1
|-- PROJECT_DOCUMENTATION.md
`-- README.md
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

## 上传到 GitHub 前建议

提交前建议确认这些内容不要上传：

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

然后重新启动应用。

### 为什么测试连通性失败？

常见原因：

- API Key 没填或填错。
- API URL 不正确。
- 模型名不是供应商支持的模型。
- 网络无法访问对应供应商。
- 供应商账号余额、权限或区域限制。

### 上传的 API Key 会被保存吗？

不会。后端只在当前请求中使用 API Key，不会写入任务文件、报告或配置示例。

## 作者

作者：[@希望-之火](https://space.bilibili.com/675307549)

这是一个学生个人项目，也欢迎交流、学习和二次开发。如果你想基于它做批量文档处理、AI 批改、报告导出或私有化部署，可以参考本项目继续扩展。
