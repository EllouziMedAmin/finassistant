"""
Base Agent — Abstract base class for all finance agents.
Provides shared Gemini client, structured output, logging, and retry logic.
"""

import os
import json
import asyncio
import logging
import google.generativeai as genai
from abc import ABC, abstractmethod
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("finassistant")

# Configure once at module level
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


class BaseAgent(ABC):
    """Abstract base class for all finance assistant agents."""

    def __init__(self, name: str, role: str, expertise: str):
        self.name = name
        self.role = role
        self.expertise = expertise
        self.model = genai.GenerativeModel("gemini-3-flash-preview")
        self._last_report = None

    @abstractmethod
    async def analyze(self, ticker: str, context: dict = None) -> dict:
        """Run analysis for a given ticker. Must be implemented by each agent."""
        pass

    async def _ask_gemini(self, prompt: str, temperature: float = 0.3) -> str:
        """Send a prompt to Gemini and get a response with retry + backoff."""
        max_retries = 4
        for attempt in range(max_retries):
            try:
                response = await asyncio.to_thread(
                    self.model.generate_content,
                    prompt,
                    generation_config=genai.GenerationConfig(
                        temperature=temperature,
                        max_output_tokens=4096,
                    )
                )
                return response.text
            except Exception as e:
                err_str = str(e).lower()
                is_rate_limit = "rate" in err_str or "429" in err_str or "quota" in err_str or "too many" in err_str
                wait = (2 ** attempt) * (3 if is_rate_limit else 1)
                logger.warning(
                    f"[{self.name}] Gemini call failed (attempt {attempt + 1}/{max_retries}): {e}. "
                    f"Retrying in {wait}s..."
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait)
                else:
                    return f"[Agent {self.name} encountered an error: {str(e)[:200]}]"
        return ""

    async def _ask_gemini_json(self, prompt: str, temperature: float = 0.1) -> dict:
        """Send a prompt to Gemini and parse the JSON response."""
        json_prompt = (
            f"{prompt}\n\n"
            "IMPORTANT: Respond ONLY with valid JSON. No markdown, no code blocks, no extra text. "
            "Just the raw JSON object."
        )
        text = await self._ask_gemini(json_prompt, temperature)
        # Clean up potential markdown formatting
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.error(f"[{self.name}] Failed to parse JSON: {text[:200]}")
            return {"error": "Failed to parse agent response", "raw": text[:500]}

    async def _ask_gemini_with_search(self, prompt: str) -> str:
        """Send a prompt to Gemini requesting web-aware analysis.

        Note: Google Search grounding is not available with this library version,
        so we enhance the prompt to request current-knowledge analysis instead.
        """
        enhanced_prompt = (
            f"{prompt}\n\n"
            "Use your most recent training knowledge to provide up-to-date analysis. "
            "Include specific dates, figures, and recent events you are aware of. "
            "If you are uncertain about very recent data, clearly state the date range "
            "of your knowledge."
        )
        return await self._ask_gemini(enhanced_prompt, temperature=0.3)

    def get_agent_profile(self) -> dict:
        """Return agent's profile for debate context."""
        return {
            "name": self.name,
            "role": self.role,
            "expertise": self.expertise,
            "last_report": self._last_report
        }
