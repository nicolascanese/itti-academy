import json
import time
from pathlib import Path
from typing import Iterable, List, Optional

from itti_academy.agents.nodos.preguntas_respuestas.nodo_preguntas_respuestas import (
    NodoPreguntasRespuestas,
)


DEMO_DATASET = Path("data/Documentos/preguntas_respuestas_demo.json")


class FakeLLM:
    """Simula una respuesta inmediata del LLM con un payload pre-generado."""

    def __init__(self, payload: str) -> None:
        self.payload = payload
        self.prompts: list[str] = []

    def invoke(self, prompt: str):  # firma compatible con LangChain
        self.prompts.append(prompt)

        class Result:
            def __init__(self, content: str) -> None:
                self.content = content

        return Result(self.payload)


def ensure_demo_dataset(path: Path) -> None:
    if path.exists():
        return
    preguntas = []
    for idx in range(1, 11):
        pregunta_id = f"Q{idx:02d}"
        preguntas.append(
            {
                "id": pregunta_id,
                "dimension": "dimension_demo",
                "pregunta": f"Pregunta demo   {idx}?",
                "respuestas": [
                    {"id": "A", "texto": f"Respuest ademo {idx}"},
                    {"id": "B", "texto": f"Respuesta demo {idx}"},
                    {"id": "C", "texto": f"Respuesta demo {idx}"},
                ],
            }
        )
    data = {
        "id_cuestionario": "demo_latency",
        "titulo": "Cuestionario Demo Latency",
        "descripcion": "Banco de preguntas ficticio para pruebas de latencia",
        "preguntas": preguntas,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def build_fake_payload(bank: dict, ids: Optional[List[str]]) -> str:
    preguntas_fuente = bank.get("preguntas", [])
    if ids:
        mapping = {str(item.get("id")): item for item in preguntas_fuente}
        seleccionadas = [mapping[qid] for qid in ids if qid in mapping]
    else:
        seleccionadas = preguntas_fuente

    preguntas = []
    for pregunta in seleccionadas:
        respuestas = [
            {
                "id": respuesta.get("id"),
                "texto": f"{respuesta.get('texto', '')} (demo)",
            }
            for respuesta in pregunta.get("respuestas", [])
        ]
        preguntas.append(
            {
                "id": pregunta.get("id"),
                "pregunta": f"{pregunta.get('pregunta', '')} (demo)",
                "respuestas": respuestas,
            }
        )
    payload = {
        "id_cuestionario": bank.get("id_cuestionario"),
        "titulo": f"{bank.get('titulo', '')} (demo)",
        "descripcion": f"{bank.get('descripcion', '')} (demo)",
        "preguntas": preguntas,
    }
    return json.dumps(payload)


def medir_latencia(
    dataset_path: Path,
    tono: str = "filosofo",
    preguntas: Optional[Iterable[str]] = None,
) -> None:
    bank = json.loads(dataset_path.read_text(encoding="utf-8"))
    preguntas_ids = list(preguntas) if preguntas else None
    fake_output = build_fake_payload(bank, preguntas_ids)

    nodo = NodoPreguntasRespuestas(
        FakeLLM(fake_output),
        dataset_path=dataset_path,
    )

    state = {"tono": tono}
    if preguntas_ids:
        state["preguntas"] = list(preguntas_ids)

    start = time.perf_counter()
    result = nodo.process(state)
    elapsed = time.perf_counter() - start

    print("Latencia (FakeLLM): {:.4f} s".format(elapsed))
    print("Estado:", result.get("paraphrase_status"))
    print("Preguntas generadas:", result.get("preguntas_generadas"))


if __name__ == "__main__":
    ensure_demo_dataset(DEMO_DATASET)

    print("--- Latencia con todas las preguntas ---")
    medir_latencia(DEMO_DATASET, tono="filosofo")

    print("\n--- Latencia con subset (Q01, Q02, Q03) ---")
    medir_latencia(DEMO_DATASET, tono="entrenador", preguntas=["Q01", "Q02", "Q03"])
