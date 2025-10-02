"""Nodo analista para el flujo de perfilamiento de itti_academy."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from itti_academy.agents.nodos.base_nodo import NodoBase
from itti_academy.domain.value_objects.agent_state import UserState, apply_state_defaults
from itti_academy.infrastructure.config.settings import DATA_PATH


class NodoAnalista(NodoBase):
    """Genera recomendaciones de carreras a partir de las puntuaciones acumuladas."""

    def __init__(self, carreras_path: Optional[Path] = None) -> None:
        super().__init__(nombre="analista")
        data_root = Path(DATA_PATH)
        default_path = carreras_path or (data_root / "Documentos" / "carreras_academy.json")
        self.carreras_catalogo = self._load_carreras(default_path)

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        self.log("Processing analista node")

        user_state: UserState = apply_state_defaults(state)  # type: ignore[assignment]
        puntuaciones = user_state.get("puntuaciones_acumuladas") or []
        aggregated = self._agrupar_puntuaciones(puntuaciones)
        vector_usuario = self._calcular_vector_usuario(aggregated)

        top_recomendaciones: List[Dict[str, Any]] = []
        if vector_usuario:
            top_recomendaciones = self._calcular_recomendaciones(vector_usuario)

        analysis_path: Optional[str] = None
        if vector_usuario or top_recomendaciones:
            analysis_payload = self._build_analysis_payload(
                state=user_state,
                vector_usuario=vector_usuario,
                top_recomendaciones=top_recomendaciones,
                puntuaciones=puntuaciones,
            )
            analysis_path = self._persist_analysis(analysis_payload)

        response = self._formatear_respuesta(top_recomendaciones)
        mensajes_previos: List[Dict[str, str]] = list(user_state.get("mensajes_previos") or [])
        mensajes_previos.append({"role": "assistant", "content": response})

        return {
            **user_state,
            "mensajes_previos": mensajes_previos,
            "evaluation_complete": True,
            "agent_recommendations": response,
            "ready_for_analysis": False,
            "vector_usuario": vector_usuario or None,
            "top_carreras_recomendadas": top_recomendaciones or None,
            "analysis_result_path": analysis_path,
            "next_node": None,
        }

    # ------------------------------------------------------------------
    # Carga de catálogo
    # ------------------------------------------------------------------
    def _load_carreras(self, path: Path) -> List[Dict[str, Any]]:
        for candidate in self._candidate_paths(path, filename="carreras_academy.json"):
            try:
                if candidate.exists():
                    with candidate.open("r", encoding="utf-8") as handle:
                        data = json.load(handle)
                    if isinstance(data, list):
                        self.log(f"Catálogo de carreras cargado desde {candidate.resolve()}")
                        return data
            except Exception as exc:  # pragma: no cover - defensivo
                self.log(f"Error cargando carreras desde {candidate}: {exc}", level="error")
        self.log(
            "No se pudo cargar el catálogo de carreras. Verifica data/Documentos/carreras_academy.json",
            level="error",
        )
        return []

    def _candidate_paths(self, original: Path, filename: str) -> List[Path]:
        paths: List[Path] = []
        target = original
        if not target.name:
            target = target / filename
        bases = [target]
        if not target.is_absolute():
            bases.extend(
                [
                    Path.cwd() / target,
                    Path(__file__).resolve().parents[5] / target,
                    Path("data/Documentos") / filename,
                    Path.cwd() / "data/Documentos" / filename,
                    Path(__file__).resolve().parents[5] / "data/Documentos" / filename,
                ]
            )
        else:
            bases.append(target)
        seen = set()
        unique: List[Path] = []
        for candidate in bases:
            resolved = candidate.resolve() if not candidate.is_absolute() else candidate
            if resolved in seen:
                continue
            seen.add(resolved)
            unique.append(resolved)
        return unique

    # ------------------------------------------------------------------
    # Lógica de scoring
    # ------------------------------------------------------------------
    def _agrupar_puntuaciones(self, puntuaciones: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        agrupado: Dict[str, List[float]] = {}
        for registro in puntuaciones:
            if not isinstance(registro, dict):
                continue
            items = registro.items()
            if "scores" in registro and isinstance(registro["scores"], dict):
                items = registro["scores"].items()
            for tag, valor in items:
                if tag == "question_id":
                    continue
                try:
                    numero = float(valor)
                except (TypeError, ValueError):
                    continue
                agrupado.setdefault(tag, []).append(numero)
        return agrupado

    def _calcular_vector_usuario(self, agrupado: Dict[str, List[float]]) -> Dict[str, float]:
        vector: Dict[str, float] = {}
        for tag, valores in agrupado.items():
            if not valores:
                continue
            promedio = float(np.mean(valores))
            vector[tag] = promedio
        return vector

    def _calcular_recomendaciones(self, vector_usuario: Dict[str, float]) -> List[Dict[str, Any]]:
        recomendaciones: List[Dict[str, Any]] = []
        for carrera in self.carreras_catalogo:
            nombre = carrera.get("carrera")
            vector_carrera = carrera.get("vector") or {}
            if not isinstance(vector_carrera, dict) or not nombre:
                continue
            vector_carrera_float = {k: float(v) for k, v in vector_carrera.items()}
            similitud = self._similitud_coseno(vector_usuario, vector_carrera_float)
            score = max(similitud, 0.0) * 100.0
            recomendaciones.append({
                "carrera": nombre,
                "score": score,
            })
        recomendaciones.sort(key=lambda item: item["score"], reverse=True)
        return recomendaciones[:3]

    def _similitud_coseno(
        self,
        usuario: Dict[str, float],
        carrera: Dict[str, float],
    ) -> float:
        if not usuario or not carrera:
            return 0.0
        tags = sorted(set(usuario.keys()) | set(carrera.keys()))
        if not tags:
            return 0.0
        usuario_vec = np.array([usuario.get(tag, 0.0) for tag in tags], dtype=float)
        carrera_vec = np.array([carrera.get(tag, 0.0) for tag in tags], dtype=float)
        usuario_norm = np.linalg.norm(usuario_vec)
        carrera_norm = np.linalg.norm(carrera_vec)
        if usuario_norm == 0.0 or carrera_norm == 0.0:
            return 0.0
        return float(np.dot(usuario_vec, carrera_vec) / (usuario_norm * carrera_norm))

    def _formatear_respuesta(self, recomendaciones: List[Dict[str, Any]]) -> str:
        if not recomendaciones:
            return "No pude generar recomendaciones con la información disponible."
        lineas = ["Top carreras sugeridas:"]
        for indice, recomendacion in enumerate(recomendaciones, start=1):
            lineas.append(
                f"{indice}. {recomendacion['carrera']} - {recomendacion['score']:.1f}% de afinidad"
            )
        return "\n".join(lineas)

    def _build_analysis_payload(
        self,
        state: UserState,
        vector_usuario: Dict[str, float],
        top_recomendaciones: List[Dict[str, Any]],
        puntuaciones: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        return {
            "id_user": state.get("id_user"),
            "session_id": state.get("id_conversacion"),
            "created_at": datetime.utcnow().isoformat(),
            "vector_usuario": vector_usuario,
            "top_carreras": top_recomendaciones,
            "puntuaciones": puntuaciones,
            "interview_summary_path": state.get("interview_summary_path"),
        }

    def _persist_analysis(self, payload: Dict[str, Any]) -> str:
        base_dir = Path(DATA_PATH) / "analisis"
        base_dir.mkdir(parents=True, exist_ok=True)
        user_id = payload.get("id_user") or "unknown"
        session_id = payload.get("session_id") or "session"
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        filename = f"{user_id}_{session_id}_{timestamp}_analysis.json"
        path = base_dir / filename
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        return str(path)

