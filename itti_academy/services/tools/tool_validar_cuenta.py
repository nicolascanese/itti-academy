"""Herramienta para validar si un usuario tiene cuenta en ueno Casa de Bolsa."""

from typing import Any, Dict

try:  # pragma: no cover - optional dependency
    import pandas as pd
except ModuleNotFoundError:  # pragma: no cover
    pd = None

from langchain.tools import tool

from itti_academy.infrastructure.config.settings import DATA_PATH


@tool("validar_cuenta")
def verify_account(id_user: int) -> Dict[str, Any]:
    """Valida si un usuario tiene cuenta en ueno Casa de Bolsa."""

    if pd is None:
        return {
            "id_user": id_user,
            "account": False,
            "money_guarani": 0.0,
            "money_usd": 0.0,
            "points": 0,
        }

    df_clientes = pd.read_csv(f"{DATA_PATH}/clientes_dummy.csv")
    df_clientes["id_user"] = df_clientes["id_user"].astype(str)
    cliente = df_clientes[df_clientes["id_user"] == str(id_user)]

    if not cliente.empty:
        row = cliente.iloc[0]
        return {
            "id_user": int(row["id_user"]),
            "account": row["account"] in [True, "True", 1, "1"],
            "money_guarani": float(row["money_guarani"]),
            "money_usd": float(row["money_usd"]),
            "points": row.get("points", 0),
        }

    return {
        "id_user": id_user,
        "account": False,
        "money_guarani": 0.0,
        "money_usd": 0.0,
        "points": 0,
    }
