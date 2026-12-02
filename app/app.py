"""Olist | Operação diária — Gradio compatível com ZeroGPU e CPU."""
import gradio as gr

try:
    import spaces
    gpu = spaces.GPU(duration=10)
except ImportError:
    # Execução local ou num Space CPU sem o módulo spaces.
    def gpu(func):
        return func

from operacao import (DATES, META, COMBINADA, MIN_ROUTE_HISTORY, STRATEGY_CHOICES,
                      daily_queue, detail_html, view, toggle_tracking)

CSS = """
.gradio-container {max-width:1450px!important;margin:auto;font-family:system-ui,sans-serif;}
#ops-hero {padding:27px 30px;background:#142b51;color:white;border-radius:14px;margin-bottom:8px;}
#ops-hero h1 {font-size:31px;color:white;margin:5px 0;letter-spacing:-.6px;}
#ops-hero p {color:#c9daf5;margin:0;font-size:15px;}
.overline {font-size:11px;font-weight:750;letter-spacing:.13em;color:#7289ac;text-transform:uppercase;}
#ops-hero .overline {color:#a8c1eb;}
.ops-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:8px 0 12px;}
.ops-kpi {background:#fff;border:1px solid #dbe4ef;border-radius:12px;padding:16px;color:#16263b;}
.ops-kpi span,.ops-kpi small {display:block;color:#61738a;font-size:13px;}
.ops-kpi strong {display:block;font-size:32px;letter-spacing:-1.1px;line-height:1.28;}
.ops-kpi.risk strong {color:#b63442}.ops-kpi.accent {border-top:3px solid #2457ce;}
.order-detail {background:#fff;color:#16263b;border:1px solid #dbe4ef;padding:19px;border-radius:12px;}
.detail-top {display:flex;align-items:flex-start;justify-content:space-between;gap:8px;}
.order-id {font-family:monospace;font-size:13px;font-weight:700;overflow-wrap:anywhere;margin-top:4px;}
.risk-chip {display:inline-block;padding:4px 9px;border-radius:14px;font-size:12px;font-weight:700;}
.risk-chip.risk-high {background:#fce8eb;color:#9a2934;}
.risk-chip.risk-mid {background:#fff0d4;color:#8a5600;}
.risk-chip.risk-low {background:#dcf4e9;color:#176b50;}
.score-box {background:#f2f6ff;border-radius:10px;padding:13px;margin:14px 0;color:#214577;}
.score-box span {font-size:13px;color:#516887}.score-box strong {display:block;font-size:38px;letter-spacing:-1px;line-height:1.3;}
.score-box strong small {font-size:15px;color:#657b9a;font-weight:400;}
.score-track {height:8px;background:#dbe5f4;border-radius:8px;overflow:hidden;margin:6px 0 10px;}
.score-track div {height:100%;border-radius:8px}.score-track .risk-high {background:#d34856}.score-track .risk-mid {background:#db9425}.score-track .risk-low {background:#24a578}
.detail-grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:12px 0 14px;}
.detail-grid span {display:block;color:#61738a;font-size:12px;}.detail-grid b {display:block;font-size:14px;overflow-wrap:anywhere;}
.weak-note {font-size:12px;color:#61738a;margin-bottom:12px;}
.recommend,.notice {padding:12px 14px;background:#edf4ff;color:#23456f;border:1px solid #cfdef7;border-radius:9px;}
.recommend p {margin:4px 0}
.observed {margin-top:12px;padding:10px;background:#eaf4ed;color:#24573b;border-radius:9px;}
#queue-panel {min-width:0} #queue-table {font-size:13px;}
@media(max-width:780px){.ops-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ops-kpi{padding:11px}.detail-grid{grid-template-columns:1fr}}
"""

def metodo_texto():
    rows = f"{META['rows']:,}".replace(",", ".")
    training = f"{META['training_rows']:,}".replace(",", ".")
    return (
        f"**Dados:** {rows} encomendas de teste (julho–agosto de 2018), com scores do modelo retreinado em "
        f"{training} encomendas antes do teste. Origem: secção 8.5 do notebook 02_modelos.ipynb.\n\n"
        f"**Regra + modelo (recomendada):** cada encomenda tem um lugar na lista da regra (folga mais apertada "
        f"primeiro) e um lugar na lista do modelo (maior score primeiro), ambas com todas as encomendas do dia. "
        f"Conta o lugar da regra se a rota tiver {MIN_ROUTE_HISTORY} ou mais entregas anteriores; senão, o do modelo. "
        "Em empate, decide o score do modelo.\n\n"
        "**Regra de negócio:** menor folga entre o prazo prometido e o tempo típico da rota; as rotas sem histórico "
        "usam a mediana da folga do retreino. **Modelo:** HistGradientBoostingClassifier com pesos balanceados. "
        "**Acaso:** ordenação pseudoaleatória fixa. A regra e o modelo são aplicados tal como avaliados no notebook.\n\n"
        "**Score (0–100):** ordena o risco, mas não é uma probabilidade de atraso calibrada. "
        f"**Folga com asterisco:** calculada com menos de {MIN_ROUTE_HISTORY} entregas anteriores na rota, pouco fiável.\n\n"
        "**Faixas do score:** baixo (<40), intermédio (40–<70) e elevado (≥70) são referências visuais, não limiares validados nem critérios de seleção. A prioridade depende da estratégia e da capacidade.\n\n"
        "**Rota principal:** vendedor com a folga mais apertada, não todos os vendedores. "
        "Sugestões de ação são heurísticas ilustrativas, não explicações SHAP.\n\n"
        "**Limitações:** " + " ".join(META["limitations"]) + " A revelação é pedagógica; os targets existem no CSV. "
        "Não há inferência nem treino adicional. Não é um sistema de produção.\n\n"
        "Fonte: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)."
    )


def mark_button(order_id, tracked, enabled=True):
    marked = order_id in (tracked or [])
    return gr.Button(value="Retirar do acompanhamento" if marked else "Marcar para acompanhamento",
                     variant="secondary" if marked else "primary", interactive=bool(order_id) and enabled)


def format_ui(result, tracked, revealed):
    kpis, table, choices, order_id, detail, hist, comparison, chart, download = result
    return (kpis, table, gr.Dropdown(choices=choices, value=order_id, interactive=bool(choices)),
            detail, mark_button(order_id, tracked), hist, comparison, chart, download, revealed)


@gpu
def generate_view(day, capacity, strategy, tracked, selected, revealed):
    """Calcula a vista do ranking; só devolve dados serializáveis."""
    return view(day, capacity, strategy, tracked, selected, revealed)


def render_ui(day, capacity, strategy, tracked, selected, revealed):
    return format_ui(generate_view(day, capacity, strategy, tracked, selected, revealed), tracked, revealed)


def refresh(day, capacity, strategy, tracked, selected, revealed):
    return render_ui(day, capacity, strategy, tracked, selected, False)


def reveal_results(day, capacity, strategy, tracked, selected, revealed):
    return render_ui(day, capacity, strategy, tracked, selected, not revealed)


def select_order(day, capacity, strategy, tracked, revealed, order_id):
    queue = daily_queue(day, capacity, strategy, tracked)
    exists = bool(order_id) and queue.order_id.eq(order_id).any()
    return detail_html(queue, order_id, revealed), mark_button(order_id, tracked, exists)


def select_row(day, capacity, strategy, tracked, revealed, evt: gr.SelectData):
    row = evt.row_value or []
    order_id = str(row[1]) if len(row) > 1 else None
    queue = daily_queue(day, capacity, strategy, tracked)
    if not order_id or not queue.order_id.eq(order_id).any():
        return gr.skip(), gr.skip(), gr.skip()
    detail, button = select_order(day, capacity, strategy, tracked, revealed, order_id)
    return order_id, detail, button


def mark(day, capacity, strategy, tracked, selected, revealed):
    tracked = toggle_tracking(day, selected, tracked)
    return (*render_ui(day, capacity, strategy, tracked, selected, revealed), tracked)


with gr.Blocks(title="Olist | Operação diária", delete_cache=(3600, 3600)) as demo:
    tracked = gr.State([])
    revealed = gr.State(False)
    gr.HTML('''<div id="ops-hero"><div class="overline">OLIST · MARKETPLACE OPERATIONS</div>
    <h1>Lista de prioridades</h1></div>''')
    gr.Markdown(f"**Demonstração histórica · {META['rows']:,} encomendas reais · {META['days']} dias.** ".replace(",", ".")
                + "Scores pré-calculados com informação disponível na aprovação.")
    with gr.Row():
        day = gr.Dropdown(choices=DATES, value=DATES[0], label="Dia da aprovação", scale=2)
        strategy = gr.Dropdown(choices=STRATEGY_CHOICES, value=COMBINADA, label="Estratégia de priorização", scale=2)
        capacity = gr.Slider(1, 50, step=1, value=20, label="Capacidade diária da equipa", scale=2)
    kpis = gr.HTML()
    with gr.Row(equal_height=False):
        with gr.Column(scale=7, min_width=460, elem_id="queue-panel"):
            gr.Markdown("## Encomendas ordenadas")
            table = gr.Dataframe(label="Ranking do dia · clique numa linha para ver a encomenda",
                                 interactive=False, wrap=True, max_height=760, elem_id="queue-table",
                                 column_widths=["15%", "36%", "14%", "13%", "22%"])
            gr.Markdown(f"\\* Rota com menos de {MIN_ROUTE_HISTORY} entregas anteriores: a folga é pouco fiável "
                        "e a prioridade vem do modelo. O score não é uma probabilidade calibrada.")
            download = gr.File(label="Descarregar lista prioritária (CSV)", interactive=False)
        with gr.Column(scale=4, min_width=320):
            gr.Markdown("## Análise individual")
            order_choice = gr.Dropdown(label="Encomenda selecionada", choices=[], interactive=True)
            detail = gr.HTML()
            mark_btn = gr.Button("Marcar para acompanhamento", variant="primary", interactive=False)
            gr.Markdown("As marcações são uma simulação operacional, mantida apenas durante a sessão.")
    with gr.Accordion("Comparar estratégias no mesmo dia", open=True):
        gr.Markdown("### Resultados históricos\nA comparação retrospetiva utiliza o mesmo lote completo e capacidade. "
                    "Os resultados observados não entram no ranking.")
        reveal_button = gr.Button("Revelar / ocultar resultados históricos", variant="secondary")
        hist = gr.HTML()
        with gr.Row():
            comparison = gr.Dataframe(label="Desempenho das estratégias", interactive=False, wrap=True)
            chart = gr.Plot(label="Atrasos identificados")
    with gr.Accordion("Método, origem dos dados e limitações", open=False):
        gr.Markdown(metodo_texto())

    inputs = [day, capacity, strategy, tracked, order_choice, revealed]
    outputs = [kpis, table, order_choice, detail, mark_btn, hist, comparison, chart, download, revealed]
    options = dict(inputs=inputs, outputs=outputs, concurrency_id="operacao", concurrency_limit=1)
    demo.load(refresh, **options)
    for control in [day, capacity, strategy]:
        control.change(refresh, **options)
    reveal_button.click(reveal_results, **options)
    mark_btn.click(mark, inputs=inputs, outputs=[*outputs, tracked], concurrency_id="operacao", concurrency_limit=1)
    select_inputs = [day, capacity, strategy, tracked, revealed]
    order_choice.input(select_order, inputs=[*select_inputs, order_choice], outputs=[detail, mark_btn],
                       concurrency_id="operacao", concurrency_limit=1)
    table.select(select_row, inputs=select_inputs, outputs=[order_choice, detail, mark_btn],
                 concurrency_id="operacao", concurrency_limit=1)

if __name__ == "__main__":
    demo.queue().launch(theme=gr.themes.Soft(primary_hue="blue", neutral_hue="slate"), css=CSS)
