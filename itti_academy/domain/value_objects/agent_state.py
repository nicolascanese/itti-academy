"""Agent state value objects for LangGraph integration."""

from typing import Dict, List, Optional, TypedDict


class UserState(TypedDict, total=False):
    """Estado general del agente para LangGraph compatibility."""

    id_user: str
    id_conversacion: str
    input_usuario: str  # List[Any] = None
    intencion: Optional[str]
    mensajes_previos: Optional[List[Dict[str, str]]]
    fecha_inicio: Optional[str]
    # Claves opcionales usadas en los nodos
    next_node: Optional[str]
    next_node_sub: Optional[str]
    conversation_status: Optional[str]
    saludo_mostrado: Optional[bool]
    error: Optional[str]
    # Puedes agregar más claves opcionales según lo que usen los nodos
