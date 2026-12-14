"""AI providers. The rest of the app only calls .generate(system, history, user_msg)."""


class LLMError(Exception):
    pass


class GeminiLLM:
    def __init__(self, api_key: str, model: str):
        from google import genai
        from google.genai import types
        self._types = types
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def generate(self, system: str, history, user_msg: str) -> str:
        t = self._types
        contents = [
            t.Content(role="user" if role == "user" else "model", parts=[t.Part(text=text)])
            for role, text in history
        ]
        contents.append(t.Content(role="user", parts=[t.Part(text=user_msg)]))
        try:
            resp = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=t.GenerateContentConfig(system_instruction=system, temperature=0.6),
            )
        except Exception as e:  # network, quota, permission (403) etc.
            raise LLMError(str(e)) from e
        text = (resp.text or "").strip()
        if not text:
            raise LLMError("empty response from model")
        return text


class OpenAICompatLLM:
    """Works with any provider that offers an OpenAI-style /chat/completions API:
    Groq, OpenRouter, Cerebras, Mistral, etc. Uses plain httpx, no extra SDK."""

    def __init__(self, name: str, base_url: str, api_key: str, model: str, timeout: float = 60.0):
        self.name, self.base_url, self.api_key, self.model, self.timeout = name, base_url.rstrip("/"), api_key, model, timeout

    def generate(self, system: str, history, user_msg: str) -> str:
        import httpx
        messages = [{"role": "system", "content": system}]
        messages += [{"role": "user" if r == "user" else "assistant", "content": c} for r, c in history]
        messages.append({"role": "user", "content": user_msg})
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages, "temperature": 0.5},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                raise LLMError(f"{self.name} HTTP {resp.status_code}: {resp.text[:300]}")
            text = (resp.json()["choices"][0]["message"].get("content") or "").strip()
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(f"{self.name}: {e}") from e
        if not text:
            raise LLMError(f"{self.name}: empty response")
        return text


class FallbackLLM:
    """Tries each provider in order. If one is rate-limited or down, the next one answers."""

    def __init__(self, providers):
        self.providers = providers

    def generate(self, system, history, user_msg):
        errors = []
        for p in self.providers:
            try:
                return p.generate(system, history, user_msg)
            except LLMError as e:
                print("Provider failed, trying next:", e)
                errors.append(str(e))
        raise LLMError(" | ".join(errors))


class MockLLM:
    """Offline stand-in so you can test the whole bot with no API key."""

    def generate(self, system: str, history, user_msg: str) -> str:
        hindi = "LANGUAGE: Hindi" in system
        if "ONE small task" in system:
            return ("अगले 20 मिनट में अपनी पसंद के 3 कामों की सूची बनाइए और एक लाइन में लिखिए कि वे आपको क्यों पसंद हैं।"
                    if hindi else
                    "Spend 20 minutes writing 3 things you enjoy doing and one line on why you like each.")
        if "Update the student memory summary" in system:
            return "Memory (mock): " + user_msg[:160]
        if hindi:
            return "यह एक टेस्ट जवाब है। असली AI चालू करने के लिए GEMINI_API_KEY डालिए। आपको किस विषय में सबसे ज़्यादा मज़ा आता है?"
        return "This is a test reply (mock AI). Add GEMINI_API_KEY to use the real AI. Which subject do you enjoy most?"


def make_llm(settings):
    """Builds the provider chain. The provider named in LLM_PROVIDER goes first; any other
    provider that has a key is added as a backup. With no keys at all, the mock AI is used."""
    built = {}
    if settings.groq_api_key:
        built["groq"] = OpenAICompatLLM("groq", "https://api.groq.com/openai/v1", settings.groq_api_key, settings.groq_model)
    if settings.openrouter_api_key:
        built["openrouter"] = OpenAICompatLLM("openrouter", "https://openrouter.ai/api/v1",
                                              settings.openrouter_api_key, settings.openrouter_model)
    if settings.gemini_api_key:
        built["gemini"] = GeminiLLM(settings.gemini_api_key, settings.gemini_model)
    if settings.llm_provider == "mock" or not built:
        return MockLLM()
    order = [settings.llm_provider] + [k for k in ("groq", "openrouter", "gemini") if k != settings.llm_provider]
    chain = [built[k] for k in order if k in built]
    return chain[0] if len(chain) == 1 else FallbackLLM(chain)
