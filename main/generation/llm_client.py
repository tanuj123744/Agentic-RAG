import os

import ollama


class LLMError(RuntimeError):
    """Raised when the language model cannot produce an answer."""


class LLMClient:

    def __init__(self, model=None, host=None, temperature=0.2):

        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.temperature = temperature

        # Creating the client does not connect yet; the first request does.
        self.client = ollama.Client(host=self.host)

    def check_connection(self):
        """
        Cheap health check: is Ollama running and is our model downloaded?
        Returns (ok, message). Never raises.
        """

        try:
            response = self.client.list()
        except Exception:
            return False, (
                f"Cannot reach Ollama at {self.host}. "
                "Start it with 'ollama serve'."
            )

        available = [model.model for model in response.models]

        if self.model not in available and f"{self.model}:latest" not in available:
            return False, (
                f"Model '{self.model}' is not downloaded. "
                f"Run: ollama pull {self.model}"
            )

        return True, f"Connected to '{self.model}'."

    def generate(self, system_prompt, user_prompt):

        try:
            response = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                options={"temperature": self.temperature},
            )

        except ollama.ResponseError as error:
            # Ollama answered, but with an error (e.g. model not found).
            raise LLMError(f"Ollama returned an error: {error.error}") from error

        except Exception as error:
            # Ollama could not be reached at all (not running, wrong host).
            raise LLMError(
                f"Could not reach the language model at {self.host}. "
                "Is Ollama running?"
            ) from error

        answer = (response.message.content or "").strip()

        if not answer:
            raise LLMError("The language model returned an empty answer.")

        return answer