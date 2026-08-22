"""Gemini API client backed by LangChain (langchain-google-genai).

Falls back gracefully if the API key is missing or a call fails, so the
rest of the app keeps working with rule-based responses.
"""

import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_api_client = None
_api_key = None
_model_name = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")


def _get_api_key() -> Optional[str]:
    """Get Gemini API key from environment."""
    global _api_key
    if _api_key is None:
        _api_key = os.environ.get("GEMINI_API_KEY")
    return _api_key


def init_client() -> bool:
    """Initialize the LangChain Gemini chat model.

    Returns True if successful, False otherwise.
    """
    global _api_client

    api_key = _get_api_key()
    if not api_key:
        logger.warning("GEMINI_API_KEY not set. AI features will use fallback.")
        return False

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        _api_client = ChatGoogleGenerativeAI(
            model=_model_name,
            google_api_key=api_key,
            temperature=0.3,
        )
        logger.info(f"Gemini client initialized successfully (model={_model_name})")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Gemini client: {e}")
        _api_client = None
        return False


def _content_to_text(content) -> Optional[str]:
    """Extract plain text from a LangChain message content (str or parts list)."""
    if content is None:
        return None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(item.get("text", ""))
            else:
                text = getattr(item, "text", None)
                if text:
                    parts.append(text)
        return "".join(parts)
    return str(content)


def generate_text(prompt: str, max_retries: int = 2) -> Optional[str]:
    """Generate text using Gemini via LangChain with retries.

    Returns generated text or None if unavailable.
    """
    global _api_client
    if _api_client is None:
        if not init_client():
            return None

    for attempt in range(max_retries + 1):
        try:
            response = _api_client.invoke(prompt)
            text = _content_to_text(getattr(response, "content", None))
            if text and text.strip():
                return text.strip()
            return None
        except Exception as e:
            logger.warning(f"Gemini API attempt {attempt + 1} failed: {e}")
            if attempt < max_retries:
                _api_client = None
                init_client()

    logger.error("All Gemini API attempts failed")
    return None


def generate_json(prompt: str) -> Optional[dict]:
    """Generate JSON response from Gemini, with parsing and fallback."""
    response = generate_text(prompt)
    if response is None:
        return None

    try:
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()

        return json.loads(json_str)
    except (json.JSONDecodeError, IndexError) as e:
        logger.warning(f"Failed to parse Gemini JSON response: {e}")
        return None


def is_available() -> bool:
    """Check if Gemini API is configured and available."""
    return _get_api_key() is not None
