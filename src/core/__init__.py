"""Reexporta tres funciones de fisica. La ventana importa physics.py directo."""

from src.core.physics import (
    calculate_keff,
    calculate_thermodynamics,
    simulate_neutron_batch,
)

__all__ = ["calculate_keff", "calculate_thermodynamics", "simulate_neutron_batch"]
