from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(order=True)
class Evento:
    """Suceso de la cola: hora, nombre y funcion que cambia el estado."""

    tiempo_ejecucion: float  # Prioridad en la cola (menor t = se ejecuta antes)
    nombre: str = field(compare=False)
    callback: Callable[..., Any] = field(compare=False)
    kwargs: dict[str, Any] = field(default_factory=dict, compare=False)

    def ejecutar(self) -> Any:
        """Llama a la funcion del suceso con los argumentos guardados."""
        return self.callback(**self.kwargs)