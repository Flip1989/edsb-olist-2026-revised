"""Teste de fuga de informação por corte temporal ("voltar atrás no tempo").

Ideia: uma variável sem fuga de informação tem o mesmo valor quer os dados futuros existam,
quer não. O script:

1. cria, numa pasta temporária, uma cópia do projeto com os dados originais tal como seriam
   conhecidos num dia de corte (sem encomendas feitas depois desse dia, sem entregas nem reviews
   posteriores, e com as encomendas ainda por entregar no estado "shipped");
2. corre o notebook 01 com esses dados;
3. compara, encomenda a encomenda, as variáveis candidatas com as da tabela calculada com os
   dados completos (data/processed/orders_abt.parquet);
4. grava o resultado em reports/teste-fuga-informacao.csv, que o notebook 01 mostra na secção 5.6.

Uso (na pasta do projeto, depois de correr o notebook 01):
    python scripts/teste_fuga_informacao.py
Demora cerca de um minuto por corte.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
RAW = PROJECT / "data" / "raw"
ABT = PROJECT / "data" / "processed" / "orders_abt.parquet"
DICIONARIO = PROJECT / "data" / "processed" / "orders_abt_dicionario.csv"
SAIDA = PROJECT / "reports" / "teste-fuga-informacao.csv"

# Cada corte é o dia em que um conjunto seria usado; compara-se o conjunto indicado
CORTES = [("2018-05-01", "treino"), ("2018-07-01", "validação"), ("2018-07-01", "treino")]


def truncar(destino, corte):
    """Grava em `destino` os nove ficheiros originais tal como seriam conhecidos no dia `corte`."""
    corte = pd.Timestamp(corte)
    orders = pd.read_csv(RAW / "olist_orders_dataset.csv")
    # Encomendas feitas depois do corte ainda não existem
    orders = orders[pd.to_datetime(orders["order_purchase_timestamp"]) < corte].copy()
    # Acontecimentos posteriores ao corte ainda não aconteceram
    for coluna in ["order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date"]:
        orders.loc[pd.to_datetime(orders[coluna]) >= corte, coluna] = None
    # Sem entrega registada no corte, a encomenda ainda não está entregue
    por_entregar = (orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].isna()
    orders.loc[por_entregar, "order_status"] = "shipped"
    ids = set(orders["order_id"])
    orders.to_csv(destino / "olist_orders_dataset.csv", index=False)

    for ficheiro in ["olist_order_items_dataset.csv", "olist_order_payments_dataset.csv"]:
        tabela = pd.read_csv(RAW / ficheiro)
        tabela[tabela["order_id"].isin(ids)].to_csv(destino / ficheiro, index=False)
    reviews = pd.read_csv(RAW / "olist_order_reviews_dataset.csv")
    respondidas = pd.to_datetime(reviews["review_answer_timestamp"]) < corte
    reviews[reviews["order_id"].isin(ids) & respondidas].to_csv(
        destino / "olist_order_reviews_dataset.csv", index=False
    )
    # Tabelas de referência sem datas: ficam iguais
    for ficheiro in [
        "olist_customers_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
        "olist_geolocation_dataset.csv",
        "product_category_name_translation.csv",
    ]:
        shutil.copy(RAW / ficheiro, destino / ficheiro)


def correr_notebook(pasta):
    """Corre o notebook 01 numa cópia do projeto e devolve a tabela de modelação obtida."""
    subprocess.run(
        [
            sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute",
            "--ExecutePreprocessor.timeout=1200", "--output", str(pasta / "executado.ipynb"),
            str(pasta / "notebooks" / "01_preparacao_dados.ipynb"),
        ],
        check=True,
        capture_output=True,
    )
    return pd.read_parquet(pasta / "data" / "processed" / "orders_abt.parquet")


def comparar(completa, cortada, conjunto, candidatas):
    a = completa[completa["conjunto"] == conjunto].set_index("order_id")
    b = cortada.set_index("order_id")
    comuns = a.index.intersection(b.index)
    com_diferencas = []
    for coluna in candidatas:
        x, y = a.loc[comuns, coluna], b.loc[comuns, coluna]
        if pd.api.types.is_numeric_dtype(x):
            iguais = np.isclose(x.astype(float), y.astype(float), rtol=1e-9, atol=1e-9) | (x.isna() & y.isna())
        else:
            iguais = (x == y) | (x.isna() & y.isna())
        if (~iguais).any():
            com_diferencas.append(coluna)
    return len(a), len(comuns), com_diferencas


def main():
    completa = pd.read_parquet(ABT)
    dicionario = pd.read_csv(DICIONARIO)
    candidatas = dicionario.loc[dicionario["papel"] == "candidata", "coluna"].tolist()
    resultados = []
    tabelas_cortadas = {}
    for corte, conjunto in CORTES:
        if corte not in tabelas_cortadas:
            with tempfile.TemporaryDirectory() as tmp:
                pasta = Path(tmp) / "projeto"
                shutil.copytree(
                    PROJECT, pasta,
                    ignore=shutil.ignore_patterns(".git", ".venv", "*.csv", "*.parquet", "*.skops"),
                )
                truncar(pasta / "data" / "raw", corte)
                print(f"A correr o notebook 01 com os dados conhecidos a {corte}...")
                tabelas_cortadas[corte] = correr_notebook(pasta)
        no_conjunto, comparadas, diferentes = comparar(
            completa, tabelas_cortadas[corte], conjunto, candidatas
        )
        resultados.append(
            {
                "corte": corte,
                "conjunto": conjunto,
                "encomendas do conjunto": no_conjunto,
                "encomendas comparadas": comparadas,
                "variáveis comparadas": len(candidatas),
                "variáveis com diferenças": len(diferentes),
                "quais": ", ".join(diferentes),
            }
        )
    resultado = pd.DataFrame(resultados)
    resultado.to_csv(SAIDA, index=False)
    print(resultado.to_string(index=False))
    if resultado["variáveis com diferenças"].sum() > 0:
        sys.exit("ATENÇÃO: há variáveis que usam informação posterior à aprovação.")


if __name__ == "__main__":
    main()
