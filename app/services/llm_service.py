"""LLM factory: returns a LangChain BaseChatModel based on configuration."""

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import settings

_SUPPORTED_PROVIDERS = ("openai", "anthropic", "deepseek")


def get_llm() -> BaseChatModel:
    """Create and return a chat model instance based on LLM_PROVIDER setting.

    Raises:
        ValueError: If provider is unsupported or API key is missing.
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER is 'openai'")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
        )

    if provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError(
                "ANTHROPIC_API_KEY is required when LLM_PROVIDER is 'anthropic'"
            )
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.LLM_MODEL,
            api_key=settings.ANTHROPIC_API_KEY,
        )

    if provider == "deepseek":
        if not settings.DEEPSEEK_API_KEY:
            raise ValueError(
                "DEEPSEEK_API_KEY is required when LLM_PROVIDER is 'deepseek'"
            )
        from langchain_deepseek import ChatDeepSeek

        return ChatDeepSeek(
            model=settings.LLM_MODEL,
            api_key=settings.DEEPSEEK_API_KEY,
        )

    raise ValueError(
        f"Unsupported LLM_PROVIDER: '{provider}'. Supported: {_SUPPORTED_PROVIDERS}"
    )
