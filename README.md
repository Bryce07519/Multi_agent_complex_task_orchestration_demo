# LangGraph Complex Task Decomposition Demo

# LangGraph 复杂任务拆解演示

A multi-agent system built with FastAPI and LangGraph that decomposes complex natural language tasks into detailed, executable step-by-step plans using LLM.

基于 FastAPI 和 LangGraph 构建的多智能体系统，使用 LLM 将复杂的自然语言任务拆解为详细、可执行的步骤计划。

---

## Features / 功能特性

- **Multi-Agent Workflow / 多智能体工作流**: Implements a planner-critic-reviser pattern for iterative task refinement
- **Streaming API / 流式 API**: Real-time Server-Sent Events (SSE) streaming of task decomposition process
- **Document Support / 文档支持**: Accepts optional supplementary documents for enhanced context
- **LangSmith Integration / LangSmith 集成**: Optional visualization of graph execution via LangSmith (requires API key configuration)
- **Interactive Web UI / 交互式 Web 界面**: Built-in test page for easy experimentation

---

## Architecture / 架构

The system uses a **LangGraph** workflow with three main nodes:

系统使用 **LangGraph** 工作流，包含三个主要节点：

1. **Planner Node / 规划节点**: Breaks down the complex task into a structured plan
   - 将复杂任务拆解为结构化计划

2. **Critic Node / 评审节点**: Evaluates the plan for clarity, detail, and executability
   - 评估计划的清晰度、详细程度和可执行性

3. **Reviser Node / 修订节点**: Refines the plan based on critique feedback (executed conditionally)
   - 根据评审反馈优化计划（条件执行）

### Workflow Graph / 工作流图

```
[Planner] → [Critic] → {Decision}
                          ↓
                    [Reviser] → [END]
                          ↓
                       [END]
```

The critic node determines whether revision is needed. If `revisions_needed` is `true`, the flow goes to the reviser; otherwise, it ends.

评审节点决定是否需要修订。如果 `revisions_needed` 为 `true`，流程进入修订节点；否则直接结束。

---

## Installation / 安装

### Prerequisites / 前置要求

- Python 3.8+
- Access to an LLM API (the demo uses DeepSeek v3 via a self-hosted endpoint)
- 需要访问 LLM API（演示使用自托管的 DeepSeek v3 端点）

### Setup / 设置

1. **Clone the repository / 克隆仓库**

```bash
git clone <repository-url>
cd LangGraph_ComplexTask_demo
```

2. **Install dependencies / 安装依赖**

```bash
pip install fastapi uvicorn langgraph langchain-openai pydantic httpx
```

Or create a `requirements.txt` and install:

或创建 `requirements.txt` 并安装：

```bash
# requirements.txt
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
langgraph>=0.0.40
langchain-openai>=0.0.5
pydantic>=2.0.0
httpx>=0.25.0
```

```bash
pip install -r requirements.txt
```

3. **Configure LLM API / 配置 LLM API**

Edit `langgraph_agent/graph.py` to set your LLM endpoint:

编辑 `langgraph_agent/graph.py` 以设置您的 LLM 端点：

```python
llm = ChatOpenAI(
    model="deepseek-v3",  # or your model name
    openai_api_base="http://your-llm-endpoint/v1",  # Your LLM API base URL
    openai_api_key="your-api-key",  # Your API key if required
    temperature=0.3,
)
```

---

## Configuration / 配置

### LangSmith Visualization / LangSmith 可视化

To enable LangSmith visualization for graph execution tracking, set the following environment variables:

要启用 LangSmith 可视化以跟踪图执行，请设置以下环境变量：

```bash
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY=your-langsmith-api-key
export LANGCHAIN_PROJECT=your-project-name  # Optional / 可选
```

**Note / 注意**: LangSmith is optional. The system works without it, but visualization helps with debugging and monitoring.

**注意**: LangSmith 是可选的。系统可以在没有它的情况下运行，但可视化有助于调试和监控。

### LLM Configuration / LLM 配置

The default configuration uses a self-hosted DeepSeek v3 endpoint. Modify `langgraph_agent/graph.py` to use your preferred LLM provider.

默认配置使用自托管的 DeepSeek v3 端点。修改 `langgraph_agent/graph.py` 以使用您首选的 LLM 提供商。

---

## Usage / 使用方法

### Start the Server / 启动服务器

```bash
uvicorn task_main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

API 将在 `http://localhost:8000` 可用

### API Endpoints / API 端点

#### 1. Stream Task Decomposition / 流式任务拆解

**Endpoint / 端点**: `POST /v2/split-task-stream/`

**Request Body / 请求体**:

```json
{
  "query": "为一家新开的线上书店制定一个社交媒体推广计划",
  "document": "目标用户是大学生，预算有限，主要平台是B站和小红书。"
}
```

**Response / 响应**: Server-Sent Events (SSE) stream with real-time updates

**响应**: 服务器发送事件 (SSE) 流，实时更新

**Example / 示例**:

```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/v2/split-task-stream/' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "为一家新开的线上书店制定一个社交媒体推广计划",
    "document": "目标用户是大学生，预算有限，主要平台是B站和小红书。"
  }'
```

**Response Format / 响应格式**:

Each event in the stream follows this structure:

流中的每个事件遵循以下结构：

```json
{
  "node": "planner",
  "data": {
    "plan": [
      {
        "step_number": 1,
        "description": "进行市场调研...",
        "expected_output": "一份市场调研报告..."
      }
    ]
  },
  "type": "node_end"
}
```

**Event Types / 事件类型**:

- `node_end`: Node execution completed
- `end`: Task decomposition completed
- `error`: Error occurred during execution

- `node_end`: 节点执行完成
- `end`: 任务拆解完成
- `error`: 执行过程中发生错误

#### 2. Interactive Test Page / 交互式测试页面

**Endpoint / 端点**: `GET /v2/test-page/`

Open `http://localhost:8000/v2/test-page/` in your browser to use the interactive web interface.

在浏览器中打开 `http://localhost:8000/v2/test-page/` 以使用交互式 Web 界面。

---

## Project Structure / 项目结构

```
LangGraph_ComplexTask_demo/
├── langgraph_agent/          # LangGraph workflow definition
│   ├── __init__.py
│   └── graph.py              # Graph nodes: planner, critic, reviser
├── llm_integration/          # LLM integration utilities
│   └── splitter.py           # LLM API calling functions
├── tools/                    # Available tools for agents
│   ├── __init__.py
│   └── available_tools.py    # Tool definitions (web search, weather, etc.)
└── task_main.py              # FastAPI application and endpoints
```

### Key Files / 关键文件

- **`task_main.py`**: FastAPI application with SSE streaming endpoint
- **`langgraph_agent/graph.py`**: Defines the LangGraph workflow and nodes
- **`llm_integration/splitter.py`**: LLM API integration utilities
- **`tools/available_tools.py`**: Tool definitions for agent use

- **`task_main.py`**: FastAPI 应用程序，包含 SSE 流式端点
- **`langgraph_agent/graph.py`**: 定义 LangGraph 工作流和节点
- **`llm_integration/splitter.py`**: LLM API 集成工具
- **`tools/available_tools.py`**: 供智能体使用的工具定义

---

## Example Output / 示例输出

When you submit a task, the system will stream events showing:

当您提交任务时，系统将流式传输显示以下内容的事件：

1. **Planner Node Output / 规划节点输出**: Initial task breakdown
   - 初始任务拆解

2. **Critic Node Output / 评审节点输出**: Evaluation and critique
   - 评估和评审意见

3. **Reviser Node Output / 修订节点输出**: Refined plan (if revision needed)
   - 优化后的计划（如果需要修订）

4. **Final Result / 最终结果**: Complete task decomposition plan
   - 完整的任务拆解计划

Each step includes:
- `step_number`: Sequential step identifier
- `description`: Detailed description of the step
- `expected_output`: Expected deliverable for the step

每个步骤包括：
- `step_number`: 步骤序号
- `description`: 步骤的详细描述
- `expected_output`: 步骤的预期产出

---

## Development / 开发

### Adding New Nodes / 添加新节点

To add a new node to the graph:

要向图中添加新节点：

1. Define the node function in `langgraph_agent/graph.py`
2. Add the node to the graph: `workflow.add_node("node_name", node_function)`
3. Connect it with edges: `workflow.add_edge("source", "node_name")`

1. 在 `langgraph_agent/graph.py` 中定义节点函数
2. 将节点添加到图：`workflow.add_node("node_name", node_function)`
3. 使用边连接：`workflow.add_edge("source", "node_name")`

### Customizing Prompts / 自定义提示词

Modify the prompt templates in the node functions (`planner_node`, `critic_node`, `reviser_node`) to customize the LLM behavior.

修改节点函数（`planner_node`、`critic_node`、`reviser_node`）中的提示词模板以自定义 LLM 行为。

---

## Troubleshooting / 故障排除

### Common Issues / 常见问题

1. **LLM API Connection Error / LLM API 连接错误**
   - Check your API endpoint URL and API key in `langgraph_agent/graph.py`
   - 检查 `langgraph_agent/graph.py` 中的 API 端点 URL 和 API 密钥

2. **Streaming Not Working / 流式传输不工作**
   - Ensure your reverse proxy (if any) doesn't buffer SSE responses
   - The endpoint sets appropriate headers (`X-Accel-Buffering: no`)
   - 确保您的反向代理（如果有）不缓冲 SSE 响应
   - 端点设置了适当的响应头（`X-Accel-Buffering: no`）

3. **LangSmith Not Showing Traces / LangSmith 未显示跟踪**
   - Verify environment variables are set correctly
   - Check your LangSmith API key is valid
   - 验证环境变量设置正确
   - 检查您的 LangSmith API 密钥是否有效

---

## License / 许可证

None

---

## Contributing / 贡献

Contributions are welcome! Please feel free to submit a Pull Request.

欢迎贡献！请随时提交 Pull Request。

---

## Acknowledgments / 致谢

- Built with [LangGraph](https://github.com/langchain-ai/langgraph)
- Powered by [FastAPI](https://fastapi.tiangolo.com/)
- Uses [LangChain](https://www.langchain.com/) for LLM integration

- 使用 [LangGraph](https://github.com/langchain-ai/langgraph) 构建
- 由 [FastAPI](https://fastapi.tiangolo.com/) 提供支持
- 使用 [LangChain](https://www.langchain.com/) 进行 LLM 集成

