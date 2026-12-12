"""OpenAI LLM integration service with grounded RAG prompts and safe error handling."""

from __future__ import annotations

import logging
from collections.abc import Sequence

import openai
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import Settings, get_settings
from app.rag.prompts import (
    COMPARE_SYSTEM_PROMPT,
    CONTEXTUALIZE_QUERY_SYSTEM_PROMPT,
    QA_SYSTEM_PROMPT,
    SUMMARIZE_SYSTEM_PROMPT,
    SUMMARY_STYLE_INSTRUCTIONS,
)
from app.utils.exceptions import LLMServiceError, MissingAPIKeyError

logger = logging.getLogger(__name__)


class LLMService:
    """Encapsulates OpenAI chat completions for query rewriting, Q&A, comparison, and summarization."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def ensure_configured(self) -> None:
        """Verify an OpenAI API key is configured before making LLM calls."""
        if not self.settings.is_openai_configured():
            raise MissingAPIKeyError()

    def _build_client(self, *, temperature: float | None = None) -> ChatOpenAI:
        self.ensure_configured()
        resolved_temp = (
            self.settings.openai_temperature if temperature is None else float(temperature)
        )
        kwargs: dict[str, object] = {
            "model": self.settings.openai_model,
            "api_key": self.settings.openai_api_key.strip(),
            "temperature": resolved_temp,
            "timeout": 60,
            "max_retries": 2,
        }
        if self.settings.openai_base_url:
            kwargs["base_url"] = self.settings.openai_base_url.strip()
        return ChatOpenAI(**kwargs)

    @staticmethod
    def _to_langchain_history(history: Sequence[dict[str, str]]) -> list[BaseMessage]:
        messages: list[BaseMessage] = []
        for item in history:
            role = item.get("role", "")
            content = (item.get("content") or "").strip()
            if not content:
                continue
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
        return messages

    def _invoke(self, client: ChatOpenAI, messages: list[BaseMessage]) -> str:
        try:
            response = client.invoke(messages)
            text = response.content if isinstance(response.content, str) else str(response.content)
            return text.strip()
        except openai.AuthenticationError as exc:
            logger.warning("OpenAI authentication failed (status=%s).", getattr(exc, "status_code", 401))
            raise LLMServiceError(
                "Authentication with OpenAI failed. Please verify your OPENAI_API_KEY in backend/.env."
            ) from exc
        except openai.RateLimitError as exc:
            logger.warning("OpenAI rate limit / quota exceeded.")
            raise LLMServiceError(
                "OpenAI rate limit or quota exceeded. Please try again shortly or check your billing quota."
            ) from exc
        except openai.APIConnectionError as exc:
            logger.warning("Could not connect to OpenAI API.")
            raise LLMServiceError(
                "Unable to reach the OpenAI API. Please check your network connection."
            ) from exc
        except openai.APIError as exc:
            logger.warning("OpenAI API returned an error: %s", type(exc).__name__)
            raise LLMServiceError(
                "The AI provider returned an unexpected error while generating a response."
            ) from exc
        except Exception as exc:
            logger.exception("Unexpected error during LLM invocation: %s", type(exc).__name__)
            raise LLMServiceError(
                f"Failed to generate response from LLM: {type(exc).__name__}"
            ) from exc

    def contextualize_query(
        self,
        *,
        question: str,
        history: Sequence[dict[str, str]],
    ) -> str:
        """Rewrite a follow-up question into a standalone search query using chat history."""
        clean_question = question.strip()
        if not history:
            return clean_question

        self.ensure_configured()
        client = self._build_client(temperature=0.0)
        messages: list[BaseMessage] = [
            SystemMessage(content=CONTEXTUALIZE_QUERY_SYSTEM_PROMPT),
            *self._to_langchain_history(history[-6:]),
            HumanMessage(
                content=(
                    f"Latest user question: {clean_question}\n\n"
                    "Standalone search query:"
                )
            ),
        ]
        rewritten = self._invoke(client, messages)
        return rewritten or clean_question

    def generate_rag_answer(
        self,
        *,
        question: str,
        context: str,
        history: Sequence[dict[str, str]] = (),
        compare_mode: bool = False,
        temperature: float | None = None,
    ) -> str:
        """Generate a grounded answer from retrieved context and optional conversation history."""
        self.ensure_configured()
        client = self._build_client(temperature=temperature)

        template = COMPARE_SYSTEM_PROMPT if compare_mode else QA_SYSTEM_PROMPT
        system_prompt = template.format(context=context)

        messages: list[BaseMessage] = [
            SystemMessage(content=system_prompt),
            *self._to_langchain_history(history),
            HumanMessage(content=question.strip()),
        ]
        return self._invoke(client, messages)

    def summarize_document(
        self,
        *,
        document_name: str,
        excerpts: str,
        style: str = "executive",
    ) -> str:
        """Generate a grounded summary of a document from representative page excerpts."""
        self.ensure_configured()
        client = self._build_client(temperature=0.2)

        style_instruction = SUMMARY_STYLE_INSTRUCTIONS.get(
            style, SUMMARY_STYLE_INSTRUCTIONS["executive"]
        )
        system_prompt = SUMMARIZE_SYSTEM_PROMPT.format(
            document_name=document_name,
            style_instruction=style_instruction,
            context=excerpts,
        )
        messages: list[BaseMessage] = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Please summarize '{document_name}'."),
        ]
        return self._invoke(client, messages)
