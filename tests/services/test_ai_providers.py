import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.interfaces.ai_provider import BaseAIProvider, AIResponse
from app.services.ai_client import MockAIProvider, AnthropicAIProvider


def test_ai01_mock_ai_provider_response():

    # Arrange
    provider: BaseAIProvider = MockAIProvider(mock_output="Dit is een testanalyse.")

    # Act
    response: AIResponse = asyncio.run(provider.generate_response("Test prompt"))

    # Assert
    assert isinstance(response, AIResponse)
    assert response.status == "completed"
    assert response.output_text == "Dit is een testanalyse."
    assert response.model_version == "mock-ai"


def test_ai02_anthropic_provider_zonder_api_key_faalt_netjes():

    # Arrange
    provider: BaseAIProvider = AnthropicAIProvider(api_key="")

    # Act
    response: AIResponse = asyncio.run(provider.generate_response("Test prompt"))

    # Assert
    assert response.status == "failed"
    assert "Geen ANTHROPIC_API_KEY" in response.error_message


def test_ai03_lsp_providers_zijn_volledig_uitwisselbaar():

    # Arrange
    def voer_ai_taak_uit(provider: BaseAIProvider, prompt: str) -> AIResponse:
        return asyncio.run(provider.generate_response(prompt))

    # Act
    # Test 1: Roep aan met MockAIProvider
    mock_provider = MockAIProvider(mock_output="8D Analyse voltooid.")
    mock_response = voer_ai_taak_uit(mock_provider, "Prompt A")

    # Test 2: Roep aan met AnthropicAIProvider
    anthropic_provider = AnthropicAIProvider(api_key="")
    anthropic_response = voer_ai_taak_uit(anthropic_provider, "Prompt B")

    # Beide implementaties leveren hetzelfde AIResponse contract op (LSP)
    assert isinstance(mock_response, AIResponse)
    assert isinstance(anthropic_response, AIResponse)
    assert mock_response.status == "completed"
    assert anthropic_response.status == "failed"


def test_ai04_anthropic_provider_succesvolle_aanroep():

    # Arrange
    nep_content = MagicMock()
    nep_content.text = "8D oorzaakanalyse gegenereerd."

    nep_usage = MagicMock()
    nep_usage.input_tokens = 50
    nep_usage.output_tokens = 120

    nep_api_response = MagicMock()
    nep_api_response.content = [nep_content]
    nep_api_response.usage = nep_usage

    nep_client = MagicMock()
    nep_client.messages.create = AsyncMock(return_value=nep_api_response)

    provider = AnthropicAIProvider(api_key="test-key", model="claude-test")

    # Act
    with patch("app.services.ai_client.anthropic.AsyncAnthropic", return_value=nep_client):
        response = asyncio.run(provider.generate_response("Analyseer olielek"))

    # Assert
    assert response.status == "completed"
    assert response.output_text == "8D oorzaakanalyse gegenereerd."
    assert response.input_token_count == 50
    assert response.output_token_count == 120
    assert response.model_version == "claude-test"
    assert response.error_message is None


def test_ai05_anthropic_provider_api_fout_geeft_failed():

    # Arrange
    nep_client = MagicMock()
    nep_client.messages.create = AsyncMock(side_effect=RuntimeError("Rate limit exceeded"))

    provider = AnthropicAIProvider(api_key="test-key", model="claude-test")

    # Act
    with patch("app.services.ai_client.anthropic.AsyncAnthropic", return_value=nep_client):
        response = asyncio.run(provider.generate_response("Analyseer olielek"))

    # Assert
    assert response.status == "failed"
    assert response.output_text is None
    assert "Anthropic API Error" in response.error_message
    assert "Rate limit exceeded" in response.error_message


def test_ai06_generate_ai_response_geeft_dict_terug():

    # Arrange
    mock_provider = MockAIProvider(mock_output="Dict resultaat")
    anthropic_provider = AnthropicAIProvider(api_key="")

    # Act
    mock_dict = asyncio.run(mock_provider.generate_ai_response("Prompt A"))
    anthropic_dict = asyncio.run(anthropic_provider.generate_ai_response("Prompt B"))

    # Assert
    assert isinstance(mock_dict, dict)
    assert mock_dict["status"] == "completed"
    assert mock_dict["output_text"] == "Dict resultaat"

    assert isinstance(anthropic_dict, dict)
    assert anthropic_dict["status"] == "failed"
