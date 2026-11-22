# Model Card: risco de atraso das encomendas Olist

## Uso pretendido
Estimar, no momento da aprovação, a probabilidade de cada encomenda chegar depois da data estimada, e ordenar as encomendas por esse risco para a equipa de operações escolher em quais intervir (as *k* de maior risco por dia). Uma pessoa decide sempre a intervenção.

## Sistema escolhido e recomendação para o piloto
Com o critério definido antes do teste (o ganho médio nas quatro voltas temporais), o sistema escolhido foi o modelo (Random forest afinado). No teste, a regra de negócio teve melhor resultado do que o modelo (Random forest afinado). Recomenda-se iniciar o piloto com a regra de negócio e manter o outro sistema em observação. Esta recomendação foi tomada depois de ver o teste: o resultado do teste deixa de ser uma estimativa independente para esta escolha, e é o piloto que a confirma ou não. O pacote inclui o modelo e a regra, ambos com o risco calibrado (`config.json`).

## Usos excluídos
- Decisões automáticas sem revisão humana.
- Avaliar o desempenho de vendedores ou transportadoras.
- Afirmações de causa: o modelo mostra associações, não o efeito de intervir.

## Dados
Brazilian E-Commerce Public Dataset by Olist (Kaggle). Treino final com 96.189 encomendas aprovadas de 2017-01-05 a 2018-08-29 (taxa de atraso de 6,8%). Só variáveis conhecidas na aprovação: 35 numéricas e 4 categóricas (ver `config.json`). Um teste de corte temporal confirma que nenhuma variável usa informação posterior à aprovação.

## Avaliação (antes do retreino final)
- Ganho face ao acaso, média das quatro voltas temporais: modelo 2,43, regra de negócio 1,82.
- Teste (julho e agosto de 2018, taxa de atraso de 4,8%): PR-AUC de 0,055 no modelo e de 0,141 na regra de negócio; risco médio estimado pelo modelo de 9,4%.
- Com 20 encomendas tratadas por dia no teste, o modelo identificou 10,0% dos atrasos e a regra de negócio 20,0%.

## Limitações
- A taxa de atraso e a relação das variáveis com o atraso mudam muito de período para período; a calibração acompanha a média das voltas, não cada mês, e o risco do modelo ficou acima da taxa observada na validação e no teste.
- No teste, o prazo prometido ficou muito mais curto do que no treino; a regra, que usa diretamente a folga do prazo, acompanhou essa mudança melhor do que o modelo.
- Cerca de 20 meses de dados: não é possível estimar a sazonalidade.
- O efeito real de intervir nos atrasos e nas reviews não foi medido.

## Recomendações de uso
- Usar a regra de negócio para escolher as encomendas no piloto, com grupo de controlo, e comparar no mesmo piloto com o outro sistema.
- Retreinar o modelo e o calibrador todos os meses.
- Acompanhar todas as semanas a folga mediana do prazo prometido e a proporção de encomendas com folga de 5 dias ou menos (`monitorizacao` em `config.json`), comparando cada semana com as anteriores.
