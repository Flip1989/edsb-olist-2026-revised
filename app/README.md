---
title: Olist Prioridades
emoji: 📦
colorFrom: green
colorTo: blue
sdk: gradio
sdk_version: 6.31.0
python_version: '3.12'
app_file: app.py
pinned: false
---

# Olist — Prioridades de intervenção

Demonstração académica de priorização de encomendas do projeto Enterprise Data Science Bootcamp.

Escolher um dia, estratégia e capacidade; consultar as prioridades; revelar os resultados históricos e comparar modelo, regra e acaso; descarregar CSV.

## Execução

No Hugging Face, carregar TODOS os ficheiros desta pasta na raiz de um Space Gradio e selecionar hardware CPU Basic. Não é necessário GPU, token, API externa nem treino no servidor. O SDK é instalado pelo README; pandas e Plotly pelo requirements.txt.

Localmente: `pip install gradio==6.31.0 -r requirements.txt` e `python app.py`.

## Origem

Os ficheiros encomendas_demo.csv e metadados.json são gerados pela secção 8.5 do notebook 02_modelos.ipynb, com os scores da secção 6.2: gradient boosting afinado, com 45 variáveis, retreinado com as encomendas aprovadas e com data estimada anteriores a 2018-07-01. Não são previsões do modelo final treinado com todo o dataset.

A aplicação repete, de forma interativa, previsões reais: os botões ordenam scores já calculados e não executam um novo modelo. O target não participa na ordenação. Consulte metadados.json para versões, parâmetros, métricas reproduzidas e limitações.

## Limites

- Seleção em lote diário completo; não representa decisão imediata em cada aprovação.
- Só encomendas entregues; cancelamentos e não entregas não são avaliados.
- Score do modelo não calibrado: não interpretar como probabilidade percentual.
- Resultados conhecidos não provam que uma intervenção evitaria atrasos.
- No período de teste, o modelo ficou abaixo da regra de negócio (ver metadados.json); um dia isolado não permite comparar as estratégias.
- Os valores do target estão ocultos na interface, mas não protegidos no repositório público.
- Acaso é uma referência determinística com seed lógico 42 via SHA-256; não replica a amostra aleatória exata do notebook.

## Dados

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). A amostra derivada conserva identificadores anónimos, estados, indicadores operacionais e resultados; não contém nomes, contactos nem texto de reviews. Uso académico. Respeitar os termos da fonte.
