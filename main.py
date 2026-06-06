import gradio as gr
from gemini_agent import TestCaseAgent

agent = TestCaseAgent()

CUSTOM_CSS = """
.gradio-container {
    max-width: 820px !important;
    margin: 0 auto !important;
    padding: 2rem 1.25rem 3rem !important;
}

.app-header {
    text-align: center;
    margin-bottom: 2rem;
}

.app-header h1 {
    font-size: 1.75rem;
    font-weight: 600;
    letter-spacing: -0.03em;
    color: #4338ca;
    margin: 0 0 0.5rem;
}

.app-header p {
    font-size: 0.95rem;
    color: #737373;
    margin: 0;
    line-height: 1.5;
}

.input-panel textarea {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
    font-size: 0.875rem !important;
    line-height: 1.6 !important;
}

.output-panel {
    min-height: 200px;
    border: 1px solid #e5e5e5;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    background: #fafafa;
}

.output-panel, .output-panel * {
    color: #0f172a !important;
}

.output-panel:empty::before {
    content: "Wynik pojawi się tutaj…";
    color: #a3a3a3;
    font-size: 0.9rem;
}

.examples-row button {
    font-size: 0.8rem !important;
    padding: 0.35rem 0.75rem !important;
    border-radius: 999px !important;
}

footer {
    display: none !important;
}
"""

EXAMPLES = [
    [
        "Formularz logowania: pola Email i Haslo. Przycisk Submit. Email musi zawierać @. Haslo minimum 6 znakow. Przy bledzie pokaz 'Nieprawidlowe dane'."
    ],
    [
        "Rabat 10% dla nowych uzytkownikow, 20% dla stalych (powyzej 5 zakupow). Przy kwocie zamowienia > 1000 dodatkowy rabat 5%."
    ],
    [
        "Funkcja safe_divide(a,b). Należy zwrocic 'Blad' gdy b=0, w przeciwnym razie a/b."
    ],
]


def generate_test_cases_wrapper(user_text):
    if not user_text or user_text.strip() == "":
        return "Proszę wpisać opis funkcjonalności lub wkleić kod."
    return agent.generate_test_cases(user_text)


def clear_form():
    return "", ""


theme = (
    gr.themes.Base(
        primary_hue=gr.themes.colors.neutral,
        secondary_hue=gr.themes.colors.neutral,
        font=gr.themes.GoogleFont("Inter"),
        font_mono=gr.themes.GoogleFont("JetBrains Mono"),
    )
    .set(
        body_background_fill="#f5f5f5",
        block_background_fill="#ffffff",
        block_border_width="1px",
        block_border_color="#e5e5e5",
        block_radius="12px",
        block_padding="1rem",
        button_primary_background_fill="#171717",
        button_primary_background_fill_hover="#404040",
        button_primary_text_color="#ffffff",
        button_secondary_background_fill="#ffffff",
        button_secondary_background_fill_hover="#f5f5f5",
        button_secondary_text_color="#525252",
        button_secondary_border_color="#e5e5e5",
        input_background_fill="#ffffff",
        input_border_color="#e5e5e5",
        input_border_color_focus="#a3a3a3",
        shadow_drop="0 1px 2px rgba(0,0,0,0.04)",
    )
)

with gr.Blocks(title="QA Test Generator", theme=theme, css=CUSTOM_CSS) as demo:
    gr.HTML(
        """
        <div class="app-header">
            <h1>Generator przypadków testowych</h1>
            <p>Wklej kod lub opisz funkcjonalność — AI wygeneruje testy, ryzyka i poprawki.</p>
        </div>
        """
    )

    user_input = gr.Textbox(
        label="Kod lub opis",
        placeholder="Opisz funkcjonalność albo wklej fragment kodu…",
        lines=10,
        elem_classes=["input-panel"],
    )

    with gr.Row():
        generate_btn = gr.Button("Generuj", variant="primary", scale=3)
        clear_btn = gr.Button("Wyczyść", variant="secondary", scale=1)

    gr.Examples(
        examples=EXAMPLES,
        inputs=user_input,
        label="Przykłady",
    )

    output = gr.Markdown(elem_classes=["output-panel"])

    generate_btn.click(
        fn=generate_test_cases_wrapper,
        inputs=user_input,
        outputs=output,
        show_progress="full",
    )
    clear_btn.click(fn=clear_form, outputs=[user_input, output])

if __name__ == "__main__":
    demo.launch()
