import json
import re
import requests
from typing import Dict, Iterator, List

from providers.base import BaseLLMProvider
from utils.config import config


class DeepSeekProvider(BaseLLMProvider):
    """DeepSeek-V3 Provider。

    在现有 DeepSeekHandler 基础上新增 function_call 支持，
    专供 Agent 层使用（与旧路径的 deepseek_handler 并存，互不干扰）。
    """

    def __init__(self):
        self._config = config  # 存引用，调用时才读，与 deepseek_handler 保持一致

    @property
    def _url(self) -> str:
        return self._config.deepseek_url

    @property
    def _model(self) -> str:
        return self._config.deepseek_model

    @property
    def _headers(self) -> Dict:
        return {
            "Authorization": f"Bearer {self._config.deepseek_api_key}",
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------
    # 普通对话
    # ------------------------------------------------------------------

    def chat(self, messages: List[Dict], temperature: float = 0.3, **kwargs) -> str:
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        parts = []
        with requests.post(
            self._url, headers=self._headers, json=payload, stream=True, timeout=120
        ) as resp:
            resp.raise_for_status()
            resp.encoding = "utf-8"
            for raw in resp.iter_lines(decode_unicode=True):
                if not raw:
                    continue
                line = raw.strip()
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    text = chunk["choices"][0].get("delta", {}).get("content") or ""
                    if text:
                        parts.append(text)
                except (json.JSONDecodeError, KeyError):
                    continue
        return "".join(parts)

    def chat_stream(self, messages: List[Dict], temperature: float = 0.3, **kwargs) -> Iterator[str]:
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        with requests.post(
            self._url, headers=self._headers, json=payload, stream=True, timeout=120
        ) as resp:
            resp.raise_for_status()
            resp.encoding = "utf-8"
            for raw in resp.iter_lines(decode_unicode=True):
                if not raw:
                    continue
                line = raw.strip()
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    text = chunk["choices"][0].get("delta", {}).get("content") or ""
                    if text:
                        yield text
                except (json.JSONDecodeError, KeyError):
                    continue

    # ------------------------------------------------------------------
    # Function Calling（Agent 核心接口）
    # ------------------------------------------------------------------

    def function_call(
        self,
        messages: List[Dict],
        tools: List[Dict],
        temperature: float = 0.0,
        **kwargs,
    ) -> Dict:
        """ReAct-via-Prompt 方式调用工具。

        SiliconFlow 不支持原生 Function Calling（带 tools 参数会返回 403），
        改用 prompt 注入：将工具描述写入 system message，让 LLM 输出 JSON 格式
        的工具调用，本方法解析后返回与原生 function calling 相同的 choice dict，
        调用方（executor/base_worker）无需任何修改。
        """
        if not tools:
            content = self.chat(messages, temperature=temperature)
            return {"finish_reason": "stop", "message": {"content": content, "tool_calls": None}}

        tool_prompt = self._build_tool_prompt(tools)
        augmented: List[Dict] = []
        injected = False
        for m in messages:
            if m.get("role") == "system" and not injected:
                augmented.append({"role": "system", "content": m["content"] + "\n\n" + tool_prompt})
                injected = True
            else:
                augmented.append(m)
        if not injected:
            augmented = [{"role": "system", "content": tool_prompt}] + list(messages)

        content = self.chat(augmented, temperature=temperature)
        return self._parse_tool_response(content)

    def _build_tool_prompt(self, tools: List[Dict]) -> str:
        """将工具列表转为注入 system prompt 的 ReAct 工具调用说明。"""
        lines = [
            "【工具调用规则】",
            "需要调用工具时，只输出以下 JSON，不包含任何其他文字：",
            '{"thought": "一句话说明为什么调用这个工具", "tool_call": {"name": "工具名", "arguments": {参数键值对}}}',
            "不需要调用工具时，直接输出文字答复。",
            "",
            "可用工具：",
        ]
        for t in tools:
            fn = t.get("function", {})
            name = fn.get("name", "")
            desc = fn.get("description", "")
            props = fn.get("parameters", {}).get("properties", {})
            required = fn.get("parameters", {}).get("required", [])
            param_str = ", ".join(
                f"{k}({'必填' if k in required else '可选'})"
                for k in props
            )
            lines.append(f"- {name}({param_str}): {desc}")
        return "\n".join(lines)

    def _parse_tool_response(self, response: str) -> Dict:
        """解析 LLM 输出，识别工具调用或普通文本答复。

        支持两种格式：
        1. 我们规定的 JSON：{"tool_call": {"name": "...", "arguments": {...}}}
        2. DeepSeek 原生特殊 token：<｜tool▁calls▁begin｜>...<｜tool▁calls▁end｜>
        """
        text = response.strip()

        # ── 格式 1：DeepSeek 原生特殊 token ──────────────────────────────
        if "<｜tool▁calls▁begin｜>" in text:
            tool_calls = self._parse_deepseek_native_calls(text)
            if tool_calls:
                return {"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": tool_calls}}

        # ── 格式 2：我们规定的 JSON ────────────────────────────────────────
        clean = text
        if clean.startswith("```"):
            clean = re.sub(r"^```(?:json)?\s*", "", clean)
            clean = re.sub(r"\s*```$", "", clean).strip()

        try:
            data = json.loads(clean)
            if isinstance(data, dict) and "tool_call" in data:
                thought = data.get("thought", "")
                tc = data["tool_call"]
                name = tc.get("name", "")
                args = tc.get("arguments", {})
                return {
                    "finish_reason": "tool_calls",
                    "message": {
                        "content": thought,  # Thought 存入 content，executor 取出记录到 trace
                        "tool_calls": [{
                            "id": f"call_{name}",
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": json.dumps(args, ensure_ascii=False),
                            },
                        }],
                    },
                }
        except (json.JSONDecodeError, ValueError, AttributeError):
            pass

        return {"finish_reason": "stop", "message": {"content": response.strip(), "tool_calls": None}}

    def _parse_deepseek_native_calls(self, text: str) -> list:
        """解析 DeepSeek 原生工具调用格式：
        <｜tool▁calls▁begin｜><｜tool▁call▁begin｜>function<｜tool▁sep｜>tool_name
        {args_json}
        <｜tool▁call▁end｜><｜tool▁calls▁end｜>
        """
        tool_calls = []
        # 每个 <｜tool▁call▁begin｜>...<｜tool▁call▁end｜> 块
        pattern = r"<｜tool▁call▁begin｜>\w+<｜tool▁sep｜>(\w+)(.*?)<｜tool▁call▁end｜>"
        for m in re.finditer(pattern, text, re.DOTALL):
            tool_name = m.group(1).strip()
            args_raw = m.group(2).strip()
            # 去除代码块包裹（```json ... ``` 或 ``` ... ```）
            args_raw = re.sub(r"^```(?:json)?\s*\n?", "", args_raw)
            args_raw = re.sub(r"\n?```\s*$", "", args_raw).strip()
            try:
                args = json.loads(args_raw)
                tool_calls.append({
                    "id": f"call_{tool_name}",
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": json.dumps(args, ensure_ascii=False),
                    },
                })
            except (json.JSONDecodeError, ValueError):
                continue
        return tool_calls


# 全局实例（Agent 层专用）
deepseek_provider = DeepSeekProvider()
