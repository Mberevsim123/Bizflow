"""Google Gemini Provider Implementation (via google-genai SDK)."""

import inspect
from copy import deepcopy
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import uuid4

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.exceptions import ProviderExecutionException
from app.modules.ai.providers.base import AIProvider, LLMResponse, ToolCallPayload

logger = get_logger(__name__)

# Supported production models
CANONICAL_MODEL = "gemini-3.6-flash"
LEGACY_MODEL_MAP = {
    "gemini-1.5-pro": CANONICAL_MODEL,
    "gemini-1.5-flash": CANONICAL_MODEL,
    "gemini-2.0-flash": CANONICAL_MODEL,
    "gemini-2.5-flash": CANONICAL_MODEL,
    "gemini-2.5-pro": CANONICAL_MODEL,
}


class GeminiProvider(AIProvider):
    """Production-ready Google Gemini provider using modern google-genai SDK."""

    def __init__(self, api_key: str, model: Optional[str] = None, **kwargs: Any):
        raw_model = model or getattr(settings, "ai_model", CANONICAL_MODEL)

        # Map legacy/deprecated model identifiers to the production model
        effective_model = LEGACY_MODEL_MAP.get(raw_model.lower().strip(), raw_model)

        # Fallback safeguard if mapped string is invalid or empty
        if not effective_model or effective_model.startswith("gemini-2.5"):
            effective_model = CANONICAL_MODEL

        super().__init__(api_key=api_key, model=effective_model, **kwargs)
        self._client = None

    @classmethod
    def _sanitize_tool_schema(cls, schema: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Flatten JSON Schema into the subset accepted by Gemini function declarations.

        Pydantic emits standard JSON Schema with ``$defs`` and ``$ref`` for nested
        models/enums. The google-genai ``FunctionDeclaration`` model rejects those
        JSON Schema dialect keys, so references are resolved before binding tools.
        Server-side Pydantic validation still enforces the authoritative schema
        when a tool is actually executed.
        """
        if not schema:
            return {"type": "object", "properties": {}}

        root = deepcopy(schema)
        definitions = (
            root.get("$defs")
            or root.get("definitions")
            or root.get("defs")
            or {}
        )

        return cls._sanitize_schema_node(root, definitions, seen_refs=set())

    @classmethod
    def _sanitize_schema_node(
        cls,
        node: Any,
        definitions: Dict[str, Any],
        seen_refs: set[str],
    ) -> Any:
        if isinstance(node, list):
            return [
                cls._sanitize_schema_node(item, definitions, seen_refs)
                for item in node
            ]

        if not isinstance(node, dict):
            return node

        ref = node.get("$ref") or node.get("ref")
        if isinstance(ref, str):
            resolved = cls._resolve_local_schema_ref(ref, definitions, seen_refs)
            sibling_fields = {
                key: value
                for key, value in node.items()
                if key not in {"$ref", "ref"}
            }
            if sibling_fields:
                resolved = {**resolved, **sibling_fields}
            return cls._sanitize_schema_node(resolved, definitions, seen_refs)

        sanitized: Dict[str, Any] = {}
        nullable = bool(node.get("nullable", False))

        union_variants = node.get("anyOf") or node.get("any_of") or node.get("oneOf")
        if isinstance(union_variants, list):
            non_null_variants = [
                variant
                for variant in union_variants
                if not (isinstance(variant, dict) and variant.get("type") == "null")
            ]
            nullable = nullable or len(non_null_variants) != len(union_variants)
            if non_null_variants:
                sanitized.update(
                    cls._sanitize_schema_node(
                        non_null_variants[0],
                        definitions,
                        seen_refs,
                    )
                )

        for key, value in node.items():
            if key in {
                "$defs",
                "defs",
                "definitions",
                "$schema",
                "$id",
                "$ref",
                "ref",
                "anyOf",
                "any_of",
                "oneOf",
                "exclusiveMinimum",
                "exclusiveMaximum",
                "additionalProperties",
                "additional_properties",
            }:
                continue

            sanitized[key] = cls._sanitize_schema_node(
                value,
                definitions,
                seen_refs,
            )

        if nullable:
            sanitized["nullable"] = True

        return sanitized

    @classmethod
    def _resolve_local_schema_ref(
        cls,
        ref: str,
        definitions: Dict[str, Any],
        seen_refs: set[str],
    ) -> Dict[str, Any]:
        if ref in seen_refs:
            raise ProviderExecutionException(
                f"Gemini tool schema contains a recursive reference: {ref}"
            )

        prefixes = ("#/$defs/", "#/definitions/", "#/defs/")
        definition_name = next(
            (ref.removeprefix(prefix) for prefix in prefixes if ref.startswith(prefix)),
            None,
        )
        if not definition_name or definition_name not in definitions:
            raise ProviderExecutionException(
                f"Gemini tool schema contains an unsupported reference: {ref}"
            )

        seen_refs.add(ref)
        try:
            resolved = cls._sanitize_schema_node(
                definitions[definition_name],
                definitions,
                seen_refs,
            )
        finally:
            seen_refs.remove(ref)

        if not isinstance(resolved, dict):
            raise ProviderExecutionException(
                f"Gemini tool schema reference did not resolve to an object: {ref}"
            )
        return resolved

    def _require_api_key(self) -> None:
        if not self.api_key:
            raise ProviderExecutionException("Gemini API key is required for provider execution.")

    def _get_client(self):
        """Lazy-load the modern google-genai client."""
        self._require_api_key()
        if self._client is None:
            try:
                from google import genai

                self._client = genai.Client(api_key=self.api_key)
            except ImportError:
                logger.error("google-genai package is not installed")
                raise ProviderExecutionException(
                    "google-genai SDK missing. Install via `pip install google-genai`."
                )
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")
                raise ProviderExecutionException(
                    f"Gemini initialization error: {str(e)}"
                ) from e
        return self._client

    def _convert_tools(
        self, tools: Optional[List[Dict[str, Any]]]
    ) -> Optional[List[Any]]:
        """Converts standard JSON schema tool definitions into google-genai FunctionDeclaration objects."""
        if not tools:
            return None

        from google.genai import types

        function_declarations = []
        for tool in tools:
            name = str(tool.get("name", "")).strip()
            if not name:
                continue
            fn_decl = types.FunctionDeclaration(
                name=name,
                description=tool.get("description", ""),
                parameters=self._sanitize_tool_schema(tool.get("parameters")),
            )
            function_declarations.append(fn_decl)

        if not function_declarations:
            return None
        return [types.Tool(function_declarations=function_declarations)]

    def _build_contents(self, messages: List[Dict[str, Any]]) -> List[Any]:
        """Converts normalized message dicts into google-genai Content structures."""
        from google.genai import types

        contents = []
        for msg in messages:
            role = msg.get("role", "user")
            content_text = str(msg.get("content", "") or "").strip()
            if not content_text and role != "tool":
                continue

            # Map roles to Gemini specifications ('user' or 'model')
            gemini_role = "model" if role == "assistant" else "user"
            parts = []

            if content_text:
                parts.append(types.Part.from_text(text=content_text))

            # Handle tool call responses injected into conversation history
            if role == "tool" and "tool_call_id" in msg:
                parts.append(
                    types.Part.from_function_response(
                        name=msg.get("name", "tool_result"),
                        response={"result": content_text},
                    )
                )

            if parts:
                contents.append(types.Content(role=gemini_role, parts=parts))

        return contents

    @staticmethod
    def _extract_text_from_content(content: Any) -> str:
        parts = getattr(content, "parts", None) or []
        return "\n".join(
            str(text)
            for part in parts
            if (text := getattr(part, "text", None))
        ).strip()

    def _split_chat_history_and_message(
        self,
        contents: List[Any],
    ) -> tuple[List[Any], str]:
        """Prepare Content history plus final prompt for AsyncChat streaming.

        The service may append RAG/file context after the latest user message.
        Chat streaming accepts a single current message, so context after the
        latest user turn is folded into that final prompt instead of becoming a
        separate final user turn.
        """
        if not contents:
            return [], ""

        latest_user_index = None
        for index in range(len(contents) - 1, -1, -1):
            if getattr(contents[index], "role", None) == "user":
                latest_user_index = index
                break

        if latest_user_index is None:
            latest_user_index = len(contents) - 1

        history = contents[:latest_user_index]
        prompt_parts: List[str] = []

        for content in contents[latest_user_index:]:
            text = self._extract_text_from_content(content)
            if text:
                prompt_parts.append(text)

        return history, "\n\n".join(prompt_parts).strip()

    async def generate_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generates structured completion via Gemini async API.

        Tools remain enabled here — this is the non-streaming path, and
        AIChatService.send_message() actually executes any returned tool
        calls via AIToolExecutor before finishing the turn.
        """
        try:
            from google.genai import types

            client = self._get_client()
            contents = self._build_contents(messages)
            converted_tools = self._convert_tools(tools)

            config_kwargs: Dict[str, Any] = {
                "temperature": temperature
                if temperature is not None
                else getattr(settings, "ai_temperature", 0.7),
                "max_output_tokens": max_tokens
                or getattr(settings, "ai_max_tokens", 4096),
                "system_instruction": system_prompt if system_prompt else None,
                "tools": converted_tools,
            }

            # Disable SDK-level automatic function calling so the orchestration service handles tool execution
            if converted_tools:
                config_kwargs["automatic_function_calling"] = (
                    types.AutomaticFunctionCallingConfig(disable=True)
                )

            config = types.GenerateContentConfig(**config_kwargs)

            response = await client.aio.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )

            # Safely parse Token Usage Metadata handling None values
            usage = getattr(response, "usage_metadata", None)
            input_tokens = (
                (getattr(usage, "prompt_token_count", 0) or 0) if usage else 0
            )
            output_tokens = (
                (getattr(usage, "candidates_token_count", 0) or 0) if usage else 0
            )
            total_tokens = (
                (
                    getattr(usage, "total_token_count", 0)
                    or (input_tokens + output_tokens)
                )
                if usage
                else 0
            )

            text_parts: List[str] = []
            tool_calls_payload: List[ToolCallPayload] = []

            # Inspect parts directly to avoid trigger-happy response.text property warnings
            candidates = getattr(response, "candidates", None) or []
            for candidate in candidates:
                cand_content = getattr(candidate, "content", None)
                parts = getattr(cand_content, "parts", None) or []
                for part in parts:
                    if getattr(part, "text", None):
                        text_parts.append(part.text)
                    elif getattr(part, "function_call", None):
                        fn_call = part.function_call
                        tool_calls_payload.append(
                            ToolCallPayload(
                                id=f"call_{uuid4().hex[:8]}",
                                name=fn_call.name,
                                arguments=dict(fn_call.args) if fn_call.args else {},
                            )
                        )

            content_text = "".join(text_parts)
            finish_reason = "tool_calls" if tool_calls_payload else "stop"

            return LLMResponse(
                content=content_text,
                role="assistant",
                tool_calls=tool_calls_payload if tool_calls_payload else None,
                finish_reason=finish_reason,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                raw_response=response,
            )

        except ProviderExecutionException:
            raise
        except Exception as e:
            logger.error(f"Gemini provider generate_response error: {e}")
            raise ProviderExecutionException(
                f"Gemini execution failed: {str(e)}"
            ) from e

    async def stream_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Streams token response chunks asynchronously.

        Tool calling is intentionally NOT enabled for streamed turns: no
        consumer in the streaming path (AIChatService.send_message_stream)
        executes tool calls or feeds a function response back to the
        model. Previously `tools` was still passed into this call, so the
        model could legitimately call a tool mid-stream — after which the
        turn had nothing further to yield, and the stream would hang
        indefinitely (or until an external timeout) with no error raised.
        Requests that need tool execution should go through the
        non-streaming `generate_response` path, where AIToolExecutor is
        actually wired up.

        If a function-call part is still somehow received (e.g. a future
        change re-enables tools here without updating the consumer), it's
        treated as a hard failure and raised immediately, rather than
        logged and silently ignored — turning a silent multi-second hang
        into an instant, catchable error.
        """
        if tools:
            logger.info(
                "gemini_stream_tools_ignored",
                reason="Tool execution is not supported for streamed responses; "
                "use the non-streaming path for tool-invoking requests.",
                tool_count=len(tools),
            )

        try:
            from google.genai import types

            client = self._get_client()
            contents = self._build_contents(messages)

            config = types.GenerateContentConfig(
                temperature=temperature
                if temperature is not None
                else getattr(settings, "ai_temperature", 0.7),
                max_output_tokens=max_tokens
                or getattr(settings, "ai_max_tokens", 4096),
                system_instruction=system_prompt if system_prompt else None,
                # tools intentionally omitted — see docstring
            )

            history, message = self._split_chat_history_and_message(contents)
            if not message:
                raise ProviderExecutionException("Gemini streaming requires a non-empty message.")

            chat = client.aio.chats.create(
                model=self.model,
                history=history,
            )

            response_stream = chat.send_message_stream(
                message=message,
                config=config,
            )
            if inspect.isawaitable(response_stream):
                response_stream = await response_stream

            async for chunk in response_stream:
                candidates = getattr(chunk, "candidates", None) or []
                for candidate in candidates:
                    cand_content = getattr(candidate, "content", None)
                    parts = getattr(cand_content, "parts", None) or []
                    for part in parts:
                        text_val = getattr(part, "text", None)
                        if text_val:
                            yield text_val
                        elif getattr(part, "function_call", None):
                            fn_call = part.function_call
                            # Defensive backstop only — should be unreachable
                            # now that tools aren't sent to the streaming
                            # config. Fail loudly and immediately instead of
                            # logging-and-continuing, which previously left
                            # the stream to hang with no further chunks and
                            # no error.
                            logger.error(
                                "gemini_stream_unexpected_function_call",
                                tool_name=fn_call.name,
                            )
                            raise ProviderExecutionException(
                                f"Model attempted to call tool '{fn_call.name}' "
                                f"during a streamed response, which is not "
                                f"supported. Retry without streaming."
                            )

        except ProviderExecutionException:
            raise
        except Exception as e:
            logger.error(f"Gemini provider streaming error: {e}")
            raise ProviderExecutionException(
                f"Gemini streaming failed: {str(e)}"
            ) from e

    async def health_check(self) -> bool:
        """Health check for Gemini service."""
        try:
            from google.genai import types

            client = self._get_client()
            config = types.GenerateContentConfig(max_output_tokens=1)
            await client.aio.models.generate_content(
                model=self.model,
                contents="ping",
                config=config,
            )
            return True
        except Exception as e:
            logger.warning(f"Gemini health check failed: {e}")
            return False
