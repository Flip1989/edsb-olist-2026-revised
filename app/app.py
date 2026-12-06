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
.gradio-container {max-width:1450px!important;margin:auto;font-family:system-ui,sans-serif;
  --button-primary-background-fill:#0B5D34;--button-primary-background-fill-hover:#228553;
  --button-primary-text-color:#ffffff;--color-accent:#0B5D34;--slider-color:#0B5D34;
  --block-title-background-fill:#F1F4F1;--block-title-text-color:#1A1A1A;
  --block-label-background-fill:#F1F4F1;--block-label-text-color:#5F6B63;--link-text-color:#0B5D34;}
#ops-hero {padding:27px 30px;background:#0B5D34;color:white;border-radius:14px;margin-bottom:8px;}
#ops-hero h1 {font-size:31px;color:white;margin:5px 0;letter-spacing:-.6px;}
#ops-hero p {color:#BFD9C8;margin:0;font-size:15px;}
.overline {font-size:11px;font-weight:750;letter-spacing:.13em;color:#5F6B63;text-transform:uppercase;}
#ops-hero .overline {color:#FFE27A;}
.ops-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:8px 0 12px;}
.ops-kpi {background:#fff;border:1px solid #D9DED9;border-radius:12px;padding:16px;color:#1A1A1A;}
.ops-kpi span,.ops-kpi small {display:block;color:#5F6B63;font-size:13px;}
.ops-kpi strong {display:block;font-size:32px;letter-spacing:-1.1px;line-height:1.28;}
.ops-kpi.risk strong {color:#D32F2F}.ops-kpi.accent {border-top:3px solid #FFD23F;}
.order-detail {background:#fff;color:#1A1A1A;border:1px solid #D9DED9;padding:19px;border-radius:12px;}
.detail-top {display:flex;align-items:flex-start;justify-content:space-between;gap:8px;}
.order-id {font-family:monospace;font-size:12.5px;font-weight:700;white-space:nowrap;margin-top:4px;}
.risk-chip {display:inline-block;padding:4px 9px;border-radius:14px;font-size:12px;font-weight:700;}
.risk-chip.risk-high {background:#FCE9E9;color:#A12323;}
.risk-chip.risk-mid {background:#FFF4CC;color:#6B4F00;}
.risk-chip.risk-low {background:#E7F0EA;color:#0B5D34;}
.score-box {background:#F1F4F1;border-radius:10px;padding:13px;margin:14px 0;color:#1A1A1A;}
.score-box span {font-size:13px;color:#5F6B63}.score-box strong {display:block;font-size:38px;letter-spacing:-1px;line-height:1.3;}
.score-box strong small {font-size:15px;color:#5F6B63;font-weight:400;}
.score-track {height:8px;background:#D9DED9;border-radius:8px;overflow:hidden;margin:6px 0 10px;}
.score-track div {height:100%;border-radius:8px}.score-track .risk-high {background:#D32F2F}.score-track .risk-mid {background:#FFD23F}.score-track .risk-low {background:#3FA34D}
.detail-grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:12px 0 14px;}
.detail-grid span {display:block;color:#5F6B63;font-size:12px;}.detail-grid b {display:block;font-size:14px;overflow-wrap:anywhere;}
.weak-note {font-size:12px;color:#5F6B63;margin-bottom:12px;}
.notice {padding:12px 14px;background:#EEF3EF;color:#1A1A1A;border:1px solid #D9DED9;border-left:4px solid #002776;border-radius:0;}
#queue-panel {min-width:0} #queue-table {font-size:13px;}
#queue-table td:nth-child(2), #queue-table td:nth-child(2) * {white-space:nowrap!important;font-family:monospace;font-size:12px;}
@media(max-width:780px){.ops-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ops-kpi{padding:11px}.detail-grid{grid-template-columns:1fr}}
"""

def mark_button(order_id, tracked, enabled=True):
    marked = order_id in (tracked or [])
    return gr.Button(value="Retirar do acompanhamento" if marked else "Marcar para acompanhamento",
                     variant="secondary" if marked else "primary", interactive=bool(order_id) and enabled)


def format_ui(result, tracked, revealed):
    kpis, table, choices, order_id, detail, hist, comparison, chart = result
    return (kpis, table, gr.Dropdown(choices=choices, value=order_id, interactive=bool(choices)),
            detail, mark_button(order_id, tracked), hist, comparison, chart, revealed)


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
                                 column_widths=["15%", "42%", "14%", "12%", "17%"])
            gr.Markdown(f"\\* Rota com menos de {MIN_ROUTE_HISTORY} entregas anteriores: a folga é pouco fiável "
                        "e a prioridade vem do modelo. Na Regra + modelo, entre encomendas com a mesma folga, "
                        "decide o score do modelo. O score não é uma probabilidade calibrada.")
        with gr.Column(scale=4, min_width=320):
            gr.Markdown("## Análise individual")
            order_choice = gr.Dropdown(label="Encomenda selecionada", choices=[], interactive=True)
            detail = gr.HTML()
            mark_btn = gr.Button("Marcar para acompanhamento", variant="primary", interactive=False)
    with gr.Accordion("Comparar estratégias no mesmo dia", open=True):
        reveal_button = gr.Button("Revelar / ocultar resultados históricos", variant="secondary")
        hist = gr.HTML()
        with gr.Row():
            comparison = gr.Dataframe(label="Desempenho das estratégias", interactive=False, wrap=True)
            chart = gr.Plot(label="Atrasos identificados")

    inputs = [day, capacity, strategy, tracked, order_choice, revealed]
    outputs = [kpis, table, order_choice, detail, mark_btn, hist, comparison, chart, revealed]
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
    demo.queue().launch(theme=gr.themes.Soft(primary_hue="green", neutral_hue="gray"), css=CSS)
