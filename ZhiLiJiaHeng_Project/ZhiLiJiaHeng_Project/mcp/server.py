"""小律同学 MCP Server。

将核心法律工具封装为 MCP（Model Context Protocol）标准接口，
支持任意 MCP 客户端（Claude Desktop、Cursor 等）调用本系统的法律检索能力。

运行方式：
    python -m mcp.server

协议背景：
    Anthropic Model Context Protocol（MCP）是工具层标准化协议，
    体现工具互操作性（tool interoperability）设计原则：
    工具不应绑定特定 AI 系统，而应暴露标准接口供任意客户端调用。
"""

import asyncio
import json
import sys

# 确保工具注册
import tools.legal  # noqa: F401

from tools.registry import registry


# ──────────────────────────────────────────────────────────────────────
# 工具描述（暴露给 MCP 客户端的元数据）
# ──────────────────────────────────────────────────────────────────────

_MCP_TOOLS = [
    {
        "name": "search_cases",
        "description": "语义检索中国裁判文书。输入案情描述或争议焦点，返回相关案例列表（含案号、法院、裁判日期、摘要）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "案情描述或法律争议焦点"},
                "page_size": {"type": "integer", "description": "返回数量，默认 5，最大 10", "default": 5},
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_laws",
        "description": "语义检索中国法律法规。输入法律问题或关键词，返回相关法律条文列表。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "法律问题或关键词"},
                "page_size": {"type": "integer", "description": "返回数量，默认 5，最大 10", "default": 5},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_case_detail",
        "description": "根据案例 ID 获取裁判文书全文（判决书正文、当事人、裁判理由）。通常在 search_cases 返回列表后使用。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "case_id": {"type": "string", "description": "案例 ID（来自 search_cases 返回结果）"},
            },
            "required": ["case_id"],
        },
    },
    {
        "name": "get_law_detail",
        "description": "根据法规 ID 获取法律法规全文。通常在 search_laws 返回结果的基础上，对重要条文进一步获取全文。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "law_id": {"type": "string", "description": "法规 ID（来自 search_laws 返回结果）"},
            },
            "required": ["law_id"],
        },
    },
    {
        "name": "legal_research",
        "description": "深度法律研究分析。输入法律问题，返回包含法律依据、裁判规则、结论建议的综合分析报告。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "需要深度研究的法律问题"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "review_contract",
        "description": "合同审查。识别高/中/低三级风险条款，提供修改建议和法律依据。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contract_text": {"type": "string", "description": "合同完整文本"},
            },
            "required": ["contract_text"],
        },
    },
]


# ──────────────────────────────────────────────────────────────────────
# MCP stdio 协议处理（JSON-RPC over stdin/stdout）
# ──────────────────────────────────────────────────────────────────────

async def handle_request(request: dict) -> dict:
    """处理单条 MCP JSON-RPC 请求。"""
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "小律同学", "version": "1.0.0"},
            },
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": _MCP_TOOLS},
        }

    elif method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})

        try:
            result_text = registry.execute(tool_name, json.dumps(arguments))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": result_text}],
                    "isError": False,
                },
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"工具执行失败: {e}"}],
                    "isError": True,
                },
            }

    elif method == "notifications/initialized":
        # 客户端初始化完成通知，无需回复
        return None

    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


async def run_stdio():
    """通过 stdin/stdout 运行 MCP 服务器（stdio transport）。

    使用 run_in_executor 将阻塞 I/O 包装为协程，兼容 Python 3.10+。
    """
    loop = asyncio.get_event_loop()

    def _read_line() -> str:
        return sys.stdin.readline()

    def _write(text: str) -> None:
        sys.stdout.write(text)
        sys.stdout.flush()

    while True:
        try:
            line = await loop.run_in_executor(None, _read_line)
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            request = json.loads(line)
            response = await handle_request(request)
            if response is not None:
                await loop.run_in_executor(
                    None, _write, json.dumps(response, ensure_ascii=False) + "\n"
                )
        except (json.JSONDecodeError, EOFError):
            break
        except Exception:
            continue


if __name__ == "__main__":
    asyncio.run(run_stdio())
