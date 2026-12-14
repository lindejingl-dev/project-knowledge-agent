# 软件项目资料与历史问题助手

项目仓库 [project-knowledge-agent](https://github.com/lindejingl-dev/project-knowledge-agent)

基于 FastAPI、RAG 和工具调用的软件项目资料助手，帮助开发人员查询项目的运行配置、接口说明、存储规则和历史故障处理记录。回答同时展示来源正文，方便核对。

当前已实现资料问答、多轮追问、故障案例检索和 Agent 排查，并完成本轮功能检查与自动化测试。项目定位为单项目、本地演示应用。

## 1. 项目目标

开发人员接手或维护软件服务时，需要从分散的说明文件和历史问题记录中查找信息。本项目提供两个入口。

- **资料问答**通过固定 RAG 流程检索项目文档，生成带引用的回答，保存问答记录，并支持连续追问。
- **Agent 排查**由模型根据问题选择文档搜索、案例搜索和案例详情工具，结合实际获取的依据组织回答，展示工具执行过程。

当前知识库围绕本次实际开发的 FastAPI/RAG 服务整理。项目事实以代码、实际操作和验证记录为依据，未验证的设计不能作为已实现功能入库。普通问答记录与已核对故障案例分别管理。

## 2. 已实现功能

### 2.1 资料读取与检索

- 从本地 `data/docs/` 目录读取 TXT 和 Markdown 资料。
- 清洗文本并切分文本块，保留文件名、页码和文本块编号。TXT/Markdown 的页码为 `null`。
- 使用 `BAAI/bge-small-zh-v1.5` 编码文本和检索问题，向量维度为 512。
- 对向量归一化，使用 `float32` 连续内存矩阵和 FAISS `IndexFlatIP` 完成 Top-K 检索。
- 在服务启动时准备模型和索引，同一服务进程内复用，每次检索编码当前检索问题。

### 2.2 资料问答与多轮追问

- 根据检索到的文档生成结构化回答，区分完整回答、部分回答和资料不足。
- 支持最近 3 轮对话。结合历史内容将追问改写为独立检索问题，再检索项目资料。
- 校验回答结构和引用编号，由程序从本次来源映射补全引用正文及来源信息。
- 将通过校验的正常业务结果保存到 SQLite，并按编号读取。
- 演示页面保存当前对话上下文，刷新页面后清空上下文，已保存的数据库记录仍然保留。

### 2.3 历史故障案例

- 当前已有 2 条已核对案例，分别记录模拟模型超时异常处理错误和 `sqlite3.Row` 回读比较失败。
- 案例包含症状、环境、原因、处理方式、验证结果、出处和适用版本。
- 案例搜索使用标题、症状和环境生成候选摘要。
- 详情工具仅提供已核对案例。未找到或未核对时返回 `not_found`。
- 普通问答记录不会自动转为已核对故障案例。

### 2.4 Agent 排查

Agent 通过 Function Calling 自主选择以下 3 个只读工具。

| 工具名称 | 职责 |
| --- | --- |
| `search_project_docs` | 搜索项目文档，返回实际文档片段 |
| `search_incident_cases` | 搜索已核对故障案例，返回候选编号和摘要 |
| `get_incident_cases` | 按案例编号读取已核对案例详情 |

- 校验工具名称和参数，拒绝未知工具、额外字段及非法参数。
- 为本次任务建立依据表，文档依据使用 `D1` 等编号，案例详情使用 `C2` 等编号。
- 搜索到案例摘要后，仅登记允许读取的案例编号。实际读取详情后，才能登记案例详情依据。
- 执行工具后将结果回传给模型，由模型继续决策或输出最终回答。
- 限制决策轮数和工具调用次数，提供有限的参数错误恢复。
- 返回 Trace，展示工具名称、决策轮次、执行状态和工具耗时。
- 最终回答校验状态、引用和待补充信息。
- 当资料不足或请求补充的回答错误携带引用时，替换为备用回答并重新校验，不额外调用模型。

Agent 每次排查独立进行，当前不接续资料问答的历史上下文。工具均为只读操作，不执行 SQL、修改代码或自动修复项目。

## 3. 技术组成

| 用途 | 技术 |
| --- | --- |
| HTTP 服务和接口校验 | FastAPI、Pydantic |
| 文本切分 | LangChain 文本切分组件 |
| 向量编码 | Sentence Transformers、BGE |
| 向量计算和检索 | NumPy、FAISS |
| 回答生成与工具选择 | 模型 API、OpenAI Python SDK |
| 问答和案例存储 | SQLite |
| 日志 | Python logging |
| 自动化测试 | pytest、FastAPI TestClient、HTTPX |
| 演示页面 | HTML、JavaScript、fetch |

Agent 决策循环、工具执行、依据登记和回答校验由项目代码实现。

## 4. 接口与使用示例

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/health` | 检查服务状态和文档块数量 |
| POST | `/rag/ask` | 资料问答，支持历史上下文 |
| POST | `/agent/ask` | 发起一次独立的 Agent 排查 |
| GET | `/records/{record_id}` | 按编号读取已保存问答 |
| GET | `/demo` | 打开演示页面 |

资料问答请求示例。

```json
{
  "question": "本项目问答记录保存在哪个数据库文件中？",
  "top_k": 3,
  "history": []
}
```

正常响应包含 `record_id`、`status`、`answer`、`citations` 和 `history`。追问时，将返回的 `history` 随下一次请求提交。

```json
{
  "question": "它有哪些字段？",
  "top_k": 3,
  "history": [
    {
      "role": "user",
      "content": "问答记录保存在哪张表？"
    },
    {
      "role": "assistant",
      "content": "问答记录保存在 records 表中。"
    }
  ]
}
```

Agent 请求示例。

```json
{
  "question": "案例导入后提示回读不一致，读取结果是 sqlite3.Row，应该怎么处理？"
}
```

Agent 响应包含回答状态、正文、引用、待补充信息、决策轮数、工具调用次数、恢复次数、停止原因和 Trace。页面的检索条数用于资料问答，Agent 检索参数通过其工具调用确定。

## 5. 回答状态与引用规则

| 状态 | 含义 | 引用要求 |
| --- | --- | --- |
| `answered` | 资料足以支持完整回答 | 至少一条有效引用 |
| `partial` | 只能回答部分内容，需要说明缺失部分 | 至少一条有效引用 |
| `no_answer` | 当前资料不足以回答 | 引用为空 |
| `needs_clarification` | 用户描述不足，需要补充信息，仅用于 Agent | 引用为空，待补充信息不能为空 |

例如，资料说明了超时配置，却没有服务器费用，系统应回答有依据的配置部分，并说明费用资料不足。

检索相似度用于排序，不能直接解释为答案正确概率。引用编号有效只说明引用属于本次已获取的资料，回答是否忠实于原文仍需人工核对。

相似故障案例提供排查参考，使用前需要确认当前代码、环境和版本。案例未记录 Git 提交号时，应明确标注版本未知。模拟超时测试记录不能作为真实线上模型服务事故的证明。

## 6. 存储和异常处理

资料问答记录默认保存在项目根目录下的 `data/app.db`，表名为 `records`。

| 数据库字段 | 含义 |
| --- | --- |
| `id` | 数据库生成的记录编号 |
| `question` | 用户问题 |
| `answer` | 回答正文 |
| `status` | 回答状态 |
| `citations_json` | 序列化保存的引用列表 |

读取时将 `citations_json` 反序列化为列表，对外字段名为 `citations`。保存的引用正文用于保留当次回答的依据快照。

`answered`、`partial` 和 `no_answer` 都是资料问答的正常业务结果，可以保存。模型超时、上游异常和引用校验失败等失败请求不应新增成功问答记录。

| 场景 | HTTP 状态码 |
| --- | --- |
| 正常业务结果，包括资料不足 | 200 |
| 请求参数不合法 | 422 |
| 记录不存在 | 404 |
| 模型请求超时 | 504 |
| 已识别的上游 429 或 503 | 503 |
| 模型连接失败或其他上游状态异常 | 502 |
| 未恢复的内部处理或校验错误 | 500 |

Agent 案例索引未准备完成时返回 503。其引用冲突兜底只处理指定冲突，不代表所有异常都可以恢复。

## 7. 运行说明

### 7.1 本地开发

运行前需要准备项目依赖、模型 API 配置、本地文档和已导入的故障案例。API 配置以项目的 `app/config.py` 和模型客户端代码为准。

在已配置好的 Windows 项目环境中，进入项目根目录并激活虚拟环境。

```powershell
.\.venv\Scripts\Activate.ps1
```

导入故障案例。

```powershell
python -m app.incident_store
```

启动开发服务。

```powershell
python -m uvicorn app.main:app --reload
```

服务默认监听本地 8000 端口时，可访问以下页面。

- 演示页面 [http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo)
- Swagger 接口文档 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- 健康检查 [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

演示页面提供“资料问答”和“Agent 排查”两个按钮，可查看引用正文、最近问答以及 Agent 工具调用记录。

依赖版本记录在 `requirements.txt`。本地开发与 Docker 使用不同的 Python 环境，电脑上的 `.venv` 不会复制进镜像。

### 7.2 Docker 运行

项目提供 `Dockerfile`、`.dockerignore` 和 `.env.example`。以下命令在 Windows PowerShell 的项目根目录执行，需要 Docker Desktop 的 Linux 容器引擎处于运行状态。

#### 准备配置

`.env.example` 是 Docker 配置模板，只包含占位符。首次使用时复制为 `.env.docker`，再填写自己的模型 API 密钥。API 地址和模型名需与实际使用的服务一致。

```powershell
if (-not (Test-Path .env.docker)) {
    Copy-Item .env.example .env.docker
}
```

已有 `.env.docker` 时保留原文件。Docker 通过 `--env-file` 读取配置，配置值不用加引号。`.env.docker` 被 Git 和 Docker 的忽略规则排除，真实密钥不能写进配置模板。

模板中的 `/app/data/docs` 和 `/app/data/app.db` 是容器内路径。

#### 构建镜像

```powershell
docker build --progress=plain -t project-knowledge-agent:local .
```

镜像使用 Python 3.13，先从 PyTorch 官方 CPU 源安装 `torch==2.15.0+cpu`，再安装 `requirements.txt` 中的其他依赖。安装阶段挂载 pip 缓存，并设置下载超时和重试参数。CPU 版满足现有 `torch==2.15.0` 的版本要求，避免为本项目的 CPU 推理安装 CUDA 运行依赖。

首次构建需要下载基础镜像和依赖。首次启动时，Embedding 模型也可能需要下载，具体耗时取决于网络与缓存。

#### 准备数据

```powershell
$projectData = (Resolve-Path .\data).Path
```

以下启动方式会直接使用电脑上的 `data` 目录，包括文档、案例源文件和数据库。容器中的问答记录也会写回这个目录。

全新下载项目后，数据库不会随 Git 仓库提供，需要初始化问答记录表并导入已核对案例。对于本地演示中已经初始化完成的数据库，可以跳过下面两条初始化命令。

```powershell
docker run --rm --env-file .env.docker --mount "type=bind,source=$projectData,target=/app/data" project-knowledge-agent:local python -c "from app.record_store import init_db; init_db()"

docker run --rm --env-file .env.docker --mount "type=bind,source=$projectData,target=/app/data" project-knowledge-agent:local python -m app.incident_store
```

#### 启动服务

```powershell
docker run -d `
  --name project-knowledge-agent `
  -p 127.0.0.1:8001:8000 `
  --env-file .env.docker `
  --mount "type=bind,source=$projectData,target=/app/data" `
  --mount "type=volume,source=project-agent-model-cache,target=/root/.cache/huggingface" `
  project-knowledge-agent:local
```

本机访问端口为 8001，容器内服务端口为 8000。该映射只绑定本机回环地址。模型文件缓存在 `project-agent-model-cache` 卷中，可供后续容器复用。

- Docker 演示页面 [http://127.0.0.1:8001/demo](http://127.0.0.1:8001/demo)
- Docker Swagger 接口文档 [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- Docker 健康检查 [http://127.0.0.1:8001/health](http://127.0.0.1:8001/health)

查看日志并等待 `Application startup complete.`。

```powershell
docker logs --tail 30 -f project-knowledge-agent
```

容器在后台运行，按 `Ctrl+C` 只退出日志查看。检查健康接口。

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

#### 日常启停

下面的命令针对已经创建的容器，不需要重复执行 `docker run`。

```powershell
# 停止容器
docker stop project-knowledge-agent

# 再次启动已有容器
docker start project-knowledge-agent

# 重启容器
docker restart project-knowledge-agent
```

每次启动后需等待模型和索引准备完成。重启不会自动采用新镜像，也不会重新读取修改后的环境配置文件。应用代码、镜像、端口或容器环境变量改变时，需要按变更情况重建镜像或重新创建容器。

挂载目录中的数据库由电脑保留。验证记录保留时，先记下已保存记录链接，重启并等待应用就绪，再读取同一记录进行核对。

## 8. 测试与评估

在项目根目录运行全量自动化测试。

```powershell
python -m pytest -q
```

2026 年 12 月 14 日 Windows 项目虚拟环境中的全量测试结果为 `19 passed in 11.65s`。该数字不表示在容器内重新运行了同一测试集。

| 测试范围 | 数量 |
| --- | --- |
| RAG 接口、校验、异常处理及记录保存 | 15 |
| Agent 有限恢复 | 2 |
| Agent 最终回答引用冲突兜底 | 2 |

另使用 10 道人工题检查文档检索、案例排查、多工具组合、资料不足和请求补充信息等核心行为。首次通过 9 题，第 10 题修复后复测通过，其余 9 题未在修改后重新执行。

已观察到的回答问题包括对相似案例判断偏肯定，以及个别数据库表述不够准确。当前人工题数量较少，未进行多次重复运行，结果不能代表整体回答准确率。

针对 `sqlite3.Row` 回读不一致问题，曾观察到固定 RAG 返回资料不足，而 Agent 读取案例详情后给出处理建议。两条流程访问的资料范围不同，该示例不足以证明 Agent 整体优于固定 RAG。

Trace 中的耗时为工具执行耗时，不包含模型等待时间，不能当作完整请求响应时间。

### Docker 实测记录

2026 年 12 月 14 日，本地 Linux 容器已构建并启动。启动日志显示文档块数量为 21，已核对案例数量为 2，健康接口返回 `status=ok`。容器重启后日志再次显示应用启动完成。

用户反馈以下 6 项页面问答检查正常。

| 编号 | 检查内容 |
| --- | --- |
| 1 | 资料问答返回数据库文件和表名 |
| 2 | 连续追问理解“它有哪些字段” |
| 3 | Agent 搜索并读取 sqlite3.Row 案例详情 |
| 4 | Agent 查询模拟超时异常处理问题 |
| 5 | 未知生产服务器费用时说明资料不足 |
| 6 | 故障描述不明确时请求补充信息 |

这些结果验证了本地容器的启动和所列页面场景。重启后的指定记录回读没有单独的结果记录，全新检出后的初始化流程也尚未独立验收，不能将已有数据目录上的验证当作完整的全新环境复现。


## 9. 当前边界

- 面向一个项目的本地演示，未提供在线上传、登录权限或管理后台。
- 资料问答保留最近 3 轮上下文，Agent 排查每次独立进行。
- 当前案例数量为 2 条，需要依据真实排查与验证记录逐步补充。
- Agent 仅提供只读排查和建议，不执行自动修复。
- 模型输出存在波动，引用校验与自动化测试无法保证所有回答事实正确。
- 尚未将本轮结果作为生产部署或多人使用验证。
