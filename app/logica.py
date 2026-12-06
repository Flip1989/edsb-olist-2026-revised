"""Lógica da demonstração: ordena scores já calculados no notebook; não treina modelos e não usa targets para ordenar."""
from pathlib import Path
import hashlib
import json

import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = pd.read_csv(BASE / "encomendas_demo.csv", dtype={"order_id": str, "dia": str})
META = json.loads((BASE / "metadados.json").read_text(encoding="utf-8"))
DATES = sorted(DATA.dia.unique().tolist())

# Limite de histórico da rota: vem dos metadados exportados pelo notebook (secção 8.4).
MIN_ROUTE_HISTORY = int(META["min_route_history"])
# Casas decimais da folga: vêm dos metadados (secção 8.4).
SLACK_DECIMALS = int(META["slack_decimals"])

COMBINADA = "Regra + modelo"
REGRA = "Regra de negócio"
MODELO = "Modelo"
ACASO = "Acaso (referência)"
STRATEGIES = [COMBINADA, REGRA, MODELO]

REQUIRED = {"order_id", "dia", "score_modelo", "score_regra", "route_n_orders_all",
            "promised_slack_days_all", "atraso", "ordem_original"}
assert REQUIRED.issubset(DATA.columns), f"Faltam colunas no CSV: {REQUIRED - set(DATA.columns)}"
assert DATA.order_id.is_unique and len(DATA) == META["rows"]
assert DATA.atraso.isin([0, 1]).all()
assert DATA[["score_modelo", "score_regra", "route_n_orders_all"]].notna().all().all()


def lugares(batch):
    """Acrescenta ao lote do dia o lugar na regra, o lugar no modelo e o lugar que conta.

    As duas listas contêm todas as encomendas do dia. Encomendas com o mesmo valor
    partilham o lugar (o menor). Conta o lugar da regra quando a rota tem pelo menos
    MIN_ROUTE_HISTORY entregas anteriores; caso contrário, conta o lugar do modelo.
    O lugar na regra usa a folga arredondada a SLACK_DECIMALS casas decimais, a precisão mostrada na lista.
    """
    batch = batch.copy()
    batch["historico_suficiente"] = batch.route_n_orders_all >= MIN_ROUTE_HISTORY
    batch["lugar_regra"] = batch.score_regra.round(SLACK_DECIMALS).rank(ascending=False, method="min").astype(int)
    batch["lugar_modelo"] = batch.score_modelo.rank(ascending=False, method="min").astype(int)
    batch["lugar_conta"] = batch.lugar_regra.where(batch.historico_suficiente, batch.lugar_modelo)
    batch["base"] = batch.historico_suficiente.map({True: "regra", False: "modelo"})
    return batch


def ranked(day, strategy, data=None):
    source = DATA if data is None else data
    if day not in set(source.dia):
        raise ValueError("Escolha uma data da demonstração.")
    if strategy not in STRATEGIES + [ACASO]:
        raise ValueError("Estratégia desconhecida.")
    batch = lugares(source[source.dia.eq(day)])
    if strategy == ACASO:
        batch["_random"] = batch.order_id.map(lambda x: hashlib.sha256(("42:" + x).encode()).hexdigest())
        return batch.sort_values(["_random", "ordem_original"], kind="stable")
    if strategy == COMBINADA:
        # Menor lugar primeiro; em empate (mesma folga à centésima de dia), decide o score do modelo; depois, a ordem original.
        return batch.sort_values(["lugar_conta", "score_modelo", "ordem_original"],
                                 ascending=[True, False, True], kind="stable")
    # Regra e modelo puros, tal como avaliados no notebook.
    field = "score_modelo" if strategy == MODELO else "score_regra"
    return batch.sort_values([field, "ordem_original"], ascending=[False, True], kind="stable")


def selection(day, k, strategy, data=None):
    k = int(k)
    if not 1 <= k <= 50:
        raise ValueError("A capacidade deve estar entre 1 e 50 encomendas.")
    return ranked(day, strategy, data).head(k)


def compare(day, k):
    batch = DATA[DATA.dia.eq(day)]
    total_late = int(batch.atraso.sum())
    rows = []
    for strategy in STRATEGIES + [ACASO]:
        top = selection(day, k, strategy)
        hits = int(top.atraso.sum())
        rows.append({"Estratégia": strategy, "Selecionadas": len(top), "Atrasos identificados": hits,
                     "Precision@k (%)": round(100 * hits / len(top), 1),
                     "Recall@k (%)": round(100 * hits / total_late, 1) if total_late else None})
    return pd.DataFrame(rows), total_late
