"""Camada operacional: utiliza exclusivamente os scores históricos exportados pelo notebook."""
from html import escape
import tempfile

import pandas as pd
import plotly.graph_objects as go

from logica import (DATA, META, DATES, STRATEGIES, COMBINADA, REGRA, MODELO, ACASO,
                    MIN_ROUTE_HISTORY, ranked, compare)

ALL_STRATEGIES = STRATEGIES + [ACASO]
# O acaso não é uma opção de priorização: aparece só na comparação dos resultados, como referência.
STRATEGY_CHOICES = [(f"{COMBINADA} (recomendada)", COMBINADA), (REGRA, REGRA), (MODELO, MODELO)]


def pt(value, decimals=1, sign=False):
    """Número em formato português (vírgula decimal, sinal menos tipográfico)."""
    if pd.isna(value):
        return "—"
    text = f"{float(value):+.{decimals}f}" if sign else f"{float(value):.{decimals}f}"
    if text in ("+0,0", "-0,0", "+0.0", "-0.0"):
        text = "0.0"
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
    text = pt(row.promised_slack_days_all, sign=True)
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
    if not row.historico_suficiente:
        recommendation = "Rota pouco conhecida: confirmar com o vendedor o prazo de expedição e a transportadora."
    elif slack <= 0:
        recommendation = "Verificar a viabilidade do prazo prometido face ao tempo típico da rota."
    elif slack <= 3:
        recommendation = "Confirmar a preparação e o prazo de expedição junto do vendedor."
    else:
        recommendation = "Monitorizar o cumprimento do prazo e o estado do processo logístico."
    typical = row.route_typical_days_all
    fields = [
        ("Aprovação", pd.Timestamp(row.order_approved_at).strftime("%d-%m-%Y %H:%M")),
        ("Entrega prometida", pd.Timestamp(row.order_estimated_delivery_date).strftime("%d-%m-%Y")),
        ("Estado de destino", str(row.customer_state)),
        ("Rota principal", str(row.route_state)),
        ("Prazo prometido", pt(row.promised_days) + " dias"),
        ("Entregas anteriores na rota", pt_int(row.route_n_orders_all)),
        ("Tempo típico da rota", "Sem histórico" if pd.isna(typical) else pt(typical) + " dias" + weak),
        ("Folga", pt(slack, sign=True) + " dias" + weak if pd.notna(slack) else "—"),
    ]
    note = (f'<div class="weak-note">* Rota com menos de {MIN_ROUTE_HISTORY} entregas anteriores: '
            'a folga é pouco fiável e a prioridade vem do modelo.</div>' if weak else "")
    observed = ""
    if revealed:
        result = "Atrasou" if row.atraso else "A tempo"
        observed = (f'<div class="observed"><b>Resultado observado:</b> {result} · '
                    f'{max(0, int(row.dias_atraso))} dia(s) de atraso.</div>')
    return f'''<div class="order-detail">
      <div class="detail-top"><div><div class="overline">ENCOMENDA SELECIONADA</div>
      <div class="order-id">{escape(str(row.order_id))}</div></div>
      <span class="risk-chip {cls}">{band}</span></div>
      <div class="score-box"><span>Score do modelo · escala 0–100</span><strong>{pt(score)}<small> / 100</small></strong>
      <div class="score-track"><div class="{cls}" style="width:{max(0, min(100, score)):.2f}%"></div></div>
      <div>Posição <b>#{int(row.prioridade)}</b> no ranking · {escape(follow_status(row))}</div></div>
      <h3>Informação operacional</h3>
      <div class="detail-grid">{"".join(f'<div><span>{escape(k)}</span><b>{escape(v)}</b></div>' for k, v in fields)}</div>
      {note}
      <div class="recommend"><b>Ação sugerida</b><p>{escape(recommendation)}</p></div>
      {observed}</div>'''


def historical_results(day, capacity, strategy, revealed):
    if not revealed:
        empty = pd.DataFrame(columns=["Estratégia", "Selecionadas", "Atrasos identificados", "Precision@k (%)", "Recall@k (%)"])
        return '<div class="notice">Resultados históricos ocultos. Revele-os depois de analisar a lista.</div>', empty, None
    comparison, total = compare(day, capacity)
    results = comparison.set_index("Estratégia")
    count = int(results.loc[strategy, "Selecionadas"])
    alternatives = [s for s in ALL_STRATEGIES if s not in (strategy, ACASO)]
    card_style = "border-radius:14px;padding:18px 20px;min-width:0;box-sizing:border-box;"
    header_style = "font-size:13px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;"
    cards = [
        f'<div style="{card_style}background:#fff0f1;border:1px solid #ebc5ca;color:#992d3c;">'
        f'<div style="{header_style}">Atrasos reais</div>'
        f'<div style="font-size:50px;font-weight:800;line-height:1.1;margin:9px 0;">{total}</div>'
        '<div style="font-size:14px;color:#783b44;">No lote completo deste dia</div></div>'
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
            f'<div style="height:9px;background:#dce5ed;border-radius:10px;overflow:hidden;margin:8px 0;">'
            f'<div style="height:100%;width:{pct:.2f}%;background:{color};border-radius:10px;"></div></div>'
            f'<div style="font-size:14px;font-weight:650;">{recall}</div></div>'
        )

    cards.append(strategy_card(strategy, "Estratégia escolhida", "#2457ce", "#edf3ff", "#bed0fa"))
    for other in alternatives:
        cards.append(strategy_card(other, "Alternativa", "#176c64", "#edf8f5", "#b8ddd5"))
    if not total:
        verdict = "Não foram observados atrasos neste dia; o Recall@k não é aplicável."
    else:
        best = int(results.loc[STRATEGIES, "Atrasos identificados"].max())
        winners = [s for s in STRATEGIES if int(results.loc[s, "Atrasos identificados"]) == best]
        verdict = (f"Mais atrasos identificados neste dia: {escape(' e '.join(winners))} "
                   f"({best} de {total}). Um só dia não decide qual a melhor estratégia.")
    random_hits = int(results.loc[ACASO, "Atrasos identificados"])
    summary = (
        '<section style="color:#16263b;">'
        '<div style="font-size:22px;font-weight:750;margin:4px 0 12px;">O que aconteceu realmente?</div>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;">'
        + "".join(cards)
        + '</div>'
        f'<div style="margin-top:12px;padding:15px 18px;background:#f0f4f9;border:1px solid #dbe4ef;border-radius:10px;">'
        f'<div style="font-size:16px;font-weight:750;margin-bottom:6px;">{verdict}</div>'
        f'<div style="font-size:14px;color:#41546c;">{count} encomendas selecionadas por estratégia · '
        f'Seleção aleatória: <b>{random_hits} / {total}</b>. Identificar um atraso não significa evitá-lo.</div></div></section>'
    )

    # As barras empilhadas partilham o mesmo denominador: todos os atrasos reais do dia.
    ordered = [strategy] + [s for s in comparison["Estratégia"] if s != strategy]
    identified = [int(results.loc[s, "Atrasos identificados"]) for s in ordered]
    missed = [total - n for n in identified]
    colors = ["#2457ce" if s == strategy else "#8b9bb0" if s == ACASO else "#176c64" for s in ordered]
    chart = go.Figure()
    chart.add_trace(go.Bar(name="Identificados", y=ordered, x=identified, orientation="h",
                           marker_color=colors, text=[str(n) if n else "" for n in identified],
                           textposition="auto", hovertemplate="%{y}: %{x} atrasos identificados<extra></extra>"))
    chart.add_trace(go.Bar(name="Não identificados", y=ordered, x=missed, orientation="h",
                           marker_color="#dbe3ee", text=[str(n) if n else "" for n in missed],
                           textposition="auto", hovertemplate="%{y}: %{x} atrasos não identificados<extra></extra>"))
    chart.update_layout(template="plotly_white", height=330, barmode="stack",
                        margin=dict(l=20, r=20, t=35, b=65), xaxis_title="Atrasos reais do dia",
                        xaxis=dict(range=[0, max(1, total)], tickformat="d", dtick=max(1, (total + 5) // 6)),
                        yaxis=dict(autorange="reversed", automargin=True),
                        legend=dict(orientation="h", y=-.28, x=0))
    if not total:
        chart.add_annotation(text="Nenhum atraso real neste dia", x=.5, y=.5, xref="paper", yref="paper",
                             showarrow=False, font=dict(size=15))
    return summary, comparison, chart


def export_priorities(queue, revealed):
    cols = ["prioridade", "order_id", "dia", "order_approved_at", "order_estimated_delivery_date",
            "customer_state", "route_state", "n_sellers", "promised_days", "route_n_orders_all",
            "route_typical_days_all", "promised_slack_days_all", "score_modelo", "score_regra",
            "base", "em_acompanhamento"]
    if revealed:
        cols += ["atraso", "dias_atraso"]
    with tempfile.NamedTemporaryFile(prefix="olist_prioridades_", suffix=".csv", delete=False) as file:
        filename = file.name
    queue.loc[queue.prioritaria, cols].to_csv(filename, index=False, sep=";", decimal=",", encoding="utf-8-sig")
    return filename


def view(day, capacity, strategy, tracked, selected=None, revealed=False):
    queue = daily_queue(day, capacity, strategy, tracked)
    choices = [(f"#{int(r.prioridade)} · {r.order_id}", r.order_id) for r in queue.itertuples()]
    if selected not in {value for _, value in choices}:
        selected = choices[0][1] if choices else None
    stats, comparison, chart = historical_results(day, int(capacity), strategy, revealed)
    return (metrics_html(queue, int(capacity)), table_for_queue(queue, revealed), choices, selected,
            detail_html(queue, selected, revealed), stats, comparison, chart,
            export_priorities(queue, revealed))


def toggle_tracking(day, order_id, tracked):
    tracked = set(tracked or ())
    if order_id and DATA[DATA.dia.eq(day)].order_id.eq(order_id).any():
        if order_id in tracked:
            tracked.remove(order_id)
        else:
            tracked.add(order_id)
    return sorted(tracked)
