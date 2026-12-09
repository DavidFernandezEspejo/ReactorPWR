"""Sorteo del lote neutronico y balance termico de referencia.

Un ciclo pide, para cada neutron del lote, una interaccion (fision, captura
o fuga) y un tiempo de vuelo exponencial. La fision cuenta 3 neutrones nuevos
y destruye el incidente. El tiempo de vuelo no entra en las probabilidades:
solo alimenta la vida media y el salto de reloj del suceso siguiente.
"""

from typing import Any

import numpy as np

_numba_njit: Any
try:
    from numba import njit as _numba_njit
except ModuleNotFoundError:
    _numba_njit = None


def jit_decorator(*args, **kwargs):
    """Aplica numba si esta instalado. Si no, deja la funcion en Python puro."""
    if _numba_njit is None:
        def _decorator(func):
            return func

        return _decorator

    return _numba_njit(*args, **kwargs)


NEUTRONS_PER_FISSION = 3
P_FISION_BASE = 0.45
P_FUGA_BASE = 0.15
P_CAPTURA_BASE = 0.35
# Vida de vuelo nominal. El suceso usa la media del lote para citar el siguiente.
NOMINAL_MEAN_FLIGHT_S = 1e-4
# Las barras transfieren probabilidad de fisión a captura (PDF: bloquear nuevas fisiones).
ROD_FISSION_SUPPRESSION = 0.90


def interaction_probabilities(
    control_rods_pct: float, scram_active: bool = False
) -> tuple[float, float, float]:
    """Devuelve (p_fision, p_captura, p_fuga) normalizadas a 1.0."""
    rod_fraction = min(1.0, max(0.0, control_rods_pct / 100.0))
    if scram_active:
        rod_fraction = 1.0

    p_fuga = P_FUGA_BASE
    p_fision = P_FISION_BASE * (1.0 - ROD_FISSION_SUPPRESSION * rod_fraction)
    p_captura = P_CAPTURA_BASE + rod_fraction * 0.15
    # Lo que se resta de fisión pasa a captura (absorción por barras).
    p_captura += P_FISION_BASE * ROD_FISSION_SUPPRESSION * rod_fraction

    total = p_fision + p_captura + p_fuga
    if total <= 0.0:
        return 0.0, 1.0, 0.0
    return p_fision / total, p_captura / total, p_fuga / total


@jit_decorator(fastmath=True)
def _simulate_neutron_batch_kernel(
    initial_neutrons: int, p_fision: float, p_fision_captura: float
) -> tuple[int, int]:
    """Un uniforme por neutron: fision (3 producidos), captura o fuga.

    El tiempo de vuelo no se sortea aqui. El generador es el de numba, distinto
    del de NumPy que usa los vuelos.
    """
    producidos = 0
    destruidos = 0

    for _ in range(initial_neutrons):
        dado = np.random.random()
        if dado < p_fision:
            producidos += NEUTRONS_PER_FISSION
            destruidos += 1
        elif dado < p_fision_captura:
            destruidos += 1
        else:
            # Fuga explícita
            destruidos += 1

    return producidos, destruidos


def simulate_neutron_batch(
    initial_neutrons: int,
    control_rods_pct: float,
    scram_active: bool = False,
    max_sample: int = 8000,
) -> tuple[int, int]:
    """Simula un lote de interacciones neutrónicas estocásticas.

    Tres salidas explícitas alineadas con la especificación:
    fisión, captura y fuga. Las barras/SCRAM reducen p_fision.

    Si la población es muy grande, muestrea hasta `max_sample` y escala
    el resultado para mantener la GUI usable.
    """
    if initial_neutrons <= 0:
        return 0, 0

    p_fision, p_captura, _p_fuga = interaction_probabilities(
        control_rods_pct, scram_active
    )
    sample = min(initial_neutrons, max_sample)
    producidos, destruidos = _simulate_neutron_batch_kernel(
        sample, p_fision, p_fision + p_captura
    )
    if sample != initial_neutrons:
        scale = initial_neutrons / sample
        producidos = round(producidos * scale)
        destruidos = round(destruidos * scale)
    return producidos, destruidos


def simulate_neutron_generation(
    initial_neutrons: int,
    control_rods_pct: float,
    scram_active: bool = False,
    mean_flight_s: float = NOMINAL_MEAN_FLIGHT_S,
    max_sample: int = 8000,
) -> tuple[int, int, float, int]:
    """Lote que actualiza el nucleo, con un tiempo de vuelo por neutron.

    Devuelve producidos, destruidos, suma de vuelos y cuantos neutrones
    representa esa suma. La vida media del paso es suma/n, no otra muestra.
    """
    if initial_neutrons <= 0:
        return 0, 0, 0.0, 0

    producidos, destruidos = simulate_neutron_batch(
        initial_neutrons,
        control_rods_pct,
        scram_active,
        max_sample,
    )
    drawn = min(initial_neutrons, max_sample)
    if drawn <= 0 or mean_flight_s <= 0.0:
        return producidos, destruidos, 0.0, 0

    flight_sum = float(np.sum(np.random.exponential(mean_flight_s, size=drawn)))
    if drawn != initial_neutrons:
        flight_sum *= initial_neutrons / drawn
    return producidos, destruidos, flight_sum, initial_neutrons


def calculate_keff(producidos: int, destruidos: int) -> float:
    """Cociente producidos / destruidos del lote. Cero si no hubo colisiones."""
    if destruidos <= 0:
        return 0.0
    return producidos / destruidos


def estimate_mean_neutron_lifetime(
    sample_size: int = 1000, mean_flight_s: float = 1e-4
) -> float:
    """Media de una muestra exponencial aparte del lote de la ventana.

    La usa el runner de consola. La ventana mide la vida media con los vuelos
    de ``simulate_neutron_generation``.
    """
    if sample_size <= 0:
        return 0.0
    flights = np.random.exponential(mean_flight_s, size=sample_size)
    return float(np.mean(flights))


def calculate_thermodynamics(
    producidos: int,
    flujo: float,
    temp_actual: float = 290.0,
    scram_active: bool = False,
    heat_per_fission: float = 0.05,
    power_per_fission: float | None = None,
) -> tuple[float, float]:
    """Balance térmico simplificado con enfriamiento hacia equilibrio.

    Post-SCRAM, al caer la fisión, la temperatura tiende a 290 °C en lugar
    de acumular calor de forma explosiva e irreversible.

    heat_per_fission / power_per_fission permiten modo academico (pocos
    neutrones visibles) sin romper los experimentos offline de Monte Carlo.
    """
    calor = producidos * heat_per_fission
    temp_equilibrio = 290.0 + (calor / max(flujo * 0.01, 1e-9))
    alpha = 0.55 if scram_active else 0.35
    temp = temp_actual + alpha * (temp_equilibrio - temp_actual)
    temp = max(20.0, min(temp, 600.0))
    if power_per_fission is None:
        mwe = max(0.0, calor * 0.33)
    else:
        mwe = max(0.0, producidos * power_per_fission)
    return temp, mwe
