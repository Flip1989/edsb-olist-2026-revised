---
title: Olist Operação Diária
emoji: 📦
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.31.0
python_version: '3.12'
app_file: app.py
pinned: false
---

# Olist — Operação diária

Aplicação publicada em: [Hugging Face Space](https://huggingface.co/spaces/FilipeJorge/G5-demo-priorizacao).

Aplicação de demonstração do projeto Enterprise Data Science Bootcamp (grupo 05).
Mostra, para cada dia de aprovação, a lista de encomendas a acompanhar e o detalhe
de cada encomenda.

## Lógica de priorização

Estratégia recomendada, **Regra + modelo**:

1. Cada encomenda tem um lugar na lista da regra (folga mais apertada primeiro, arredondada
   a `slack_decimals` casas decimais, 2, definido nos metadados) e um
   lugar na lista do modelo (maior score primeiro). As duas listas têm todas as
   encomendas do dia.
2. Se a rota tiver pelo menos `min_route_history` entregas anteriores (10, definido nos
   metadados), conta o lugar da regra; caso contrário, conta o lugar do modelo.
3. Ordena-se pelo lugar que conta. Em empate (mesma folga à centésima de dia), decide o
   score do modelo.
4. A capacidade da equipa define quantas encomendas ficam prioritárias.

As estratégias **Regra de negócio** e **Modelo** estão disponíveis tal como foram
avaliadas no notebook; **Acaso** é uma ordenação pseudoaleatória fixa, que só aparece na comparação dos resultados,
como referência.

## Utilização

1. Escolher o dia de aprovação, a estratégia e a capacidade da equipa.
2. Consultar a lista: score (0–100), folga (em dias, com 2 casas decimais) e estado. Uma folga com asterisco indica uma rota
   com menos de 10 entregas anteriores, ordenada pelo modelo.
3. Clicar numa linha ou escolher a encomenda no menu para ver o detalhe.
4. Marcar ou retirar do acompanhamento (simulação mantida apenas na sessão).
5. Quando desejado, revelar os resultados históricos e comparar as estratégias com a
   mesma capacidade.

## Execução

No Hugging Face, carregar todos os ficheiros desta pasta na raiz de um Space Gradio
com hardware CPU Basic. Não é necessário GPU, token, API externa ou novo treino.

Localmente, numa instalação Python 3.12:

    pip install gradio==6.31.0 -r requirements.txt
    python app.py

## Dados de entrada

`encomendas_demo.csv` e `metadados.json` são gerados pela secção 8.4 de
`02_modelos.ipynb`, com os scores de teste da secção 6.2. A aplicação não calcula
variáveis nem scores; apenas ordena o que o notebook exporta.

Colunas obrigatórias do CSV: `order_id`, `dia`, `score_modelo`, `score_regra`,
`route_n_orders_all`, `promised_slack_days_all`, `atraso`, `ordem_original`.
Colunas usadas no detalhe: `order_approved_at`, `order_estimated_delivery_date`,
`customer_state`, `route_state`, `n_sellers`, `promised_days`, `route_typical_days_all`,
`dias_atraso`.

Chaves usadas dos metadados: `rows`, `days`, `training_rows`, `limitations` e
`min_route_history`.

## Limites

Os scores não são probabilidades calibradas. As faixas do score (baixo abaixo de 40,
intermédio de 40 a 70, elevado a partir de 70) são referências visuais, não limiares validados.
O target não é usado para ordenar nem aparece antes da revelação.
O ranking é feito sobre o lote diário completo de encomendas entregues; não simula a
avaliação imediata de uma nova encomenda na aprovação.
Identificar um atraso não demonstra que uma intervenção o evitaria.

Dados: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
