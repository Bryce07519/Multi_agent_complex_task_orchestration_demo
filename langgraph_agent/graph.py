# langgraph_agent/graph.py
import os
from typing import List, TypedDict, Optional, Dict, Any

from pydantic import BaseModel #

from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# --- 1. 定义我们图的状态 (State) ---
# 状态是在图的节点之间传递的数据结构。
class GraphState(TypedDict):
    original_query: str
    document: Optional[str]
    plan: List[Dict[str, Any]] # 拆解后的计划
    critique: str              # 批评家的意见
    revisions_needed: bool     # 是否需要修改

# --- 2. 定义我们的 LLM 模型 ---
# 使用你提供的 DeepSeek v3 模型
# 请确保你的 API URL 是可访问的
llm = ChatOpenAI(
    model="deepseek-v3",
    openai_api_base="http:/v1",
    openai_api_key="a_dummy_key", # 对于自托管服务，key 通常不是必需的
    temperature=0.3,
)

# 定义我们期望的 JSON 输出格式，用于强制 LLM 输出
class TaskBreakdown(BaseModel):
    task_breakdown: List[Dict[str, Any]] = [
        {
            "step_number": 1,
            "description": "详细描述",
            "expected_output": "预期产出",
        }
    ]

# --- 3. 定义图的节点 (Nodes) ---

def planner_node(state: GraphState):
    print("--- Executing Planner Node ---")
    prompt = f"""你是一个顶级的任务拆解专家。请将以下复杂任务拆解成一个详细的、可执行的步骤列表。
    
    任务: "{state['original_query']}"
    
    补充信息:
    {state['document'] or '无'}
    
    请以 JSON 格式返回结果，包含一个 'task_breakdown' 键，其值是一个步骤对象数组。每个对象包含 'step_number', 'description', 'expected_output'。
    """
    structured_llm = llm.with_structured_output(TaskBreakdown)
    result = structured_llm.invoke(prompt)

    # --- 修改开始 ---
    # 使用 .model_dump() 将 Pydantic 模型转换为字典
    plan_dict = result.model_dump()
    return {"plan": plan_dict["task_breakdown"]}
    # --- 修改结束 ---

def critic_node(state: GraphState):
    # ... (critic_node 保持不变) ...
    print("--- Executing Critic Node ---")
    plan_str = "\n".join([f"Step {s['step_number']}: {s['description']}" for s in state['plan']])
    prompt = f"""你是一个计划评审专家。请评估以下任务拆解计划是否足够清晰、详细和可执行。
    
    原始任务: "{state['original_query']}"
    
    计划:
    {plan_str}
    
    如果计划很棒，直接回答 "GOOD"。
    如果计划有缺陷，例如步骤太模糊、缺少关键环节，请简要指出问题所在，并以 "REVISE:" 开头给出你的建议。
    例如: "REVISE: 第二步 '市场调研' 太模糊了，应该具体说明调研内容，如竞争对手分析、目标用户画像等。"
    """
    result = llm.invoke(prompt)
    critique = result.content
    if critique.strip().upper() == "GOOD":
        return {"revisions_needed": False, "critique": "Plan is good."}
    else:
        return {"revisions_needed": True, "critique": critique.replace("REVISE:", "").strip()}

def reviser_node(state: GraphState):
    print("--- Executing Reviser Node ---")
    plan_str = "\n".join([f"Step {s['step_number']}: {s['description']}" for s in state['plan']])
    prompt = f"""你是一个任务计划修订专家。
    原始任务: "{state['original_query']}"
    
    当前计划:
    {plan_str}
    
    评审意见:
    "{state['critique']}"
    
    请根据评审意见，重写一份更完善的任务拆解计划。
    请以 JSON 格式返回结果，包含一个 'task_breakdown' 键。
    """
    structured_llm = llm.with_structured_output(TaskBreakdown)
    result = structured_llm.invoke(prompt)
    
    # --- 修改开始 ---
    # 同样在这里使用 .model_dump()
    plan_dict = result.model_dump()
    return {"plan": plan_dict["task_breakdown"]}
    # --- 修改结束 ---


# --- 4. 定义图的边 (Edges) ---
# 这是一个条件边，它决定了在 critic_node 之后应该去哪里。
def should_revise_edge(state: GraphState):
    if state["revisions_needed"]:
        return "reviser"
    else:
        return END

# --- 5. 构建图 ---
workflow = StateGraph(GraphState)

# 添加节点
workflow.add_node("planner", planner_node)
workflow.add_node("critic", critic_node)
workflow.add_node("reviser", reviser_node)

# 设置入口点
workflow.set_entry_point("planner")

# 添加边
workflow.add_edge("planner", "critic")
workflow.add_conditional_edges(
    "critic",
    should_revise_edge,
    {"reviser": "reviser", END: END}
)
workflow.add_edge("reviser", END)

# 编译图
app_graph = workflow.compile()
print("LangGraph compiled successfully!")