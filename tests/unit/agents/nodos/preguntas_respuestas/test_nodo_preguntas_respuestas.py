import json
from pathlib import Path
from typing import Any, Iterable

import pytest

from itti_academy.agents.nodos.preguntas_respuestas.nodo_preguntas_respuestas import (
    NodoPreguntasRespuestas,
)


class FakeLLM:
    def __init__(self, payload: str) -> None:
        self.payload = payload
        self.prompts: list[str] = []

    def invoke(self, prompt: str) -> Any:  # noqa: D401 - firma compatible con LangChain
        self.prompts.append(prompt)

        class Result:
            def __init__(self, content: str) -> None:
                self.content = content

        return Result(self.payload)


@pytest.fixture()
def dataset_file(tmp_path: Path) -> Path:
    path = tmp_path / "banco.json"
    data = {
        "id_cuestionario": "demo",
        "titulo": "Titulo demo",
        "descripcion": "Cuestionario demo",
        "preguntas": [
            {
                "id": "Q1",
                "dimension": "tema",
                "pregunta": "Pregunta original 1?",
                "respuestas": [
                    {"id": "A", "texto": "Opcion A"},
                    {"id": "B", "texto": "Opcion B"},
                ],
            },
            {
                "id": "Q2",
                "dimension": "tema",
                "pregunta": "Pregunta original 2?",
                "respuestas": [
                    {"id": "A", "texto": "Opcion 1"},
                    {"id": "B", "texto": "Opcion 2"},
                ],
            },
            {
                "id": "Q3",
                "dimension": "tema",
                "pregunta": "Pregunta original 3?",
                "respuestas": [
                    {"id": "A", "texto": "Respuesta 1"},
                    {"id": "B", "texto": "Respuesta 2"},
                ],
            },
        ],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture()
def tones_file(tmp_path: Path) -> Path:
    path = tmp_path / "tonos.json"
    data = {
        "personas_entrevistador": [
            {
                "id_persona": "sabio",
                "nombre_personaje": "Sabio",
                "estilo_y_prompt": "Usa un tono reflexivo y calmado.",
            },
            {
                "id_persona": "filosofo",
                "nombre_personaje": "Filósofo",
                "estilo_y_prompt": "Tono introspectivo y metafórico.",
            },
        ]
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture()
def output_dir(tmp_path: Path) -> Path:
    out = tmp_path / "salida"
    out.mkdir(exist_ok=True)
    return out


def build_llm_response(preguntas: Iterable[dict[str, Any]]) -> str:
    return json.dumps(
        {
            "id_cuestionario": "demo",
            "titulo": "Titulo transformado",
            "descripcion": "Descripcion transformada",
            "preguntas": list(preguntas),
        }
    )


def test_process_subset_with_tone(dataset_file: Path, tones_file: Path, output_dir: Path) -> None:
    llm_payload = build_llm_response(
        [
            {
                "id": "Q1",
                "pregunta": "Pregunta Q1 parafraseada",
                "respuestas": [
                    {"id": "A", "texto": "Opcion A adaptada"},
                    {"id": "B", "texto": "Opcion B adaptada"},
                ],
            },
            {
                "id": "Q3",
                "pregunta": "Pregunta Q3 parafraseada",
                "respuestas": [
                    {"id": "A", "texto": "Respuesta 1 adaptada"},
                    {"id": "B", "texto": "Respuesta 2 adaptada"},
                ],
            },
        ]
    )
    node = NodoPreguntasRespuestas(
        FakeLLM(llm_payload),
        dataset_path=dataset_file,
        output_dir=output_dir,
        tonos_path=tones_file,
    )

    result = node.process({"id_cuestionario": "demo", "tono": "filosofo", "preguntas": [1, "Q3"]})

    assert result["paraphrase_status"] == "completed"
    assert result["tono_utilizado"] == "filosofo"
    assert result["preguntas_generadas"] == ["Q1", "Q3"]

    payload = result["paraphrased_questionnaire"]
    assert payload["preguntas"][0]["id"] == "Q1"
    assert payload["preguntas"][1]["id"] == "Q3"
    assert payload["preguntas"][0]["pregunta_original"] == "Pregunta original 1?"
    assert payload["preguntas"][0]["respuestas"][0]["texto_original"] == "Opcion A"
    assert payload["preguntas"][0]["respuestas"][0]["texto"] == "Opcion A adaptada"
    assert payload["tono_utilizado"] == "filosofo"

    saved_path = Path(result["paraphrased_path"])
    assert saved_path.exists()
    saved_payload = json.loads(saved_path.read_text(encoding="utf-8"))
    assert saved_payload["preguntas_generadas"] == ["Q1", "Q3"]


def test_process_unknown_tone_uses_default(dataset_file: Path, tones_file: Path, output_dir: Path) -> None:
    llm_payload = build_llm_response(
        [
            {
                "id": "Q1",
                "pregunta": "Pregunta Q1",
                "respuestas": [
                    {"id": "A", "texto": "Opcion A"},
                    {"id": "B", "texto": "Opcion B"},
                ],
            },
            {
                "id": "Q2",
                "pregunta": "Pregunta Q2",
                "respuestas": [
                    {"id": "A", "texto": "Opcion 1"},
                    {"id": "B", "texto": "Opcion 2"},
                ],
            },
            {
                "id": "Q3",
                "pregunta": "Pregunta Q3",
                "respuestas": [
                    {"id": "A", "texto": "Respuesta 1"},
                    {"id": "B", "texto": "Respuesta 2"},
                ],
            },
        ]
    )
    node = NodoPreguntasRespuestas(
        FakeLLM(llm_payload),
        dataset_path=dataset_file,
        output_dir=output_dir,
        tonos_path=tones_file,
    )

    result = node.process({"tono": "misterioso"})

    assert result["paraphrase_status"] == "completed"
    assert result["tono_utilizado"] == "sabio"
    payload = result["paraphrased_questionnaire"]
    assert payload["tono_utilizado"] == "sabio"


def test_process_invalid_question(dataset_file: Path, tones_file: Path, output_dir: Path) -> None:
    node = NodoPreguntasRespuestas(
        FakeLLM("{}"),
        dataset_path=dataset_file,
        output_dir=output_dir,
        tonos_path=tones_file,
    )

    result = node.process({"preguntas": [4]})

    assert result["paraphrase_status"] == "error"
    assert "fuera de rango" in result.get("paraphrase_error", "")
    assert not result.get("paraphrased_path")
