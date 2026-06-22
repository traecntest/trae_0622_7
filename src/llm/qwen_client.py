import json
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, AsyncGenerator
import requests

from ..config import Config


@dataclass
class GenerationResult:
    text: str
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    success: bool = True
    error: Optional[str] = None


class QwenClient:
    def __init__(self, api_key: str = None, model: str = None, base_url: str = None):
        self.api_key = api_key or Config.DASHSCOPE_API_KEY
        self.model = model or Config.QWEN_MODEL
        self.base_url = base_url or Config.QWEN_BASE_URL
        self.endpoint = f"{self.base_url}/chat/completions"
        self._active_response: Optional[requests.Response] = None

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.startswith("sk-") and not self.api_key.startswith("sk-sp-"))

    def abort(self):
        if self._active_response is not None:
            try:
                self._active_response.close()
            except Exception:
                pass
            self._active_response = None

    def _build_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_messages(
        self,
        user_input: str,
        system_prompt: str = "",
        context_prompt: str = "",
        target_audience: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        messages = []

        full_system_prompt = system_prompt
        if context_prompt:
            full_system_prompt = f"{system_prompt}\n\n{context_prompt}"
        if target_audience:
            full_system_prompt = f"{full_system_prompt}\n\n当前沟通对象：{target_audience}，请根据沟通对象调整语气和措辞。"

        if full_system_prompt:
            messages.append({"role": "system", "content": full_system_prompt})

        if conversation_history:
            messages.extend(conversation_history)

        user_message = f"""请将以下原文润色成符合当前人设和场景的回复文本：

【原文】
{user_input}

【要求】
1. 严格遵循系统提示中定义的人设风格
2. 保持原文的核心意思不变
3. 仅输出润色后的文本，不要添加额外的解释、说明或标记
4. 确保语言自然流畅，符合日常沟通习惯"""

        messages.append({"role": "user", "content": user_message})
        return messages

    def generate(
        self,
        user_input: str,
        system_prompt: str = "",
        context_prompt: str = "",
        target_audience: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> GenerationResult:
        if not self.is_configured():
            return GenerationResult(
                text="",
                success=False,
                error="API密钥未配置或无效。请在.env文件中设置有效的DASHSCOPE_API_KEY（标准sk-开头，非sk-sp-团队版密钥）。"
            )

        try:
            messages = self._build_messages(
                user_input, system_prompt, context_prompt, target_audience, conversation_history
            )

            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }

            response = requests.post(
                self.endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                text = data["choices"][0]["message"]["content"].strip()
                usage = data.get("usage", {})
                return GenerationResult(
                    text=text,
                    model=data.get("model", self.model),
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    total_tokens=usage.get("total_tokens", 0),
                    success=True,
                )
            else:
                error_msg = data.get("message", "未知错误") if "message" in data else "响应格式错误"
                return GenerationResult(text="", success=False, error=error_msg)

        except requests.exceptions.RequestException as e:
            return GenerationResult(text="", success=False, error=f"网络请求失败: {str(e)}")
        except json.JSONDecodeError as e:
            return GenerationResult(text="", success=False, error=f"响应解析失败: {str(e)}")
        except Exception as e:
            return GenerationResult(text="", success=False, error=f"生成失败: {str(e)}")

    def generate_stream(
        self,
        user_input: str,
        system_prompt: str = "",
        context_prompt: str = "",
        target_audience: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncGenerator[str, None]:
        if not self.is_configured():
            yield "API密钥未配置或无效。请在.env文件中设置有效的DASHSCOPE_API_KEY。"
            return

        try:
            messages = self._build_messages(
                user_input, system_prompt, context_prompt, target_audience, conversation_history
            )

            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }

            response = requests.post(
                self.endpoint,
                headers=self._build_headers(),
                json=payload,
                timeout=60,
                stream=True,
            )
            response.raise_for_status()
            self._active_response = response

            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            if "choices" in data and len(data["choices"]) > 0:
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield f"\n[错误: {str(e)}]"
        finally:
            self._active_response = None
