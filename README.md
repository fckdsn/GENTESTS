# Generator przypadków testowych

Asystent AI dla QA: generuje przypadki testowe, analizuje kod, wykrywa ryzyka i tworzy checklisty regresji.

## Szybki start

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Utwórz plik `.env`:

```env
GEMINI_API_KEY=twoj_klucz
GEMINI_MODEL=gemini-2.5-flash-lite
```

Klucz API: [Google AI Studio](https://aistudio.google.com/apikey)

Uruchomienie:

```bash
python main.py
```

Otwórz w przeglądarce adres z terminala (zwykle `http://127.0.0.1:7860`).

## Tryby analizy

| Tryb | Opis |
|------|------|
| Pełna analiza QA | Ryzyka + tabela testów + rekomendacje |
| Analiza kodu | Błędy, bezpieczeństwo, testy, refaktoryzacja |
| Analiza ryzyka | Priorytety P1/P2/P3, scenariusze awarii |
| Testy brzegowe | Testy graniczne i negatywne |
| Checklista regresji | Lista kontrolna przed release |

## Funkcje interfejsu

- Wybór trybu analizy
- Gotowe przykłady (wstawiają tekst i tryb)
- Kopiowanie wyniku do schowka
- Pobieranie raportu jako `.md`
- Automatyczne przełączanie modelu przy błędzie limitu API

## Struktura projektu

```
main.py          — interfejs (Gradio)
gemini_agent.py  — logika i zapytania do Gemini API
.env             — klucz API (nie commituj!)
```

## Limity API

Darmowy plan ma ograniczoną liczbę zapytań. Przy błędzie 429:

1. Ustaw `GEMINI_MODEL=gemini-2.5-flash-lite` w `.env`
2. Sprawdź limit: [ai.dev/rate-limit](https://ai.dev/rate-limit)
3. Poczekaj na reset limitu lub włącz billing w Google AI Studio
