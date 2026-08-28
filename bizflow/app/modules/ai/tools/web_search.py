
from __future__ import annotations

import asyncio
import html
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext

logger = get_logger(__name__)


class WebSearchTool(BaseBizFlowTool):
    """Enterprise public web and news search tool."""

    name = "web_search"

    description = (
        "Searches the public internet for current and external information. "
        "Use this tool when the user asks about current events, recent news, "
        "market developments, public facts, recent changes, or information "
        "that is not available in the organization's private knowledge base. "
        "Use news search for time-sensitive events and web search for general "
        "public information. Do not use this tool to retrieve private "
        "organization data."
    )

    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False

    # Keep authorization explicit at the tool level.
    #
    # If this permission has not yet been added to your canonical permission
    # definitions, add it there before enabling the tool for users.
    required_permission = "ai.web_search.execute"

    # ------------------------------------------------------------------
    # Operational limits
    # ------------------------------------------------------------------

    MIN_QUERY_LENGTH = 2
    MAX_QUERY_LENGTH = 500

    DEFAULT_MAX_RESULTS = 5
    MAX_RESULTS = 10

    DEFAULT_TIMEOUT_SECONDS = 10
    MAX_TIMEOUT_SECONDS = 20

    DEFAULT_REGION = "wt-wt"
    DEFAULT_SEARCH_TYPE = "web"

    # Application-wide concurrency protection.
    #
    # This prevents an AI workload from creating an unlimited number of
    # simultaneous outbound search requests inside one Python process.
    _search_semaphore = asyncio.Semaphore(10)

    # ------------------------------------------------------------------
    # LLM tool schema
    # ------------------------------------------------------------------

    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "A concise search query optimized for public web "
                    "information. Example: "
                    "'US Iran conflict global oil prices 2026'."
                ),
            },
            "search_type": {
                "type": "string",
                "enum": ["web", "news"],
                "default": "web",
                "description": (
                    "Search mode. Use 'news' for current events, "
                    "breaking developments, and recent reporting. "
                    "Use 'web' for general public information."
                ),
            },
            "max_results": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "default": 5,
                "description": (
                    "Maximum number of search results to return. "
                    "The server enforces a maximum of 10."
                ),
            },
            "timelimit": {
                "type": "string",
                "enum": ["d", "w", "m", "y"],
                "description": (
                    "Optional freshness filter: "
                    "'d' = day, 'w' = week, 'm' = month, "
                    "'y' = year."
                ),
            },
            "region": {
                "type": "string",
                "default": "wt-wt",
                "description": (
                    "Search region/language, such as 'us-en', "
                    "'uk-en', 'ng-en', or 'wt-wt'."
                ),
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    }

    # ------------------------------------------------------------------
    # BaseBizFlowTool implementation
    # ------------------------------------------------------------------

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute a controlled public web/news search.

        Args:
            db:
                Active SQLAlchemy session supplied by the common tool
                execution contract. Web search itself does not require
                database access.

            ctx:
                Runtime tenant/user/conversation context.

            arguments:
                Validated or provider-generated tool arguments.

        Returns:
            A normalized dictionary suitable for passing back to the
            AI orchestration layer.
        """

        del db  # Web search does not require database access.

        query = self._normalize_query(arguments.get("query"))

        if not query:
            return self._failure(
                query="",
                error="Search query cannot be empty.",
            )

        if len(query) < self.MIN_QUERY_LENGTH:
            return self._failure(
                query=query,
                error="Search query is too short.",
            )

        if len(query) > self.MAX_QUERY_LENGTH:
            return self._failure(
                query=query,
                error=(
                    "Search query exceeds the maximum allowed length "
                    f"of {self.MAX_QUERY_LENGTH} characters."
                ),
            )

        search_type = self._normalize_search_type(
            arguments.get("search_type")
        )

        max_results = self._normalize_max_results(
            arguments.get("max_results")
        )

        timelimit = self._normalize_timelimit(
            arguments.get("timelimit")
        )

        region = self._normalize_region(
            arguments.get("region")
        )

        logger.info(
            "web_search_started",
            query=query,
            search_type=search_type,
            max_results=max_results,
            timelimit=timelimit,
            region=region,
            user_id=str(ctx.user_id),
            organization_id=str(ctx.organization_id),
            conversation_id=str(ctx.conversation_id),
        )

        try:
            async with self._search_semaphore:
                raw_results = await self._search_ddgs(
                    query=query,
                    search_type=search_type,
                    max_results=max_results,
                    timelimit=timelimit,
                    region=region,
                )

        except Exception as exc:
            # Never expose provider-specific errors, stack traces, or
            # implementation details to the model/user.
            logger.exception(
                "web_search_failed",
                query=query,
                search_type=search_type,
                error_type=type(exc).__name__,
                user_id=str(ctx.user_id),
                organization_id=str(ctx.organization_id),
                conversation_id=str(ctx.conversation_id),
            )

            return self._failure(
                query=query,
                search_type=search_type,
                error=(
                    "The public web search service is temporarily "
                    "unavailable. Please try again."
                ),
            )

        results = self._normalize_results(
            raw_results,
            max_results=max_results,
            search_type=search_type,
        )

        logger.info(
            "web_search_completed",
            query=query,
            search_type=search_type,
            result_count=len(results),
            user_id=str(ctx.user_id),
            organization_id=str(ctx.organization_id),
            conversation_id=str(ctx.conversation_id),
        )

        if not results:
            return {
                "success": True,
                "query": query,
                "search_type": search_type,
                "count": 0,
                "results": [],
                "message": (
                    "No relevant public web results were found for "
                    "the supplied query."
                ),
            }

        return {
            "success": True,
            "query": query,
            "search_type": search_type,
            "count": len(results),
            "results": results,
        }

    def get_parameters_schema(self) -> Dict[str, Any]:
        """Return JSON Schema used by LLM provider tool calling."""

        return self.parameters

    # ------------------------------------------------------------------
    # DDGS provider
    # ------------------------------------------------------------------

    async def _search_ddgs(
        self,
        *,
        query: str,
        search_type: str,
        max_results: int,
        timelimit: Optional[str],
        region: str,
    ) -> List[Dict[str, Any]]:
        """Execute DDGS without blocking the asyncio event loop.

        DDGS exposes a synchronous API, so the actual provider call is
        intentionally moved into a worker thread.
        """

        timeout = self._get_timeout_seconds()

        def _sync_search() -> List[Dict[str, Any]]:
            from ddgs import DDGS
            from ddgs.exceptions import (
                DDGSException,
                RatelimitException,
                TimeoutException,
            )

            try:
                with DDGS(
                    timeout=timeout,
                    verify=True,
                ) as search_client:

                    if search_type == "news":
                        return list(
                            search_client.news(
                                query,
                                region=region,
                                safesearch="moderate",
                                timelimit=timelimit,
                                max_results=max_results,
                                page=1,
                                backend="auto",
                            )
                        )

                    return list(
                        search_client.text(
                            query,
                            region=region,
                            safesearch="moderate",
                            timelimit=timelimit,
                            max_results=max_results,
                            page=1,
                            backend="auto",
                        )
                    )

            except RatelimitException:
                logger.warning(
                    "web_search_rate_limited",
                    query=query,
                    search_type=search_type,
                )
                raise

            except TimeoutException:
                logger.warning(
                    "web_search_timeout",
                    query=query,
                    search_type=search_type,
                    timeout=timeout,
                )
                raise

            except DDGSException:
                logger.warning(
                    "web_search_provider_error",
                    query=query,
                    search_type=search_type,
                )
                raise

        return await asyncio.to_thread(_sync_search)

    # ------------------------------------------------------------------
    # Result normalization
    # ------------------------------------------------------------------

    def _normalize_results(
        self,
        results: List[Dict[str, Any]],
        *,
        max_results: int,
        search_type: str,
    ) -> List[Dict[str, Any]]:
        """Normalize, validate, deduplicate, and limit provider results."""

        normalized: List[Dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in results:
            if not isinstance(item, dict):
                continue

            url = self._normalize_url(
                item.get("href")
                or item.get("url")
                or item.get("link")
            )

            if not url or url in seen_urls:
                continue

            title = self._clean_text(
                item.get("title")
            )

            snippet = self._clean_text(
                item.get("body")
                or item.get("snippet")
                or item.get("description")
            )

            seen_urls.add(url)

            result: Dict[str, Any] = {
                "title": title or "Untitled",
                "url": url,
                "snippet": snippet,
            }

            # News results may expose additional metadata.
            if search_type == "news":
                published_at = self._clean_text(
                    item.get("date")
                    or item.get("published")
                    or item.get("published_at")
                )

                source = self._clean_text(
                    item.get("source")
                    or item.get("publisher")
                )

                if published_at:
                    result["published_at"] = published_at

                if source:
                    result["source"] = source

            normalized.append(result)

            if len(normalized) >= max_results:
                break

        return normalized

    # ------------------------------------------------------------------
    # Input validation
    # ------------------------------------------------------------------

    @classmethod
    def _normalize_query(cls, value: Any) -> str:
        """Normalize whitespace and reject non-string input."""

        if not isinstance(value, str):
            return ""

        return " ".join(value.strip().split())

    @staticmethod
    def _normalize_search_type(value: Any) -> str:
        """Normalize search mode."""

        if isinstance(value, str):
            value = value.strip().lower()

        if value in {"web", "news"}:
            return value

        return "web"

    @classmethod
    def _normalize_max_results(cls, value: Any) -> int:
        """Apply server-side result limits."""

        try:
            value = int(value)
        except (TypeError, ValueError):
            return cls.DEFAULT_MAX_RESULTS

        return max(
            1,
            min(value, cls.MAX_RESULTS),
        )

    @staticmethod
    def _normalize_timelimit(
        value: Any,
    ) -> Optional[str]:
        """Validate DDGS time-limit values."""

        if value in {"d", "w", "m", "y"}:
            return value

        return None

    @classmethod
    def _normalize_region(cls, value: Any) -> str:
        """Validate a conservative DDGS region format."""

        if not isinstance(value, str):
            return cls.DEFAULT_REGION

        value = value.strip().lower()

        if not value:
            return cls.DEFAULT_REGION

        # Examples:
        #   us-en
        #   uk-en
        #   ng-en
        #   wt-wt
        #   us
        if not re.fullmatch(
            r"[a-z]{2}(?:-[a-z]{2})?",
            value,
        ):
            return cls.DEFAULT_REGION

        return value

    # ------------------------------------------------------------------
    # Provider configuration
    # ------------------------------------------------------------------

    @classmethod
    def _get_timeout_seconds(cls) -> int:
        """Return a bounded provider timeout from application settings."""

        configured = getattr(
            settings,
            "WEB_SEARCH_TIMEOUT_SECONDS",
            cls.DEFAULT_TIMEOUT_SECONDS,
        )

        try:
            configured = int(configured)
        except (TypeError, ValueError):
            configured = cls.DEFAULT_TIMEOUT_SECONDS

        return max(
            1,
            min(configured, cls.MAX_TIMEOUT_SECONDS),
        )

    # ------------------------------------------------------------------
    # Sanitization
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_text(value: Any) -> str:
        """Strip HTML and normalize provider text."""

        if value is None:
            return ""

        text = str(value)

        # Remove HTML elements.
        text = re.sub(
            r"<[^>]*>",
            " ",
            text,
            flags=re.DOTALL,
        )

        # Decode HTML entities.
        text = html.unescape(text)

        # Normalize whitespace.
        return " ".join(text.split())

    @staticmethod
    def _normalize_url(
        value: Any,
    ) -> Optional[str]:
        """Validate and normalize result URLs.

        Only public HTTP(S) URLs are accepted.
        """

        if not isinstance(value, str):
            return None

        url = value.strip()

        if not url:
            return None

        if any(char.isspace() for char in url):
            return None

        try:
            parsed = urlparse(url)
        except ValueError:
            return None

        if parsed.scheme not in {"http", "https"}:
            return None

        if not parsed.netloc:
            return None

        return url

    # ------------------------------------------------------------------
    # Error response
    # ------------------------------------------------------------------

    @staticmethod
    def _failure(
        *,
        query: str,
        error: str,
        search_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a consistent tool failure response."""

        response: Dict[str, Any] = {
            "success": False,
            "query": query,
            "count": 0,
            "results": [],
            "error": error,
        }

        if search_type:
            response["search_type"] = search_type

        return response
