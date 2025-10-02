import sys
from pathlib import Path
from itertools import count

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

"""CLI manual para conversar con el agente desde la carpeta tests."""

from itti_academy.application.use_cases.invoke_agent import InvokeAgentUseCase


def main() -> None:
    """Permite chatear rápidamente con el grafo sin lanzar UI externa."""

    use_case = InvokeAgentUseCase()
    print("Chat interactivo con itti_academy. Escribí 'salir' para terminar.\n")

    user_id = "tester"
    conversation_id = "conv-cli"
    state = None

    for turn in count(1):
        user_message = input(f"[Usuario #{turn}]: ").strip()
        if user_message.lower() in {"salir", "exit", "quit"}:
            print("Hasta luego 👋")
            break

        respuesta, state = use_case.invoke(
            user_id=user_id,
            conversation_id=conversation_id,
            message=user_message,
            state=state,
        )
        print(f"[Agente]: {respuesta}\n")


if __name__ == "__main__":
    main()
