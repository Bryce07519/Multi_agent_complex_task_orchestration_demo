# tools/available_tools.py
import requests
import json

# --- 工具 1: 网络搜索 ---
def search_web(query: str) -> str:
    """
    当你需要回答关于时事、查找特定信息或研究一个不熟悉的主题时，使用此工具。
    它接收一个字符串作为搜索查询，并返回搜索结果的摘要。
    """
    print(f"--- 正在执行工具 [search_web] with query: {query} ---")
    # 这是一个模拟实现。在真实应用中，你会对接 Google Search API, Bing API 等。
    return f"关于 '{query}' 的搜索结果摘要：LangChain 和 LangGraph 是构建 AI Agent 的强大工具。LangSmith 用于调试和监控。"

# --- 工具 2: 调用外部天气 API (演示调用其他 API) ---
def get_weather(city: str) -> str:
    """
    当用户询问特定城市的天气时，使用此工具。
    它接收一个城市名（英文），并返回该城市的实时天气信息。
    """
    print(f"--- 正在执行工具 [get_weather] for city: {city} ---")
    # 我们将使用一个免费的公共天气 API
    api_url = f"https://goweather.herokuapp.com/weather/{city}"
    try:
        response = requests.get(api_url)
        response.raise_for_status()
        weather_data = response.json()
        return f"城市 {city} 的天气: {weather_data.get('description')}, 温度: {weather_data.get('temperature')}, 风速: {weather_data.get('wind')}."
    except requests.RequestException as e:
        return f"获取 {city} 天气失败: {e}"

# --- 工具 3: 写入文件 ---
def write_file(file_path: str, content: str) -> str:
    """
    当你需要将一段文本、代码或任何内容保存到本地文件时，使用此工具。
    它接收一个文件路径和一个字符串内容，将内容写入文件。
    """
    print(f"--- 正在执行工具 [write_file] to path: {file_path} ---")
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"文件已成功写入到: {file_path}"
    except IOError as e:
        return f"写入文件失败: {e}"

# 将所有工具函数放入一个列表，方便 LangGraph 使用
available_tools = [search_web, get_weather, write_file]

# 为了让 LLM 更好地理解工具，我们生成一个工具描述的字符串
def get_tools_description() -> str:
    """生成一个格式化的字符串，描述所有可用的工具，用于注入到 Prompt 中。"""
    tool_descs = []
    for tool in available_tools:
        # 从函数的 __doc__ (docstring) 中解析描述
        # 我们假设第一行是函数签名，后面是描述
        doc_lines = tool.__doc__.strip().split('\n')
        tool_name = tool.__name__
        description = "\n".join([line.strip() for line in doc_lines])
        tool_descs.append(f"- `tool_name`: {tool_name}\n  `description`: {description}")
    return "\n".join(tool_descs)

# 打印一下，看看生成的描述是什么样的
# print(get_tools_description())