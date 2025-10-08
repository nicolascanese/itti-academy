"""Nodo para generar preguntas y opciones parafraseadas a partir de un banco canonico."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.agents.nodos.prompt_manager import load_prompt
from itti_academy.infrastructure.config.settings import DATA_PATH


class NodoPreguntasRespuestas(NodoBase):
    """Genera un set de preguntas multiopcion parafraseadas para consumo del front."""

    def __init__(
        self,
        llm_model: Any,
        dataset_path: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        tonos_path: Optional[Path] = None,
    ) -> None:
        super().__init__(
            nombre="preguntas_respuestas",
            prompt="prompt_preguntas_respuestas",
            llm=llm_model,
        )
        data_root = Path(DATA_PATH)
        self.dataset_path = (
            Path(dataset_path)
            if dataset_path is not None
            else data_root / "Documentos" / "preguntas_respuestas_base.json"
        )
        self.dataset = self._load_dataset(self.dataset_path)

        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else data_root / "Documentos" / "paraphrased_questionnaires"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.tonos = self._load_tonos(
            Path(tonos_path) if tonos_path is not None else data_root / "Documentos" / "tonos_entrevistador.json"
        )
        if not self.tonos:
            raise ValueError("No se pudieron cargar los tonos del entrevistador")
        self.default_tono = next(iter(self.tonos.keys()))

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------
    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        self.log("Processing preguntas_respuestas node")
        working_state: Dict[str, Any] = dict(state)

        try:
            id_cuestionario = self._resolve_id_cuestionario(working_state)
            cuestionario = self._select_questionnaire(id_cuestionario)
            if cuestionario is None:
                raise ValueError(
                    f"No se encontro el cuestionario '{id_cuestionario}' en {self.dataset_path.resolve()}"
                )

            tono_id, tono_info = self._resolve_tono(working_state.get("tono"))
            preguntas_solicitadas, preguntas_fuente = self._select_preguntas(
                cuestionario.get("preguntas") or [], working_state.get("preguntas")
            )
            if not preguntas_fuente:
                raise ValueError("No se encontraron preguntas para procesar")

            prompt_texto = self._build_prompt_texto(
                cuestionario=cuestionario,
                preguntas=preguntas_fuente,
                tono_info=tono_info,
            )
            raw_output = self._call_llm(prompt_texto)
            paraphrased_payload = self._parse_llm_output(raw_output, preguntas_fuente, cuestionario)

            generated_at = datetime.utcnow().isoformat()
            paraphrased_payload["generated_at"] = generated_at
            paraphrased_payload["tono_utilizado"] = tono_id
            paraphrased_payload["preguntas_generadas"] = [item["id"] for item in preguntas_fuente]

            filename_path = self._persist_paraphrased_payload(
                id_cuestionario, tono_id, paraphrased_payload
            )

            working_state.update(
                {
                    "id_cuestionario": id_cuestionario,
                    "tono_utilizado": tono_id,
                    "preguntas_generadas": paraphrased_payload["preguntas_generadas"],
                    "paraphrase_status": "completed",
                    "paraphrased_questionnaire": paraphrased_payload,
                    "paraphrased_at": generated_at,
                    "paraphrased_path": filename_path,
                    "next_node": None,
                }
            )
            return working_state
        except Exception as exc:  # pragma: no cover - salvaguarda
            self.log(f"Error generando preguntas parafraseadas: {exc}", level="error")
            working_state.update(
                {
                    "paraphrase_status": "error",
                    "paraphrase_error": str(exc),
                    "next_node": None,
                }
            )
            return working_state

    # ------------------------------------------------------------------
    # Helpers de dataset
    # ------------------------------------------------------------------
    def _load_dataset(self, path: Path) -> Dict[str, Any]:
        if not path.exists():
            raise FileNotFoundError(
                f"No se encontro el banco de preguntas en {path.resolve()}"
            )
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)

        if "preguntas" in raw:
            raw["id_cuestionario"] = raw.get("id_cuestionario") or "default"
            return raw

        cuestionarios = raw.get("cuestionarios")
        if isinstance(cuestionarios, list) and cuestionarios:
            return {
                "cuestionarios": cuestionarios,
                "default_id_cuestionario": raw.get("default_id_cuestionario"),
            }
        raise ValueError("El archivo de preguntas no tiene una estructura soportada.")

    def _load_tonos(self, path: Path) -> Dict[str, Dict[str, str]]:
        if not path.exists():
            self.log(f"Archivo de tonos no encontrado en {path}", level="warning")
            return {}
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        personas = data.get("personas_entrevistador")
        if not isinstance(personas, list):
            return {}
        tonos: Dict[str, Dict[str, str]] = {}
        for persona in personas:
            if not isinstance(persona, dict):
                continue
            tono_id = str(persona.get("id_persona") or "").strip().lower()
            if not tono_id:
                continue
            tonos[tono_id] = {
                "nombre": persona.get("nombre_personaje", tono_id),
                "instrucciones": persona.get("estilo_y_prompt", ""),
                "ejemplo": persona.get("ejemplo_pregunta_parafraseada", ""),
            }
        return tonos

    def _resolve_id_cuestionario(self, state: Dict[str, Any]) -> str:
        if state.get("id_cuestionario"):
            return str(state["id_cuestionario"]).strip()
        if "id_cuestionario" in self.dataset and self.dataset["id_cuestionario"]:
            return str(self.dataset["id_cuestionario"]).strip()
        default_id = self.dataset.get("default_id_cuestionario") or "default"
        return str(default_id)

    def _resolve_tono(self, tone_input: Optional[str]) -> Tuple[str, Dict[str, str]]:
        tone_key = (tone_input or "").strip().lower()
        if tone_key and tone_key in self.tonos:
            return tone_key, self.tonos[tone_key]
        if tone_key and tone_key not in self.tonos:
            self.log(f"Tono '{tone_key}' no encontrado, usando '{self.default_tono}'", level="warning")
        return self.default_tono, self.tonos[self.default_tono]

    def _select_questionnaire(self, id_cuestionario: str) -> Optional[Dict[str, Any]]:
        if "preguntas" in self.dataset:
            if id_cuestionario in (self.dataset.get("id_cuestionario"), "default"):
                return {
                    "id_cuestionario": self.dataset.get("id_cuestionario", "default"),
                    "titulo": self.dataset.get("titulo"),
                    "descripcion": self.dataset.get("descripcion"),
                    "preguntas": list(self.dataset.get("preguntas") or []),
                }
            return None

        cuestionarios = self.dataset.get("cuestionarios")
        if isinstance(cuestionarios, list):
            for item in cuestionarios:
                if not isinstance(item, dict):
                    continue
                candidate_id = item.get("id_cuestionario") or item.get("id")
                if candidate_id and str(candidate_id) == id_cuestionario:
                    return {
                        "id_cuestionario": str(candidate_id),
                        "titulo": item.get("titulo"),
                        "descripcion": item.get("descripcion"),
                        "preguntas": list(item.get("preguntas") or []),
                    }
        return None

    def _select_preguntas(
        self,
        preguntas_disponibles: Iterable[Dict[str, Any]],
        solicitudes: Optional[Iterable[Any]],
    ) -> Tuple[List[str], List[Dict[str, Any]]]:
        preguntas_lista = list(preguntas_disponibles)
        if not preguntas_lista:
            return [], []

        if not solicitudes:
            return [q.get("id", "") for q in preguntas_lista], preguntas_lista

        id_map = {str(q.get("id")): q for q in preguntas_lista if q.get("id")}
        seleccionadas: List[Dict[str, Any]] = []
        ids: List[str] = []
        for item in solicitudes:
            if isinstance(item, int):
                idx = item - 1
                if idx < 0 or idx >= len(preguntas_lista):
                    raise ValueError(f"Indice de pregunta fuera de rango: {item}")
                pregunta = preguntas_lista[idx]
            else:
                pregunta_id = str(item).strip()
                if pregunta_id not in id_map:
                    raise ValueError(f"ID de pregunta desconocido: {pregunta_id}")
                pregunta = id_map[pregunta_id]
            pregunta_id = str(pregunta.get("id"))
            seleccionadas.append(pregunta)
            ids.append(pregunta_id)
        return ids, seleccionadas

    # ------------------------------------------------------------------
    # LLM helpers
    # ------------------------------------------------------------------
    def _build_prompt_texto(
        self,
        cuestionario: Dict[str, Any],
        preguntas: Iterable[Dict[str, Any]],
        tono_info: Dict[str, str],
    ) -> str:
        template = load_prompt(self.prompt or "")

        payload: List[Dict[str, Any]] = []
        for pregunta in preguntas:
            if not isinstance(pregunta, dict):
                continue
            respuestas = [
                {"id": opt.get("id"), "texto": opt.get("texto")}
                for opt in pregunta.get("respuestas", [])
                if isinstance(opt, dict)
            ]
            payload.append(
                {
                    "id": pregunta.get("id"),
                    "dimension": pregunta.get("dimension"),
                    "pregunta": pregunta.get("pregunta"),
                    "respuestas": respuestas,
                }
            )

        return template.format(
            id_cuestionario=cuestionario.get("id_cuestionario", ""),
            titulo=cuestionario.get("titulo", ""),
            descripcion=cuestionario.get("descripcion", ""),
            tono_nombre=tono_info.get("nombre", ""),
            tono_instrucciones=tono_info.get("instrucciones", ""),
            tono_ejemplo=tono_info.get("ejemplo", ""),
            preguntas_json=json.dumps(payload, ensure_ascii=False, indent=2),
        )

    def _call_llm(self, prompt_texto: str) -> str:
        if self.llm is None:
            raise ValueError("LLM model is None in NodoPreguntasRespuestas")
        response = (
            self.llm.invoke(prompt_texto) if hasattr(self.llm, "invoke") else self.llm(prompt_texto)
        )
        content = getattr(response, "content", response)
        if not isinstance(content, str):
            raise ValueError("El LLM no devolvio una cadena de texto")
        return content

    def _parse_llm_output(
        self,
        raw_output: str,
        preguntas_fuente: Iterable[Dict[str, Any]],
        cuestionario: Dict[str, Any],
    ) -> Dict[str, Any]:
        cleaned = raw_output.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].lstrip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError("El LLM devolvio un JSON invalido") from exc

        if not isinstance(parsed, dict):
            raise ValueError("El LLM debe devolver un objeto JSON")

        preguntas_output = parsed.get("preguntas")
        if not isinstance(preguntas_output, list):
            raise ValueError("El JSON debe incluir una lista 'preguntas'")

        fuente_map = {
            str(item.get("id")): item
            for item in preguntas_fuente
            if isinstance(item, dict) and item.get("id") is not None
        }
        if len(preguntas_output) != len(fuente_map):
            raise ValueError("La cantidad de preguntas devuelta no coincide con el banco seleccionado")

        preguntas_resultado: List[Dict[str, Any]] = []
        for item in preguntas_output:
            if not isinstance(item, dict):
                raise ValueError("Cada pregunta debe ser un objeto JSON")
            pregunta_id = str(item.get("id") or "").strip()
            if pregunta_id not in fuente_map:
                raise ValueError(f"Se recibio una pregunta desconocida: '{pregunta_id or 'sin_id'}'")
            pregunta_origen = fuente_map[pregunta_id]

            texto = item.get("pregunta")
            if not isinstance(texto, str) or not texto.strip():
                raise ValueError(f"La pregunta '{pregunta_id}' no tiene texto parafraseado")

            respuestas_output = item.get("respuestas")
            if not isinstance(respuestas_output, list):
                raise ValueError(f"La pregunta '{pregunta_id}' no incluye respuestas validas")

            respuestas_origen = pregunta_origen.get("respuestas") or []
            if len(respuestas_output) != len(respuestas_origen):
                raise ValueError(
                    f"La pregunta '{pregunta_id}' no tiene la misma cantidad de respuestas"
                )

            origen_map = {
                str(opt.get("id")): opt
                for opt in respuestas_origen
                if isinstance(opt, dict) and opt.get("id") is not None
            }

            respuestas_finales: List[Dict[str, Any]] = []
            for opt in respuestas_output:
                if not isinstance(opt, dict):
                    raise ValueError(
                        f"La pregunta '{pregunta_id}' contiene una respuesta invalida"
                    )
                opt_id = str(opt.get("id") or "").strip()
                if opt_id not in origen_map:
                    raise ValueError(
                        f"La pregunta '{pregunta_id}' devolvio una respuesta desconocida"
                    )
                texto_respuesta = opt.get("texto")
                if not isinstance(texto_respuesta, str) or not texto_respuesta.strip():
                    raise ValueError(
                        f"La respuesta '{opt_id}' de la pregunta '{pregunta_id}' no tiene texto parafraseado"
                    )
                respuestas_finales.append(
                    {
                        "id": opt_id,
                        "texto": texto_respuesta.strip(),
                        "texto_original": origen_map[opt_id].get("texto"),
                    }
                )

            preguntas_resultado.append(
                {
                    "id": pregunta_id,
                    "dimension": pregunta_origen.get("dimension"),
                    "pregunta": texto.strip(),
                    "pregunta_original": pregunta_origen.get("pregunta"),
                    "respuestas": respuestas_finales,
                }
            )

        return {
            "id_cuestionario": parsed.get("id_cuestionario") or cuestionario.get("id_cuestionario"),
            "titulo": parsed.get("titulo") or cuestionario.get("titulo"),
            "descripcion": parsed.get("descripcion") or cuestionario.get("descripcion"),
            "preguntas": preguntas_resultado,
        }

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def _persist_paraphrased_payload(
        self,
        id_cuestionario: str,
        tono_id: str,
        payload: Dict[str, Any],
    ) -> str:
        safe_id = (id_cuestionario or "default").replace("/", "-").replace("\\", "-")
        safe_tono = (tono_id or "tono").replace("/", "-").replace("\\", "-")
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        filename = f"{safe_id}_{safe_tono}_{timestamp}.json"
        path = self.output_dir / filename
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        return str(path.resolve())
