import os
import json
import logging
from dotenv import load_dotenv

# Optional SDKs
try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger('AIProvider')

class AIProvider:
    """Unified AI Client for Anthropic, OpenRouter, and Ollama."""
    
    def __init__(self):
        # Load environment variables
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        load_dotenv(os.path.join(BASE_DIR, '.env'))
        
        self.provider = os.getenv('AI_PROVIDER', 'openrouter').lower()
        self.model = os.getenv('AI_MODEL', 'google/gemini-2.0-flash-lite-001')
        self.api_key = None
        self.client = None
        
        self._setup_client()

    def _setup_client(self):
        """Initializes the appropriate client based on the provider."""
        if self.provider == 'anthropic':
            self.api_key = os.getenv('ANTHROPIC_API_KEY')
            if ANTHROPIC_AVAILABLE and self.api_key and "your_" not in self.api_key:
                self.client = Anthropic(api_key=self.api_key)
                logger.info(f"✅ Anthropic Client Initialized (Model: {self.model})")
            else:
                logger.warning("⚠️ Anthropic SDK not found or API key missing.")

        elif self.provider == 'openrouter':
            self.api_key = os.getenv('OPENROUTER_API_KEY')
            if OPENAI_AVAILABLE and self.api_key and "your_" not in self.api_key:
                self.client = OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=self.api_key,
                )
                logger.info(f"✅ OpenRouter Client Initialized (Model: {self.model})")
            else:
                logger.warning("⚠️ OpenAI SDK not found or OpenRouter API key missing.")

        elif self.provider == 'ollama':
            self.base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434/v1')
            if OPENAI_AVAILABLE:
                self.client = OpenAI(
                    base_url=self.base_url,
                    api_key="ollama", # placeholder for local
                )
                logger.info(f"✅ Ollama Client Initialized (Base: {self.base_url}, Model: {self.model})")
            else:
                logger.warning("⚠️ OpenAI SDK not found for Ollama.")

    def chat(self, prompt: str, system_prompt: str = "You are a helpful assistant.") -> str:
        """Sends a chat message and returns the response string."""
        if not self.client:
            return "Error: AI Client not initialized."

        try:
            if self.provider == 'anthropic':
                resp = self.client.messages.create(
                    model=self.model,
                    max_tokens=1000,
                    system=system_prompt,
                    messages=[{"role": "user", "content": prompt}]
                )
                return resp.content[0].text

            else:
                # OpenRouter / Ollama use OpenAI format
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    # OpenRouter specific headers can be added if needed via extra_headers
                )
                return resp.choices[0].message.content

        except Exception as e:
            logger.error(f"AI Call failed ({self.provider}): {e}")
            return f"Error: {e}"

if __name__ == "__main__":
    # Test script
    logging.basicConfig(level=logging.INFO)
    provider = AIProvider()
    print("-" * 50)
    print(f"Testing {provider.provider.upper()} Provider...")
    res = provider.chat("Explain prediction markets in one sentence.")
    print(f"Response: {res}")
    print("-" * 50)
