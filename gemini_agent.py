import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "Brak klucza API. Utwórz plik .env w katalogu projektu i dodaj linię: "
        "GEMINI_API_KEY=twoj_klucz"
    )

DEFAULT_MODEL = "gemini-2.5-flash-lite"
BUILTIN_FALLBACK_MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
]

MODES = {
    "full": "Pełna analiza QA",
    "code": "Analiza kodu",
    "risks": "Analiza ryzyka",
    "edge": "Testy brzegowe",
    "checklist": "Checklista regresji",
}


def _model_candidates() -> list[str]:
    primary = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    custom = os.getenv("GEMINI_FALLBACK_MODELS", "")
    fallbacks = (
        [model.strip() for model in custom.split(",") if model.strip()]
        if custom
        else BUILTIN_FALLBACK_MODELS
    )

    models: list[str] = []
    for model in [primary, *fallbacks]:
        if model not in models:
            models.append(model)
    return models


def _retry_delay_seconds(error: Exception) -> float | None:
    text = str(error)
    match = re.search(r"retry in (\d+(?:\.\d+)?)s", text, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None


def _format_api_error(error: Exception, model: str, tried_models: list[str]) -> str:
    message = str(error)
    is_quota = "429" in message or "RESOURCE_EXHAUSTED" in message
    no_free_tier = "limit: 0" in message

    if is_quota and no_free_tier:
        return (
            "## Limit API wyczerpany\n\n"
            f"Model **{model}** nie ma dostępnej darmowej kwoty na Twoim koncie.\n\n"
            "**Co zrobić:**\n"
            "1. W pliku `.env` ustaw `GEMINI_MODEL=gemini-2.5-flash-lite`.\n"
            "2. Sprawdź limity: [ai.dev/rate-limit](https://ai.dev/rate-limit)\n"
            "3. Poczekaj do resetu dziennego limitu albo włącz billing w Google AI Studio.\n\n"
            f"Próbowane modele: {', '.join(tried_models)}"
        )

    if is_quota:
        delay = _retry_delay_seconds(error)
        wait_hint = f" Spróbuj ponownie za ~{int(delay)} s." if delay else ""
        return (
            "## Limit zapytań przekroczony\n\n"
            "Wykorzystano bieżący limit API."
            f"{wait_hint}\n\n"
            f"Ostatni model: **{model}**"
        )

    return f"## Błąd API Gemini\n\n{message}"


class TestCaseAgent:
    def __init__(self):
        self.client = genai.Client(
            api_key=API_KEY,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(
                    attempts=3,
                    http_status_codes=[408, 429, 500, 502, 503, 504],
                )
            ),
        )
        self.models = _model_candidates()
        self.last_model_used = self.models[0]

    def _generate(self, prompt: str, system_instruction: str | None = None) -> str:
        config = (
            types.GenerateContentConfig(system_instruction=system_instruction)
            if system_instruction
            else None
        )

        tried_models: list[str] = []
        last_error: Exception | None = None
        fallback_notice = ""

        for model in self.models:
            tried_models.append(model)
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=config,
                )
                self.last_model_used = model
                if model != self.models[0]:
                    fallback_notice = (
                        f"> Model zapasowy: **{model}** "
                        f"( `{self.models[0]}` niedostępny w free tier )\n\n"
                    )
                return fallback_notice + (response.text or "")
            except genai_errors.APIError as error:
                last_error = error
                if error.code != 429:
                    return _format_api_error(error, model, tried_models)

                delay = _retry_delay_seconds(error)
                if delay and delay <= 60 and model == self.models[-1]:
                    time.sleep(delay + 1)
                    try:
                        response = self.client.models.generate_content(
                            model=model,
                            contents=prompt,
                            config=config,
                        )
                        self.last_model_used = model
                        return response.text or ""
                    except genai_errors.APIError as retry_error:
                        last_error = retry_error
                continue
            except Exception as error:
                return _format_api_error(error, model, tried_models)

        if last_error:
            return _format_api_error(last_error, tried_models[-1], tried_models)
        return "## Błąd API Gemini\n\nNie udało się wygenerować odpowiedzi."

    def run(self, user_input: str, mode: str = "full") -> str:
        handlers = {
            "full": self.generate_test_cases,
            "code": self.analyze_code_snippet,
            "risks": self.generate_risk_analysis,
            "edge": self.generate_edge_cases,
            "checklist": self.generate_regression_checklist,
        }
        handler = handlers.get(mode, self.generate_test_cases)
        return handler(user_input)

    def generate_test_cases(self, user_input: str) -> str:
        system_prompt = """
        Jestes Senior QA Automation Engineer.
        Analizuj kod lub opis funkcjonalnosci i generuj profesjonalne przypadki testowe.

        Zasady:
        - Odpowiadaj tylko po polsku.
        - Format Markdown: naglowki ##, listy, tabele.
        - Sekcja 1: **Analiza ryzyka** (3-5 punktow).
        - Sekcja 2: **Tabela przypadkow testowych** (min. 5). Kolumny:
          ID | Nazwa | Warunek wstepny | Kroki | Oczekiwany rezultat | Typ
        - Sekcja 3: **Proponowane usprawnienia**.
        """
        prompt = f"To nalezy przetestowac:\n{user_input}\n\nWygeneruj pelna analize QA."
        return self._generate(prompt, system_instruction=system_prompt)

    def analyze_code_snippet(self, code: str) -> str:
        system_prompt = """
        Jestes ekspertem statycznej analizy kodu i QA.
        Odpowiadaj po polsku w Markdown.
        Sekcje: **Bledy i antywzorce** | **Bezpieczenstwo** | **Testy lamace kod** (tabela) | **Refaktoryzacja**.
        """
        prompt = (
            "Przeanalizuj kod:\n\n"
            f"```\n{code}\n```\n\n"
            "Znajdz bledy, luki bezpieczenstwa i zaproponuj testy."
        )
        return self._generate(prompt, system_instruction=system_prompt)

    def generate_risk_analysis(self, user_input: str) -> str:
        system_prompt = """
        Jestes ekspertem QA. Odpowiadaj po polsku.
        Tylko analiza ryzyka: priorytety P1/P2/P3, scenariusze awarii, zaleznosci, rekomendacje.
        Bez tabeli testow.
        """
        prompt = f"Przeanalizuj ryzyka dla:\n{user_input}"
        return self._generate(prompt, system_instruction=system_prompt)

    def generate_edge_cases(self, user_input: str) -> str:
        system_prompt = """
        Jestes ekspertem testow brzegowych. Odpowiadaj po polsku.
        Wygeneruj tylko testy brzegowe i negatywne w tabeli Markdown.
        Kolumny: ID | Scenariusz | Dane wejsciowe | Oczekiwany rezultat | Priorytet.
        Minimum 8 przypadkow.
        """
        prompt = f"Znajdz wszystkie warunki brzegowe dla:\n{user_input}"
        return self._generate(prompt, system_instruction=system_prompt)

    def generate_regression_checklist(self, user_input: str) -> str:
        system_prompt = """
        Jestes QA lead. Odpowiadaj po polsku.
        Stworz checkliste regresji przed release: krotkie punkty do odhaczenia.
        Grupy: Smoke | Krytyczne sciezki | Integracje | UI/UX | Wydajnosc.
        Format: checkbox Markdown [ ] punkt.
        """
        prompt = f"Checklista regresji dla:\n{user_input}"
        return self._generate(prompt, system_instruction=system_prompt)
