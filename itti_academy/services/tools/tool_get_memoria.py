"""Herramienta para obtener memorias/resúmenes de usuario."""

import glob
import json
import os
from typing import Any, List

from langchain_core.tools import tool

from itti_academy.infrastructure.config.settings import MEMORY_PATH


@tool
def get_memoria(id_user: str) -> List[Any]:
    """Lee las memorias o resúmenes que tengamos de ese usuario."""
    numero = str(id_user)
    ruta = MEMORY_PATH

    # Buscar todos los JSON en la ruta que contengan ese número
    archivos = glob.glob(os.path.join(ruta, f"*{numero}*.json"))

    if not archivos:
        return ["Sin información previa de la persona usuaria."]

    # Lista para guardar los resúmenes
    resumenes = []

    for archivo in archivos:
        try:
            with open(archivo, "r", encoding="utf-8") as f:
                data = json.load(f)
                resumenes.append(data["resumen"])
        except Exception as e:  # noqa: BLE001
            print(f"Error leyendo {archivo}: {e}")

    return resumenes
