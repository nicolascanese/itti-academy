"""Utilidades generales para el agente y procesamiento de intenciones."""

from typing import Any, Literal, Tuple, get_args

from pydantic import BaseModel, Field

from itti_academy.domain.value_objects.conversation import (
    VALID_INTENTIONS,
    VALID_INTENTIONS_DEMO,
)


def pintar_grafo(app: Any, pintar: bool = False) -> None:
    """Dibuja y guarda el grafo del agente si pintar=True."""

    if pintar:
        graph = app.get_graph(xray=True)
        png_bytes = graph.draw_mermaid_png()
        with open("grafo.png", "wb") as f:
            f.write(png_bytes)
        print("Grafo creado y guardado")

    return None


def generar_bloque_intenciones(nodos_descripcion: dict) -> str:
    """Genera un bloque de texto con las intenciones y sus descripciones."""

    return "\n".join(
        f"{i+1}. {nodo} → {descripcion}"
        for i, (nodo, descripcion) in enumerate(
            zip(
                list(nodos_descripcion["nodos"]), list(nodos_descripcion["descripcion"])
            )
        )
    )


intenciones = VALID_INTENTIONS.get("nodos")
descripcion = generar_bloque_intenciones(VALID_INTENTIONS)

if intenciones:
    IntencionUsuario = type(
        "IntencionUsuario",
        (BaseModel,),
        {
            "__annotations__": {"intencion": Literal[*(tuple(intenciones))]},
            "intencion": Field(
                ...,
                description=(
                    "Intención detectada del usuario. Valores posibles: " + descripcion
                ),
            ),
        },
    )
else:
    IntencionUsuario = type(
        "IntencionUsuario",
        (BaseModel,),
        {
            "__annotations__": {"intencion": str},
            "intencion": Field(
                ...,
                description=(
                    "Intención detectada del usuario. Valores posibles: " + descripcion
                ),
            ),
        },
    )


intenciones_demo = VALID_INTENTIONS_DEMO.get("nodos")
descripcion_demo = generar_bloque_intenciones(VALID_INTENTIONS_DEMO)

if intenciones_demo:
    IntencionUsuarioDemo = type(
        "IntencionUsuarioDemo",
        (BaseModel,),
        {
            "__annotations__": {"intencion": Literal[*(tuple(intenciones_demo))]},
            "intencion": Field(
                ...,
                description=(
                    "Intención detectada del usuario. Valores posibles: "
                    + descripcion_demo
                ),
            ),
        },
    )
else:
    IntencionUsuarioDemo = type(
        "IntencionUsuarioDemo",
        (BaseModel,),
        {
            "__annotations__": {"intencion": str},
            "intencion": Field(
                ...,
                description=(
                    "Intención detectada del usuario. Valores posibles: "
                    + descripcion_demo
                ),
            ),
        },
    )
