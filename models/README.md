# Model Card: risco de atraso das encomendas Olist

## Uso pretendido
Ordenar, no momento da aprovação, as encomendas pelo risco de chegarem depois da data estimada, para a equipa de operações escolher em quais intervir (as *k* de maior prioridade por dia). Na utilização recomendada, a regra de negócio ordena as encomendas e o modelo apoia-a em dois casos: define a ordem entre encomendas com a mesma folga (arredondada à centésima de dia) e a prioridade das encomendas de rotas com menos de 10 entregas anteriores (`regra_mais_modelo` em `config.json`). Uma pessoa decide sempre a intervenção.

## Usos excluídos
- Decisões automáticas sem revisão humana.
- Avaliar o desempenho de vendedores ou transportadoras.
- Afirmações de causa: o modelo mostra associações, não o efeito de intervir.

## Dados
Brazilian E-Commerce Public Dataset by Olist (Kaggle). Treino final com 96.189 encomendas aprovadas de 2017-01-05 a 2018-08-29 (taxa de atraso de 6,8%). Só variáveis conhecidas na aprovação: 37 numéricas e 8 categóricas (ver `config.json`).

## Avaliação (antes do retreino final)
- PR-AUC na validação (maio e junho de 2018): 0,175; média nas quatro voltas temporais: 0,157.
- Teste (julho e agosto de 2018, taxa de atraso de 4,8%): PR-AUC de 0,056 no modelo e de 0,141 na regra de negócio.
- Com 20 encomendas tratadas por dia no teste, o modelo identificou 10,5% dos atrasos e a regra de negócio 20,0%.
- Regra + modelo (modelo no desempate e nas rotas com menos de 10 entregas anteriores): com 20 encomendas por dia, 16,8% dos atrasos na validação, face a 16,2% da regra, e 21,0% no teste. Foi definida depois da avaliação no teste, com base na validação.

## Limitações
- No teste, os prazos prometidos encurtaram muito e a geografia dos atrasos mudou; o modelo, que além da folga do prazo usa o histórico e a geografia, ficou abaixo da regra de negócio.
- Cerca de 20 meses de dados: não é possível estimar a sazonalidade.
- O efeito real de intervir nos atrasos e nas reviews não foi medido; só pode ser medido em utilização, nos dias de avaliação (ver recomendações).
- Se a equipa intervier nas encomendas priorizadas, algumas podem deixar de atrasar por causa da intervenção; por isso, a comparação entre ordenações e o retreino usam apenas encomendas sem intervenção.

## Recomendações de uso
- Usar a regra de negócio como sistema principal, com o modelo no desempate entre encomendas com a mesma folga (arredondada à centésima de dia) e nas rotas com menos de 10 entregas anteriores (`regra_de_negocio` e `regra_mais_modelo` em `config.json`).
- Em cada dia, ordenar as encomendas aprovadas no dia anterior e tratar as *k* primeiras, com *k* definido pela capacidade da equipa.
- No início de cada mês, sortear dois dias de avaliação por semana, sem intervenção: a regra, o modelo e a regra + modelo ordenam as encomendas sem decidir, e todas são acompanhadas até ao desfecho.
- Todos os meses, nos dias de avaliação com desfecho conhecido, comparar as três ordenações (PR-AUC e atrasos identificados com *k* encomendas por dia). A ordenação em uso só é substituída se outra ficar à frente no acumulado de vários meses (por exemplo, 3), por uma margem definida antes.
- Medir o efeito da intervenção comparando a taxa de atraso e a nota da review das *k* primeiras encomendas nos dias de avaliação e nos restantes dias.
- Retreinar o modelo todos os meses com as encomendas já entregues que não receberam intervenção, mantendo apenas as que têm data estimada anterior à data do retreino.
- Acompanhar todas as semanas a folga mediana do prazo prometido e a proporção de encomendas com folga de 5 dias ou menos (`monitorizacao` em `config.json`), comparando cada semana com as semanas anteriores.
