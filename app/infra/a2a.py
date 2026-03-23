from typing import Callable, Dict, Any
from app.models import A2AMessage


class LocalA2ABus:
    """
    A small local A2A-style message bus.
    Explicit agent roles are preserved through named handlers and message envelopes.
    """

    def __init__(self) -> None:
        self.handlers: Dict[str, Callable[[A2AMessage], Dict[str, Any]]] = {}

    def register(self, agent_name: str, handler: Callable[[A2AMessage], Dict[str, Any]]) -> None:
        self.handlers[agent_name] = handler

    def send(self, msg: A2AMessage) -> Dict[str, Any]:
        if msg.to_agent not in self.handlers:
            raise ValueError(f"No registered A2A handler for agent '{msg.to_agent}'")
        return self.handlers[msg.to_agent](msg)