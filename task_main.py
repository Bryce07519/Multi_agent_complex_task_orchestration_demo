# task_main.py

import json
import asyncio  # 
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Optional, List
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.encoders import jsonable_encoder  # 
# 导入 LangGraph 应用
from langgraph_agent.graph import app_graph, GraphState


class TaskRequest(BaseModel):
    query: str = Field(..., min_length=5, description="用户输入的自然语言复杂任务")
    document: Optional[str] = Field(None, description="可选的补充文档或上下文")


app = FastAPI(
    title="LLM 任务拆解大师 API (v2)",
    description="一个利用 LangGraph 和 SSE 实现的流式任务拆解 API",
    version="2.0.0",
)


@app.post("/v2/split-task-stream/")
async def split_task_stream(request: TaskRequest):
    async def stream_langgraph_events():
        initial_state: GraphState = {
            "original_query": request.query,
            "document": request.document,
            "plan": [],
            "critique": "",
            "revisions_needed": False,
        }

        try:
            # LangGraph 事件流；v1 事件模型
            async for event in app_graph.astream_events(initial_state, version="v1"):
                event_name = event.get("event")
                if event_name == "on_chain_end":
                    node_name = event.get("name")
                    raw_output = event.get("data", {}).get("output")

                    # ✅ 关键：把任何可能的 Pydantic/复杂对象转成可 JSON 化
                    safe_output = jsonable_encoder(raw_output)

                    # 保证每条 data 都有 node 字段，测试里会用到
                    event_data = {
                        "node": node_name,
                        "data": safe_output,
                        "type": "node_end",  # 可选：补充类型
                    }
                    # ensure_ascii=False 便于中文
                    yield f"data: {json.dumps(event_data, ensure_ascii=False)}\n\n"
                    # 小睡确保 flush
                    await asyncio.sleep(0.05)

            # 任务完成的“终止帧”（依旧走 data 通道，并带 node 字段，避免 KeyError）
            done_frame = {"node": "__end__", "data": {"status": "done"}, "type": "end"}
            yield f"data: {json.dumps(done_frame, ensure_ascii=False)}\n\n"

        except Exception as e:
            # ✅ 统一错误帧格式：也带 node 字段，避免 KeyError
            err_frame = {
                "node": "__error__",
                "data": {"error": str(e)},
                "type": "error",
            }
            yield f"data: {json.dumps(err_frame, ensure_ascii=False)}\n\n"

    # ✅ 明确 SSE 相关响应头，防止代理/服务器缓冲
    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return StreamingResponse(
        stream_langgraph_events(),
        media_type="text/event-stream",
        headers=headers,
    )


# --- 用于测试新端点的前端页面 ---
@app.get("/v2/test-page/", response_class=HTMLResponse)
async def get_v2_test_page():
    return """
    <html>
        <head>
            <title>LangGraph SSE Test</title>
            <style>
                body { font-family: sans-serif; margin: 2em; }
                #form { margin-bottom: 1em; }
                #output { border: 1px solid #ccc; padding: 1em; white-space: pre-wrap; font-family: monospace; }
                .node { margin-bottom: 1em; padding-bottom: 1em; border-bottom: 1px dashed #eee; }
                h3 { color: #007bff; }
            </style>
        </head>
        <body>
            <h1>LangGraph 实时任务拆解</h1>
            <div id="form">
                <textarea id="query" rows="3" cols="80" placeholder="输入你的复杂任务..."></textarea><br>
                <textarea id="document" rows="5" cols="80" placeholder="输入可选的补充信息..."></textarea><br>
                <button onclick="startProcess()">开始拆解</button>
            </div>
            <div id="output">等待任务开始...</div>

            <script>
                const output = document.getElementById('output');
                let eventSource;

                function startProcess() {
                    if (eventSource) {
                        eventSource.close();
                    }
                    output.innerHTML = '正在连接服务器...<br>';
                    
                    const query = document.getElementById('query').value;
                    const doc = document.getElementById('document').value;

                    eventSource = new EventSource('/v2/split-task-stream/', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({query: query, document: doc})
                    });
                    
                    // 这是 FastAPI-SSE 特有的，它会发送 POST 请求
                    // 如果你使用的是其他库，可能需要不同的 EventSource polyfill
                    // 但对于现代浏览器和FastAPI来说，这应该可以工作。
                    // 注意：标准的 EventSource API 不支持 POST，但很多实现/polyfill 支持
                    // 如果这不起作用，一个常见的解决方法是先用fetch POST一个任务，获取一个任务ID
                    // 然后用 EventSource GET 一个 /stream/{task_id}/ 的端点。
                    // 这里我们先用简化的方式。
                    // --- 修正：标准 EventSource 不支持 POST。我们将改用 Fetch API 来流式读取 ---
                    
                    output.innerHTML = '';
                    fetchStream();
                }

                async function fetchStream() {
                    const query = document.getElementById('query').value;
                    const doc = document.getElementById('document').value;

                    const response = await fetch('/v2/split-task-stream/', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({query: query, document: doc})
                    });

                    const reader = response.body.getReader();
                    const decoder = new TextDecoder();

                    while (true) {
                        const { done, value } = await reader.read();
                        if (done) {
                            output.innerHTML += "<h3>任务完成!</h3>";
                            break;
                        }
                        
                        const chunk = decoder.decode(value, {stream: true});
                        // SSE 消息可能被分块，我们需要处理这种情况
                        const lines = chunk.split('\\n\\n').filter(line => line.trim() !== '');
                        
                        for (const line of lines) {
                           if (line.startsWith('data:')) {
                                const jsonData = line.substring(5).trim();
                                try {
                                    const parsedData = JSON.parse(jsonData);
                                    displayNodeOutput(parsedData);
                                } catch(e) { console.error("JSON parse error:", e, "on data:", jsonData); }
                           } else if (line.startsWith('event: end')) {
                                // 我们在循环结束后处理完成消息
                           }
                        }
                    }
                }
                
                function displayNodeOutput(eventData) {
                    let content = `<div class="node">`;
                    content += `<h3>节点: ${eventData.node}</h3>`;
                    content += `<pre>${JSON.stringify(eventData.data, null, 2)}</pre>`;
                    content += `</div>`;
                    output.innerHTML += content;
                }

            </script>
        </body>
    </html>
    """