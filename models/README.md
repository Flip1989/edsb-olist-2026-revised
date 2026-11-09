# Model Card: risco de atraso das encomendas Olist

## Uso pretendido
Ordenar, no momento da aprovação, as encomendas pelo risco de chegarem depois da data estimada, para a equipa de operações escolher em quais intervir (as *k* de maior risco por dia). Uma pessoa decide sempre a intervenção.

## Usos excluídos
- Decisões automáticas sem revisão humana.
- Avaliar o desempenho de vendedores ou transportadoras.
- Afirmações de causa: o modelo mostra associações, não o efeito de intervir.

## Dados
Brazilian E-Commerce Public Dataset by Olist (Kaggle). Treino final com 96.189 encomendas aprovadas de 2017-01-05 a 2018-08-29 (taxa de atraso de 6,8%). Só variáveis conhecidas na aprovação: 37 numéricas e 8 categóricas (ver `config.json`).

## Avaliação (antes do retreino final)
- PR-AUC na validação (maio e junho de 2018): 0,164; média nas quatro voltas temporais: 0,144.
- Teste (julho e agosto de 2018, taxa de atraso de 4,8%): PR-AUC de 0,056 no modelo e de 0,141 na regra de negócio.
- Com 20 encomendas tratadas por dia no teste, o modelo identificou 10,5% dos atrasos e a regra de negócio 20,0%.

## Limitações
- No teste, os prazos prometidos encurtaram muito e a geografia dos atrasos mudou; o modelo, que além da folga do prazo usa o histórico e a geografia, ficou abaixo da regra de negócio.
- Cerca de 20 meses de dados: não é possível estimar a sazonalidade.
- O efeito real de intervir nos atrasos e nas reviews não foi medido.

## Recomendações de uso
- Com os resultados disponíveis, usar a regra de negócio (`regra_de_negocio` em `config.json`) para escolher as encomendas.
- Usar o modelo só no piloto (grupos de controlo, regra e modelo), retreinado todos os meses.
- Acompanhar todas as semanas a folga mediana do prazo prometido e a proporção de encomendas com folga de 5 dias ou menos (`monitorizacao` em `config.json`); comparar cada semana com as semanas anteriores e, se a folga encurtar muito, usar a regra até ao retreino.
