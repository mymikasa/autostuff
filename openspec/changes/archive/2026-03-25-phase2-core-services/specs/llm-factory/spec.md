## ADDED Requirements

### Requirement: Create LLM instance from configuration
The system SHALL provide a factory function that returns a LangChain `BaseChatModel` instance based on the configured `LLM_PROVIDER` and `LLM_MODEL` settings.

#### Scenario: Create OpenAI chat model
- **WHEN** `get_llm()` is called with `LLM_PROVIDER="openai"`
- **THEN** the factory returns a `ChatOpenAI` instance configured with `OPENAI_API_KEY` and `LLM_MODEL`

#### Scenario: Create Anthropic chat model
- **WHEN** `get_llm()` is called with `LLM_PROVIDER="anthropic"`
- **THEN** the factory returns a `ChatAnthropic` instance configured with `ANTHROPIC_API_KEY` and `LLM_MODEL`

#### Scenario: Unsupported provider
- **WHEN** `get_llm()` is called with an unsupported `LLM_PROVIDER` value
- **THEN** the factory raises a `ValueError` listing supported providers

#### Scenario: Missing API key
- **WHEN** the API key for the configured provider is empty
- **THEN** the factory raises a `ValueError` with a message indicating which key is missing
