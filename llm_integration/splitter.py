# llm_integration/splitter.py

import httpx
import json
from typing import Optional, Dict, Any

# 你提供的 LLM 配置
LLM_CONFIG = {
    "api_url": 'http://124.223.22.249:6399/v1/chat/completions',
    "model_name": "deepseek-v3"
}

# 这是一个精心设计的 Prompt，引导 LLM 输出我们想要的 JSON 格式
SYSTEM_PROMPT = """
你是一个顶级的任务拆解专家。你的任务是接收一个复杂的目标，并将其分解成一个清晰、有序、可执行的步骤列表。
你必须以 JSON 格式返回结果。JSON 对象必须包含一个名为 "task_breakdown" 的键，其值是一个步骤对象数组。
每个步骤对象必须包含以下键：
- "step_number": 整数，表示步骤的序号，从1开始。
- "description": 字符串，详细描述这个步骤需要做什么。
- "expected_output": 字符串，描述完成这个步骤后应该得到的具体产出或结果。

例如，如果输入是 "写一篇关于气候变化的文章"，你的输出应该是这样的格式：
{
  "task_breakdown": [
    {
      "step_number": 1,
      "description": "研究和收集关于气候变化原因和影响的资料",
      "expected_output": "一份包含关键数据、事实和引用的研究笔记文档。"
    },
    {
      "step_number": 2,
      "description": "根据收集的资料，创建一个详细的文章大纲，包括引言、主体段落和结论",
      "expected_output": "一个结构清晰的文章大纲文档。"
    },
    {
      "step_number": 3,
      "description": "撰写文章的初稿",
      "expected_output": "一篇完整的文章初稿。"
    },
    {
      "step_number": 4,
      "description": "校对和修改初稿，检查语法、拼写和事实准确性",
      "expected_output": "一篇经过精修的最终文章。"
    }
  ]
}
不要在你的回答中包含除了这个JSON对象之外的任何其他文字、解释或注释。
"""

async def call_llm_for_split(query: str, document: Optional[str] = None) -> Dict[str, Any]:
    """
    异步调用 LLM API 来拆解任务。
    """
    user_content = f"我的目标是：'{query}'"
    if document:
        user_content += f"\n\n这里有一些补充信息或上下文文档：\n---\n{document}\n---"

    payload = {
        "model": LLM_CONFIG["model_name"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.3, # 较低的 temperature 使输出更稳定和可预测
        "response_format": {"type": "json_object"} # 强制要求模型输出 JSON，如果模型支持的话
    }

    # 使用 httpx.AsyncClient 来进行异步 HTTP 请求
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print("正在向 LLM 发送请求...")
            response = await client.post(
                LLM_CONFIG["api_url"],
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()  # 如果状态码是 4xx 或 5xx，则抛出异常

            llm_result = response.json()
            # 提取模型返回的核心内容
            content_str = llm_result["choices"][0]["message"]["content"]
            
            # 将字符串内容解析为 JSON 对象
            parsed_content = json.loads(content_str)
            return parsed_content

        except httpx.RequestError as e:
            # 处理网络相关的错误
            print(f"请求 LLM API 时发生网络错误: {e}")
            return {"error": "无法连接到 LLM 服务。"}
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            # 处理 LLM 返回格式不正确或解析错误
            print(f"解析 LLM 响应时出错: {e}")
            return {"error": "LLM 返回了无效的格式。"}