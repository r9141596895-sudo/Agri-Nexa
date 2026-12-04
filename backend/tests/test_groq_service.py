import pytest
from unittest.mock import MagicMock, patch
from backend.app.services.groq_service import GroqService

def test_groq_service_unconfigured_behavior():
    with patch("backend.app.core.config.settings.GROQ_API_KEY", None):
        service = GroqService()
        assert not service.is_configured()

        result = service.generate_chat_completion(
            messages=[{"role": "user", "content": "ಹಲೋ"}]
        )
        assert result["success"] is False
        assert result["error_type"] == "MISSING_API_KEY"
        assert "GROQ_API_KEY" in result["message"]

def test_groq_service_mocked_completion():
    with patch("backend.app.core.config.settings.GROQ_API_KEY", "gsk_test_mock_key_12345"):
        service = GroqService()
        assert service.is_configured()

        mock_choice = MagicMock()
        mock_choice.message.content = "ನಿಮ್ಮ ಮಣ್ಣಿಗೆ ರಾಗಿ ಬೆಳೆ ಸೂಕ್ತವಾಗಿದೆ."
        mock_choice.finish_reason = "stop"

        mock_resp = MagicMock()
        mock_resp.choices = [mock_choice]
        mock_resp.model = "llama-3.3-70b-versatile"
        mock_resp.usage.prompt_tokens = 25
        mock_resp.usage.completion_tokens = 30
        mock_resp.usage.total_tokens = 55

        service._client.chat.completions.create = MagicMock(return_value=mock_resp)

        res = service.generate_chat_completion(
            messages=[{"role": "user", "content": "ಯಾವ ಬೆಳೆ ಬೆಳೆಯಬಹುದು?"}],
            system_instruction="ಕೃಷಿ ಸಲಹೆಗಾರರಾಗಿ ಉತ್ತರಿಸಿ."
        )

        assert res["success"] is True
        assert "ರಾಗಿ" in res["content"]
        assert res["provider"] == "groq"
        assert res["usage"]["total_tokens"] == 55
