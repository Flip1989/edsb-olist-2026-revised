"""Lógica da demonstração: não treina modelos e não usa o resultado observado para ordenar."""
from pathlib import Path
import hashlib
import json
import tempfile

import pandas as pd
import plotly.graph_objects as go

BASE = Path(__file__).resolve().parent
DATA = pd.read_csv(BASE / 'encomendas_demo.csv', dtype={'order_id': str, 'dia': str})
META = json.loads((BASE / 'metadados.json').read_text(encoding='utf-8'))
DATES = sorted(DATA.dia.unique().tolist())
STRATEGIES = ['Modelo', 'Regra de negócio']
REQUIRED = {'order_id', 'dia', 'score_modelo', 'score_regra', 'atraso', 'ordem_original'}
assert REQUIRED.issubset(DATA.columns)
assert DATA.order_id.is_unique and len(DATA) == META['rows']
assert DATA.atraso.isin([0, 1]).all()
assert DATA[['score_modelo', 'score_regra']].notna().all().all()


def ranked(day, strategy, data=None):
    source = DATA if data is None else data
    if day not in set(source.dia):
        raise ValueError('Escolha uma data da demonstração.')
    if strategy not in STRATEGIES + ['Acaso (referência)']:
        raise ValueError('Estratégia desconhecida.')
    batch = source[source.dia.eq(day)].copy()
    if strategy == 'Acaso (referência)':
        batch['_random'] = batch.order_id.map(lambda x: hashlib.sha256(('42:'+x).encode()).hexdigest())
        return batch.sort_values(['_random', 'ordem_original'], kind='stable')
    field = 'score_modelo' if strategy == 'Modelo' else 'score_regra'
    return batch.sort_values([field, 'ordem_original'], ascending=[False, True], kind='stable')


def selection(day, k, strategy, data=None):
    k = int(k)
    if not 1 <= k <= 50:
        raise ValueError('A capacidade deve estar entre 1 e 50 encomendas.')
    return ranked(day, strategy, data).head(k)


def table_for(part, revealed=False):
    table = pd.DataFrame({
        'Prioridade': range(1, len(part)+1),
        'Encomenda': part.order_id.to_numpy(),
        'Destino': part.customer_state.to_numpy(),
        'Rota principal': part.route_state.to_numpy(),
        'Vendedores': part.n_sellers.astype(int).to_numpy(),
        'Prazo (dias)': part.promised_days.to_numpy(),
        'Tempo típico da rota (dias)': part.route_typical_days.round(1).to_numpy(),
        'Folga (dias)': part.promised_slack_days.round(1).to_numpy(),
        'Risco do modelo (%)': (part.score_modelo*100).round(1).to_numpy(),
        'Risco da regra (%)': (part.score_regra*100).round(1).to_numpy(),
    })
    if revealed:
        table['Resultado observado'] = part.atraso.map({0:'A tempo',1:'Atrasou'}).to_numpy()
        table['Dias de atraso'] = part.dias_atraso.clip(lower=0).astype(int).to_numpy()
    return table


def compare(day, k):
    batch = DATA[DATA.dia.eq(day)]
    total_late = int(batch.atraso.sum())
    rows = []
    for strategy in STRATEGIES + ['Acaso (referência)']:
        top = selection(day, k, strategy)
        hits = int(top.atraso.sum())
        rows.append({'Estratégia': strategy, 'Selecionadas': len(top), 'Atrasos identificados': hits,
                     'Precision@k (%)': round(100*hits/len(top),1),
                     'Recall@k (%)': round(100*hits/total_late,1) if total_late else None})
    return pd.DataFrame(rows), total_late


def render(day, k, strategy, revealed=False, export=True):
    top = selection(day, k, strategy)
    batch = DATA[DATA.dia.eq(day)]
    table = table_for(top, revealed)
    heading = (f'### {day} · {strategy}\n'
               f'**{len(batch)}** encomendas no lote · **{int(k)}** intervenções disponíveis · '
               f'**{len(top)}** encomendas selecionadas')
    if len(top) < int(k):
        heading += '\n\nO lote tem menos encomendas do que a capacidade disponível.'
    if revealed:
        comparison, total = compare(day, k)
        hits = int(top.atraso.sum())
        recall = f'{100*hits/total:.1f}%' if total else 'não aplicável: não houve atrasos neste dia'
        detail = (f'### Resultados históricos revelados\n'
                  f'**{hits}** atrasos identificados entre as **{len(top)}** selecionadas. '
                  f'No lote completo ocorreram **{total}** atrasos.\n\n'
                  f'**Precision@k:** {100*hits/len(top):.1f}% · **Recall@k:** {recall}\n\n'
                  'Identificar um atraso não significa evitá-lo. As comparações usam a mesma capacidade e o mesmo lote.')
        chart = go.Figure(go.Bar(x=comparison['Estratégia'], y=comparison['Atrasos identificados'],
                                marker_color=[('#0f766e' if name == strategy else '#94a3b8' if name == 'Acaso (referência)' else '#3b82f6') for name in comparison['Estratégia']],
                                text=comparison['Atrasos identificados'], textposition='auto'))
        chart.update_layout(template='plotly_white', height=310, margin=dict(l=30,r=20,t=40,b=30),
                            title='Atrasos identificados com a mesma capacidade',
                            yaxis=dict(title='Encomendas', dtick=1, range=[0,max(1,int(comparison['Atrasos identificados'].max())+1)]),
                            xaxis_title=None, showlegend=False)
    else:
        comparison = pd.DataFrame(columns=['Estratégia','Selecionadas','Atrasos identificados','Precision@k (%)','Recall@k (%)'])
        chart = None
        detail = ('### Resultados ainda ocultos\n'
                  'Analise primeiro as prioridades. Depois, clique em **Revelar resultados históricos** '
                  'para comparar a lista com o que realmente aconteceu.')
    filename = None
    if export:
        with tempfile.NamedTemporaryFile(prefix='olist_prioridades_', suffix='.csv', delete=False) as file:
            filename = file.name
        table.to_csv(filename, index=False, sep=';', encoding='utf-8-sig')
    return heading, table, detail, comparison, chart, filename


def result_blocks(day, k, strategy, revealed=False):
    """Narrativa dos resultados: oculta até à revelação, com igual capacidade."""
    if not revealed:
        return '', ''
    comparison, total = compare(day, k)
    rows = comparison.set_index('Estratégia')
    other = next(s for s in STRATEGIES if s != strategy)
    hits = int(rows.loc[strategy, 'Atrasos identificados'])
    count = int(rows.loc[strategy, 'Selecionadas'])
    alternative_hits = int(rows.loc[other, 'Atrasos identificados'])
    random_hits = int(rows.loc['Acaso (referência)', 'Atrasos identificados'])
    selected = (
        '<section class="result-card selected-card"><h3>Resultado da priorização</h3>'
        f'<p>Das encomendas aprovadas neste dia, <strong>{total}</strong> acabaram por atrasar. '
        f'A estratégia selecionada (<strong>{strategy}</strong>) incluiu <strong>{hits} desses atrasos</strong> '
        f'nas <strong>{count} encomendas priorizadas</strong> para intervenção pela equipa.</p></section>'
    )
    alternatives = (
        '<section class="result-card comparison-card"><h3>Comparação com a mesma capacidade de intervenção</h3>'
        f'<p>A estratégia <strong>{other}</strong> teria incluído <strong>{alternative_hits} dos {total} atrasos</strong>, '
        f'selecionando igualmente <strong>{count} encomendas</strong>.</p>'
        f'<p>Uma <strong>seleção aleatória de {count} encomendas</strong> teria incluído '
        f'<strong>{random_hits} dos {total} atrasos</strong>.</p>'
    )
    return selected, alternatives
