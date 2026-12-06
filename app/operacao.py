"""Camada operacional: utiliza exclusivamente os scores históricos exportados pelo notebook."""
from html import escape

import pandas as pd
import plotly.graph_objects as go

from logica import (DATA, META, DATES, STRATEGIES, COMBINADA, REGRA, MODELO, ACASO,
                    MIN_ROUTE_HISTORY, SLACK_DECIMALS, ranked, compare)

ALL_STRATEGIES = STRATEGIES + [ACASO]
# O acaso não é uma opção de priorização: aparece só na comparação dos resultados, como referência.
STRATEGY_CHOICES = [(f"{COMBINADA} (recomendada)", COMBINADA), (REGRA, REGRA), (MODELO, MODELO)]


def pt(value, decimals=1, sign=False):
    """Número em formato português (vírgula decimal, sinal menos tipográfico)."""
    if pd.isna(value):
        return "—"
    text = f"{float(value):+.{decimals}f}" if sign else f"{float(value):.{decimals}f}"
    if float(text) == 0:
        text = f"{0:.{decimals}f}"  # evita "−0,00" e "+0,00"
    return text.replace("-", "−").replace(".", ",")


def pt_int(value):
    return f"{int(value):,}".replace(",", ".")


def daily_queue(day, capacity, strategy, tracked=()):
    capacity = int(capacity)
    if not 1 <= capacity <= 50:
        raise ValueError("Capacidade entre 1 e 50.")
    queue = ranked(day, strategy).reset_index(drop=True)
    queue["prioridade"] = queue.index + 1
    queue["prioritaria"] = queue.prioridade <= capacity
    queue["em_acompanhamento"] = queue.order_id.isin(tracked or [])
    return queue


def follow_status(row):
    if row.em_acompanhamento:
        return "Em curso · prioritária" if row.prioritaria else "Em curso · fora do top"
    return "Prioritária" if row.prioritaria else "Aguardar"


def folga_txt(row):
    """Folga com sinal; com asterisco quando a rota tem pouco histórico (folga pouco fiável)."""
    text = pt(row.promised_slack_days_all, SLACK_DECIMALS)
    return text if row.historico_suficiente else text + "*"


def table_for_queue(queue, revealed=False):
    table = pd.DataFrame({
        "Prioridade": queue.prioridade.astype(int).to_numpy(),
        "Encomenda": queue.order_id.to_numpy(),
        "Score (0–100)": [pt(100 * s) for s in queue.score_modelo],
        "Folga (dias)": [folga_txt(r) for r in queue.itertuples()],
        "Estado": [follow_status(r) for r in queue.itertuples()],
    })
    if revealed:
        table["Resultado observado"] = queue.atraso.map({0: "A tempo", 1: "Atrasou"}).to_numpy()
        table["Dias de atraso"] = queue.dias_atraso.clip(lower=0).astype(int).to_numpy()
    return table


def metrics_html(queue, capacity):
    top = int(queue.prioritaria.sum())
    cards = [
        ("Encomendas aprovadas", pt_int(len(queue)), "Lote completo do dia", ""),
        ("Score elevado", int((queue.score_modelo >= .7).sum()), "Score ≥ 70 · limiar visual", "risk"),
        ("Prioritárias", top, f"{pt(100 * top / len(queue))}% do lote · capacidade {capacity}", "accent"),
        ("Em acompanhamento", int(queue.em_acompanhamento.sum()), "Marcadas nesta sessão", ""),
    ]
    return '<div class="ops-kpis">' + "".join(
        f'<div class="ops-kpi {cls}"><span>{label}</span><strong>{value}</strong><small>{note}</small></div>'
        for label, value, note, cls in cards
    ) + "</div>"


def detail_html(queue, order_id, revealed=False):
    found = queue[queue.order_id.eq(order_id)]
    if found.empty:
        return '<div class="order-detail"><h3>Detalhe da encomenda</h3><p>Selecione uma encomenda da lista.</p></div>'
    row = found.iloc[0]
    score = float(row.score_modelo * 100)
    band = "Elevado" if score >= 70 else "Intermédio" if score >= 40 else "Baixo"
    cls = "risk-high" if score >= 70 else "risk-mid" if score >= 40 else "risk-low"
    slack = row.promised_slack_days_all
    weak = "" if row.historico_suficiente else "*"
    typical = row.route_typical_days_all
    fields = [
        ("Aprovação", pd.Timestamp(row.order_approved_at).strftime("%d-%m-%Y %H:%M")),
        ("Entrega prometida", pd.Timestamp(row.order_estimated_delivery_date).strftime("%d-%m-%Y")),
        ("Estado de destino", str(row.customer_state)),
        ("Rota principal", str(row.route_state)),
        ("Prazo prometido", pt(row.promised_days) + " dias"),
        ("Entregas anteriores na rota", pt_int(row.route_n_orders_all)),
        ("Tempo típico da rota", "Sem histórico" if pd.isna(typical) else pt(typical, SLACK_DECIMALS) + " dias" + weak),
        ("Folga", pt(slack, SLACK_DECIMALS, sign=True) + " dias" + weak if pd.notna(slack) else "—"),
    ]
    note = (f'<div class="weak-note">* Rota com menos de {MIN_ROUTE_HISTORY} entregas anteriores: '
            'a folga é pouco fiável e a prioridade vem do modelo.</div>' if weak else "")
    return f'''<div class="order-detail">
      <div class="detail-top"><div><div class="overline">ENCOMENDA SELECIONADA</div>
      <div class="order-id">{escape(str(row.order_id))}</div></div>
      <span class="risk-chip {cls}">{band}</span></div>
      <div class="score-box"><span>Score do modelo · escala 0–100</span><strong>{pt(score)}<small> / 100</small></strong>
      <div class="score-track"><div class="{cls}" style="width:{max(0, min(100, score)):.2f}%"></div></div>
      <div>Posição <b>#{int(row.prioridade)}</b> no ranking · {escape(follow_status(row))}</div></div>
      <h3>Informação operacional</h3>
      <div class="detail-grid">{"".join(f'<div><span>{escape(k)}</span><b>{escape(v)}</b></div>' for k, v in fields)}</div>
      {note}</div>'''


def historical_results(day, capacity, strategy, revealed):
    if not revealed:
        empty = pd.DataFrame(columns=["Estratégia", "Selecionadas", "Atrasos identificados", "Precision@k (%)", "Recall@k (%)"])
        return '<div class="notice">Resultados históricos ocultos. Revele-os depois de analisar a lista.</div>', empty, None
    comparison, total = compare(day, capacity)
    results = comparison.set_index("Estratégia")
    alternatives = [s for s in ALL_STRATEGIES if s not in (strategy, ACASO)]
    card_style = "border-radius:14px;padding:18px 20px;min-width:0;box-sizing:border-box;"
    header_style = "font-size:13px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;"
    cards = [
        f'<div style="{card_style}background:#FCE9E9;border:1px solid #F1C4C4;color:#A12323;">'
        f'<div style="{header_style}">Atrasos reais</div>'
        f'<div style="font-size:50px;font-weight:800;line-height:1.1;margin:9px 0;">{total}</div>'
        '<div style="font-size:14px;color:#7A3030;">No lote completo deste dia</div></div>'
    ]

    def strategy_card(name, title, color, background, border):
        value = int(results.loc[name, "Atrasos identificados"])
        pct = 100 * value / total if total else 0
        recall = f"{pt(pct)}% dos atrasos reais" if total else "Recall não aplicável"
        return (
            f'<div style="{card_style}background:{background};border:1px solid {border};color:{color};">'
            f'<div style="{header_style}">{title}</div>'
            f'<div style="font-size:17px;font-weight:700;margin-top:5px;">{escape(name)}</div>'
            f'<div style="font-size:50px;font-weight:800;line-height:1.1;margin:7px 0;">{value}'
            f'<span style="font-size:22px;font-weight:500;opacity:.72;"> / {total}</span></div>'
            f'<div style="height:9px;background:#D9DED9;border-radius:10px;overflow:hidden;margin:8px 0;">'
            f'<div style="height:100%;width:{pct:.2f}%;background:{color};border-radius:10px;"></div></div>'
            f'<div style="font-size:14px;font-weight:650;">{recall}</div></div>'
        )

    cards.append(strategy_card(strategy, "Estratégia escolhida", "#1A1A1A", "#F1F4F1", "#D9DED9"))
    for other in alternatives:
        cards.append(strategy_card(other, "Alternativa", "#5F6B63", "#FFFFFF", "#D9DED9"))
    summary = (
        '<section style="color:#1A1A1A;">'
        '<div style="font-size:22px;font-weight:750;margin:4px 0 12px;">O que aconteceu realmente?</div>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;">'
        + "".join(cards)
        + '</div></section>'
    )

    # As barras empilhadas partilham o mesmo denominador: todos os atrasos reais do dia.
    ordered = [strategy] + [s for s in comparison["Estratégia"] if s != strategy]
    identified = [int(results.loc[s, "Atrasos identificados"]) for s in ordered]
    missed = [total - n for n in identified]
    colors = ["#1A1A1A" if s == strategy else "#D0D0D0" if s == ACASO else "#9A9A9A" for s in ordered]
    chart = go.Figure()
    chart.add_trace(go.Bar(name="Identificados", y=ordered, x=identified, orientation="h",
                           marker_color=colors, text=[str(n) if n else "" for n in identified],
                           textposition="auto", hovertemplate="%{y}: %{x} atrasos identificados<extra></extra>"))
    chart.add_trace(go.Bar(name="Não identificados", y=ordered, x=missed, orientation="h",
                           marker_color="#EEF0EE", text=[str(n) if n else "" for n in missed],
                           textposition="auto", hovertemplate="%{y}: %{x} atrasos não identificados<extra></extra>"))
    chart.update_layout(template="plotly_white", height=330, barmode="stack",
                        margin=dict(l=20, r=20, t=35, b=65), xaxis_title="Atrasos reais do dia",
                        xaxis=dict(range=[0, max(1, total)], tickformat="d", dtick=max(1, (total + 5) // 6)),
                        yaxis=dict(autorange="reversed", automargin=True),
                        legend=dict(orientation="h", y=-.28, x=0))
    if not total:
        chart.add_annotation(text="Nenhum atraso real neste dia", x=.5, y=.5, xref="paper", yref="paper",
                             showarrow=False, font=dict(size=15))
    # Percentagens em formato português, como no resto da aplicação
    tabela = comparison.copy()
    for coluna in ["Precision@k (%)", "Recall@k (%)"]:
        tabela[coluna] = [pt(v) for v in tabela[coluna]]
    return summary, tabela, chart


def view(day, capacity, strategy, tracked, selected=None, revealed=False):
    queue = daily_queue(day, capacity, strategy, tracked)
    choices = [(f"#{int(r.prioridade)} · {r.order_id}", r.order_id) for r in queue.itertuples()]
    if selected not in {value for _, value in choices}:
        selected = choices[0][1] if choices else None
    stats, comparison, chart = historical_results(day, int(capacity), strategy, revealed)
    return (metrics_html(queue, int(capacity)), table_for_queue(queue, revealed), choices, selected,
            detail_html(queue, selected, revealed), stats, comparison, chart)


def toggle_tracking(day, order_id, tracked):
    tracked = set(tracked or ())
    if order_id and DATA[DATA.dia.eq(day)].order_id.eq(order_id).any():
        if order_id in tracked:
            tracked.remove(order_id)
        else:
            tracked.add(order_id)
    return sorted(tracked)
