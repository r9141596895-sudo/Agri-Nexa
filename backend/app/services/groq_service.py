import logging
from typing import List, Dict, Any, Optional
import httpx
from groq import Groq, APIError, AuthenticationError, RateLimitError, APIConnectionError
from backend.app.core.config import settings

logger = logging.getLogger("krishi_mitra.groq")

class GroqService:
    """
    Dedicated Groq LLM integration service for FarmBridge AI.
    Provides structured, robust, and safe communication with Groq API.
    """

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL or "llama-3.3-70b-versatile"
        self.base_url = settings.GROQ_BASE_URL
        self.timeout = settings.GROQ_REQUEST_TIMEOUT
        self._client: Optional[Groq] = None

        if self.api_key and self.api_key.strip():
            try:
                self._client = Groq(
                    api_key=self.api_key.strip(),
                    base_url=self.base_url,
                    timeout=self.timeout
                )
                logger.info("Groq client initialized successfully with model: %s", self.model)
            except Exception as e:
                logger.error("Failed to initialize Groq client: %s", str(e))
                self._client = None
        else:
            logger.warning(
                "WARNING: GROQ_API_KEY is not configured. FarmBridge AI will operate in rule-based and fallback mode. "
                "Set GROQ_API_KEY in .env to enable full AI conversational intelligence."
            )

    def is_configured(self) -> bool:
        """Returns True if a valid Groq API key is present."""
        return bool(self.api_key and self.api_key.strip() and self._client is not None)

    def generate_chat_completion(
        self,
        messages: List[Dict[str, str]],
        system_instruction: Optional[str] = None,
        temperature: float = 0.4,
        max_tokens: int = 1500,
        response_format: Optional[Dict[str, str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Sends a chat completion request to the Groq API.
        Guarantees safe error handling, no secret leakage, and structured diagnostics.
        """
        if not self.is_configured():
            return {
                "success": False,
                "error_type": "MISSING_API_KEY",
                "message": (
                    "Groq API key is not configured on the backend server. "
                    "Please configure GROQ_API_KEY in the .env file to enable live AI responses. "
                    "(ಹಿನ್ನೆಲೆ ಸರ್ವರ್‌ನಲ್ಲಿ Groq API ಕೀಲಿಯನ್ನು ಕಾನ್ಫಿಗರ್ ಮಾಡಲಾಗಿಲ್ಲ)."
                ),
                "content": None,
                "provider": "groq",
                "model": self.model,
            }

        prepared_messages: List[Dict[str, str]] = []
        if system_instruction:
            prepared_messages.append({"role": "system", "content": system_instruction})

        for msg in messages:
            if msg.get("role") and msg.get("content"):
                prepared_messages.append({
                    "role": msg["role"],
                    "content": str(msg["content"])
                })

        try:
            kwargs: Dict[str, Any] = {
                "model": self.model,
                "messages": prepared_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            if response_format:
                kwargs["response_format"] = response_format

            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            assert self._client is not None
            response = self._client.chat.completions.create(**kwargs)

            choice = response.choices[0]
            content = choice.message.content or ""
            tool_calls = getattr(choice.message, "tool_calls", None)

            return {
                "success": True,
                "content": content,
                "tool_calls": tool_calls,
                "finish_reason": choice.finish_reason,
                "model_used": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                },
                "provider": "groq",
            }

        except AuthenticationError as e:
            logger.error("Groq Authentication Failure: Invalid or expired API key.")
            return {
                "success": False,
                "error_type": "AUTHENTICATION_ERROR",
                "message": "Authentication failed with Groq API. Please verify that GROQ_API_KEY in .env is valid.",
                "content": None,
                "provider": "groq",
            }

        except RateLimitError as e:
            logger.warning("Groq Rate Limit Exceeded: Please slow down requests.")
            return {
                "success": False,
                "error_type": "RATE_LIMIT_ERROR",
                "message": "Groq rate limit reached. Please wait a few seconds and try again.",
                "content": None,
                "provider": "groq",
            }

        except APIConnectionError as e:
            logger.error("Groq Connection Error: Network timeout or unable to reach endpoint.")
            return {
                "success": False,
                "error_type": "CONNECTION_ERROR",
                "message": "Unable to connect to Groq API. Please check your internet connectivity.",
                "content": None,
                "provider": "groq",
            }

        except APIError as e:
            logger.error("Groq API Error: status_code=%s, message=%s", getattr(e, 'status_code', None), getattr(e, 'message', str(e)))
            return {
                "success": False,
                "error_type": "API_ERROR",
                "message": "An error occurred while communicating with the AI service. Please try again shortly.",
                "content": None,
                "provider": "groq",
            }

        except Exception as e:
            logger.exception("Unexpected error in Groq service: %s", type(e).__name__)
            return {
                "success": False,
                "error_type": "UNEXPECTED_ERROR",
                "message": "A temporary system error occurred while generating the response.",
                "content": None,
                "provider": "groq",
            }

groq_service = GroqService()
