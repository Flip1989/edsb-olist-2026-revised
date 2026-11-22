"""Hugging Face Space — executar com python app.py."""
import gradio as gr

try:  # Space com ZeroGPU: a função principal tem de ter o decorador @spaces.GPU
    import spaces
    gpu = spaces.GPU(duration=10)
except ImportError:  # execução local ou Space em CPU: o decorador não é necessário
    def gpu(funcao):
        return funcao
from logica import DATES, META, STRATEGIES, render, result_blocks

CSS = '''
.gradio-container {max-width: 1240px !important; margin: auto;}
#hero {background: linear-gradient(115deg,#123338,#0f766e); color:white;
 padding:28px 32px; border-radius:16px; margin-bottom:12px;}
#hero h1 {color:white; font-size:30px; margin:8px 0;}
#hero p {color:#d4efeb; margin-bottom:0;}
#hero .eyebrow {font-size:12px;letter-spacing:2px;color:#99e0d5;}
#summary {border-left:4px solid #64748b; padding:8px 18px; background:#f1f5f9; border-radius:8px; color:#123338;}
.result-card {padding:16px 20px; border-radius:10px; margin:4px 0; line-height:1.6;}
.result-card h3 {margin:0 0 8px; color:inherit;}
.result-card p {margin:6px 0;}
.selected-card {background:#ecfdf5; border-left:4px solid #059669; color:#064e3b;}
.comparison-card {background:#eff6ff; border-left:4px solid #3b82f6; color:#1e3a8a;}
.random-note {padding-top:8px; border-top:1px solid #cbd5e1; color:#475569;}
footer {opacity:0.75;}
'''

@gpu
def generate(day, capacity, strategy):
    return (*render(day, capacity, strategy, False), *result_blocks(day, capacity, strategy, False))

def reveal(day, capacity, strategy):
    return (*render(day, capacity, strategy, True), *result_blocks(day, capacity, strategy, True))

with gr.Blocks(title='Olist | Prioridades de intervenção', delete_cache=(3600,3600)) as demo:
    gr.HTML('<div id="hero"><div class="eyebrow">OLIST · MARKETPLACE OPERATIONS</div>'
            '<h1>Onde deve a equipa intervir?</h1>'
            '<p>Escolha um lote diário, defina a capacidade e compare duas formas de priorizar encomendas.</p></div>')
    gr.Markdown('**Demonstração histórica · julho–agosto de 2018**  \n'
                'Riscos calculados só com a informação disponível na aprovação. A seleção é feita sobre o **lote diário completo**.')
    with gr.Row():
        day = gr.Dropdown(choices=DATES, value=DATES[0], label='1 · Dia do lote', allow_custom_value=False)
        strategy = gr.Radio(choices=STRATEGIES, value=META['recommended'], label='2 · Estratégia de priorização')
        capacity = gr.Slider(1,50,value=20,step=1,label='3 · Capacidade da equipa (encomendas/dia)')
    with gr.Row():
        run = gr.Button('Gerar prioridades', variant='primary')
        reveal_button = gr.Button('Revelar resultados históricos', variant='secondary')
    summary = gr.Markdown(elem_id='summary')
    selected_result = gr.HTML()
    alternative_result = gr.HTML()
    table = gr.Dataframe(label='Encomendas selecionadas · da maior para a menor prioridade', interactive=False, wrap=True)
    gr.Markdown('**Como ler:** cada estratégia ordena pelo seu risco estimado, do maior para o menor; na regra, o risco sobe quando a folga desce. '
                'Os riscos são **probabilidades calibradas** com as voltas temporais do notebook 02 (secção 4.2): um risco de 20% significa que, '
                'no passado, cerca de 1 em cada 5 encomendas com esse risco atrasou. Como a taxa de atraso muda de mês para mês, a calibração é aproximada. '
                'A rota apresentada é a do vendedor principal (o do item mais caro); em encomendas com vários vendedores não representa todos os percursos. '
                'Campos vazios indicam ausência de histórico; a regra utiliza a mediana aprendida no retreino nesses casos.')
    download = gr.File(label='Descarregar a lista selecionada (CSV)', interactive=False)
    detail = gr.Markdown()
    with gr.Row():
        comparison = gr.Dataframe(label='Comparação das estratégias no mesmo dia', interactive=False)
        chart = gr.Plot(label='Resultado da priorização')
    with gr.Accordion('Método, origem dos dados e limites da demonstração', open=False):
        gr.Markdown(
            f"Esta aplicação utiliza **{META['rows']:,} encomendas reais** em **{META['days']} dias**, "
            f"com previsões previamente calculadas pelo modelo do projeto, retreinado em **{META['training_rows']:,} encomendas** antes do teste.\n\n"
            f"**Modelo:** {META['model']}, {len(META['features'])} variáveis, sem pesos por classe e com o risco calibrado; hiperparâmetros e resultados em metadados.json. "
            f"**Sistema escolhido antes do teste:** {META['chosen_before_test']}. **Sistema recomendado para o piloto:** {META['recommended']}. "
            'Não há treino nem inferência adicional ao clicar: a aplicação consulta os riscos já calculados, ordena o lote e calcula as métricas.\n\n'
            '**Regra:** menor folga entre o prazo prometido e o tempo histórico da rota. '
            '**Acaso:** ordenação pseudoaleatória fixa, independente do resultado; serve apenas de referência. '
            'Empates das estratégias principais preservam a ordem original do conjunto.\n\n'
            '**Resultados ocultos:** estão ocultos na interface até os revelar; não são secretos, pois fazem parte dos ficheiros da demonstração. '
            'Mudar qualquer controlo volta a ocultá-los. Um dia isolado não estabelece a superioridade de uma estratégia.\n\n'
            '**Precision@k:** atrasos entre as selecionadas. **Recall@k:** atrasos selecionados / atrasos do lote. '
            'Se não houver atrasos no dia, o recall não é aplicável.\n\n'
            '**Limitações herdadas do estudo:** '+ ' '.join(META['limitations']) + '\n\n'
            'Fonte: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). '
            'O desempenho original não é reavaliado com um modelo treinado no próprio teste.')
    outputs = [summary, table, detail, comparison, chart, download, selected_result, alternative_result]
    inputs = [day, capacity, strategy]
    # Uma fila comum evita que uma resposta antiga de revelação substitua a de um controlo novo.
    options = dict(inputs=inputs, outputs=outputs, concurrency_id='interface', concurrency_limit=1)
    run.click(generate, **options)
    reveal_button.click(reveal, **options)
    for control in inputs:
        control.change(lambda d, k, s: (*render(d, k, s, False), *result_blocks(d, k, s, False)), **options)
    demo.load(lambda d, k, s: (*render(d, k, s, False), *result_blocks(d, k, s, False)), **options)

if __name__ == '__main__':
    demo.queue().launch(theme=gr.themes.Soft(primary_hue='teal', neutral_hue='slate'), css=CSS)
