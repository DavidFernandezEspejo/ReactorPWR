"""Ventana del simulador.

LIVE automatico, el paso manual y los experimentos 1 a 4 avanzan por
``EventEngine``. Al terminar, el suceso se cita otra vez con la media de
vuelo del lote. ``FRAME_GATE_S`` (0,2 s) solo limita a un suceso por frame.
"""

from __future__ import annotations

from collections.abc import Callable

import pygame

from src.core.control_loop import (
    ACADEMIC_HEAT_PER_FISSION,
    ACADEMIC_POWER_PER_FISSION,
    MAX_POPULATION,
    SCRAM_RESET_C,
    SCRAM_TRIP_C,
    SOURCE_NEUTRONS_LIVE,
    SOURCE_NEUTRONS_SCRAM,
    apply_population_delta,
    apply_thermal_neutron_step,
)
from src.core.event_engine import EventEngine
from src.core.physics import (
    NOMINAL_MEAN_FLIGHT_S,
    calculate_keff,
    calculate_thermodynamics,
    simulate_neutron_generation,
)
from src.models.entities import CoreState
from src.scripts.validate_experiments_report import (
    charts_from_live_results,
    write_charts_html,
)
from src.utils.logger import SimulationLogger
from src.visualization.core_views import MAX_VISIBLE_NEUTRONS
from src.visualization.dashboard import ReactorDashboard
from src.visualization.experiment_panel import ExperimentTour

__all__ = ["apply_thermal_neutron_step", "main"]

START_NEUTRONS = min(24, MAX_VISIBLE_NEUTRONS)


# Ritmo de dibujo. No es el reloj: el suceso cita su propio dt.
FRAME_GATE_S = 0.2


def _schedule_followup(
    engine: EventEngine,
    dt: float,
    nombre: str,
    callback: Callable[[], None],
) -> None:
    """Cita el mismo suceso dentro de ``dt`` segundos de simulacion.

    Si el vuelo medio sale nulo, usa el vuelo nominal de 1e-4 s para que la
    cola no se quede en el mismo instante.
    """
    if dt <= 0.0:
        dt = NOMINAL_MEAN_FLIGHT_S
    engine.schedule_event(dt=dt, nombre=nombre, callback=callback)


def arm_thermal_cycle(engine: EventEngine, state: CoreState) -> None:
    """El ciclo termico se cita a si mismo con el vuelo medio que acaba de medir."""

    def ciclo() -> None:
        """Ejecuta un ciclo automatico y se cita de nuevo con su media de vuelo."""
        dt = apply_thermal_neutron_step(state)
        _schedule_followup(engine, dt, "CicloTermicoNeutronico", ciclo)

    engine.schedule_event(
        dt=NOMINAL_MEAN_FLIGHT_S,
        nombre="CicloTermicoNeutronico",
        callback=ciclo,
    )


def arm_manual_cycle(engine: EventEngine, state: CoreState) -> None:
    """Mismo reloj que LIVE. Las barras las mueve el operador, no este suceso."""

    def paso() -> None:
        """Ejecuta un paso manual y se cita de nuevo con su media de vuelo."""
        dt = _manual_physics_step(state)
        _schedule_followup(engine, dt, "PasoManual", paso)

    engine.schedule_event(
        dt=NOMINAL_MEAN_FLIGHT_S,
        nombre="PasoManual",
        callback=paso,
    )


def arm_experiment_cycle(engine: EventEngine, tour: ExperimentTour) -> None:
    """Cada tick de experimento agenda el siguiente con el vuelo de su lote."""

    def tick_evt() -> None:
        """Avanza el experimento. Si termino, no deja otro suceso en la cola."""
        still = tour.tick(engine.state)
        if not still or tour.session is None:
            return
        _schedule_followup(
            engine,
            tour.session.last_generation_s,
            "TickExperimento",
            tick_evt,
        )

    session = tour.session
    dt0 = NOMINAL_MEAN_FLIGHT_S
    if session is not None and session.last_generation_s > 0.0:
        dt0 = session.last_generation_s
    engine.schedule_event(dt=dt0, nombre="TickExperimento", callback=tick_evt)


def _reset_live(logger: SimulationLogger) -> tuple[CoreState, EventEngine]:
    """Estado nominal de LIVE: 24 neutrones, barras al 45 % y 290 C, sin SCRAM."""
    state = CoreState(
        active_neutrons=START_NEUTRONS,
        control_rods_pct=45.0,
        coolant_temp_celsius=290.0,
        keff=1.0,
        electric_power_mwe=0.0,
        scram_active=False,
    )
    return state, EventEngine(state=state, logger=logger)


def publish_experiment_charts(
    logger: SimulationLogger, results: dict[int, dict]
) -> None:
    """Regenera el HTML de validacion con los EXP que esta sesion ya cerro."""
    if not results:
        return
    charts_path = logger.validation_charts_path()
    write_charts_html(charts_from_live_results(results), charts_path)
    logger.log_event(
        "EXPORTACION",
        f"validacion/{logger.log_dir.name}/graficas_validacion.html",
    )


def _clear_view(dashboard: ReactorDashboard) -> None:
    """Borra particulas y carteles al reiniciar o al cambiar de modo."""
    if dashboard.core_view is None:
        return
    dashboard.core_view.field.particles.clear()
    dashboard.core_view.banner = ""
    dashboard.core_view.moderation_label = ""
    dashboard.core_view.flow_speed = 1.0


def _sync_view_from_tour(dashboard: ReactorDashboard, tour: ExperimentTour) -> None:
    """Copia al dibujo el cartel, el color y la velocidad de flujo de la fase activa."""
    view = dashboard.core_view
    if view is None:
        return
    session = tour.session
    if session is None or tour.active is None or tour.active.status != "running":
        if session is not None and tour.active is not None and tour.active.status == "done":
            view.banner = session.banner
            view.banner_color = session.banner_color
            view.flow_speed = session.flow_speed
            view.moderation_label = session.moderation_label
        elif dashboard.mode != "experiments":
            view.banner = ""
            view.flow_speed = 1.0
            view.moderation_label = ""
        return
    view.banner = session.banner
    view.banner_color = session.banner_color
    view.flow_speed = session.flow_speed
    view.moderation_label = session.moderation_label


def main() -> None:
    """Bucle de la ventana: dibuja, lee teclas y pide como mucho un suceso por frame.

    El reloj no avanza aqui. Avanza dentro de ``EventEngine.step``, a la hora
    que el suceso tenia citada. Al salir exporta la telemetria y las graficas
    de los experimentos que esa sesion llego a cerrar.
    """
    logger = SimulationLogger(run_name="gui_session", text_every=5, informe_every=20)
    state, engine = _reset_live(logger)
    arm_thermal_cycle(engine, state)
    dashboard = ReactorDashboard()

    mode = "live"
    paused = False
    auto_control = True
    tour = ExperimentTour.build()
    physics_accum = 0.0
    running = True
    message = "Baja el slider (x0.05) para ver barras/neutrones con calma"
    last_scram = state.scram_active
    last_exp_phase: tuple[int, int] | None = None
    announced_exp: int | None = None
    finished_results: dict[int, dict] = {}

    while running:
        dashboard.mode = mode
        active_exp = (
            tour.active.index
            if mode == "experiments" and tour.active is not None
            else 0
        )
        ui = {
            "mode": mode,
            "paused": paused,
            "message": message,
            "sim_speed": dashboard.sim_speed,
            "active_experiment": active_exp,
            "experiment_lines": (
                tour.panel_lines()
                if mode == "experiments"
                else [
                    "Panel = estado real de la sim.",
                    "Dibujo: vasija, barras, tuberias y red.",
                    "EXP1-4 (botones o teclas) = experimentos.",
                    "N = siguiente | L = volver a LIVE.",
                ]
            ),
        }
        _sync_view_from_tour(dashboard, tour)
        running = dashboard.render(state, ui=ui)
        if not running:
            break

        if dashboard.consume_restart_click():
            mode = "live"
            paused = False
            auto_control = True
            tour = ExperimentTour.build()
            state, engine = _reset_live(logger)
            arm_thermal_cycle(engine, state)
            _clear_view(dashboard)
            physics_accum = 0.0
            announced_exp = None
            message = "Simulacion reiniciada."
            logger.log_event("REINICIO", "retorno a modo LIVE nominal")
            logger.export_telemetry()

        exp_click = dashboard.consume_experiment_click()
        if exp_click is not None:
            mode = "experiments"
            paused = False
            state, engine = _reset_live(logger)
            _clear_view(dashboard)
            tour = ExperimentTour.build()
            step = tour.jump_to(exp_click, state)
            if step is not None:
                arm_experiment_cycle(engine, tour)
            physics_accum = 0.0
            announced_exp = None
            message = (
                f"Experimento {exp_click} en curso..."
                if step
                else "Experimento invalido"
            )
            if step:
                logger.log_phase(
                    f"EXP{exp_click}",
                    f"{step.title} | {step.goal}",
                )

        key = dashboard.consume_key()
        if key == pygame.K_SPACE:
            paused = not paused
            logger.log_event("PAUSA", "activa" if paused else "inactiva")
        elif key == pygame.K_r:
            mode = "live"
            paused = False
            auto_control = True
            tour = ExperimentTour.build()
            state, engine = _reset_live(logger)
            arm_thermal_cycle(engine, state)
            _clear_view(dashboard)
            physics_accum = 0.0
            announced_exp = None
            message = "Simulacion reiniciada."
        elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            if mode == "live":
                if auto_control:
                    engine.clear()
                    arm_manual_cycle(engine, state)
                auto_control = False
                state.scram_active = False
                state.control_rods_pct = min(100.0, state.control_rods_pct + 5.0)
                message = f"Barras al {state.control_rods_pct:.0f}% (manual)"
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            if mode == "live":
                if auto_control:
                    engine.clear()
                    arm_manual_cycle(engine, state)
                auto_control = False
                state.scram_active = False
                state.control_rods_pct = max(0.0, state.control_rods_pct - 5.0)
                message = f"Barras al {state.control_rods_pct:.0f}% (manual)"
        elif key == pygame.K_e:
            mode = "experiments"
            paused = False
            engine.clear()
            tour = ExperimentTour.build()
            tour.start_current(state)
            arm_experiment_cycle(engine, tour)
            physics_accum = 0.0
            announced_exp = None
            message = "Experimento 1 en curso..."
        elif key == pygame.K_n and mode == "experiments":
            if tour.active is not None and tour.active.status == "running":
                message = "Espera: el experimento actual sigue midiendo..."
            elif tour.can_advance():
                nxt = tour.advance_and_start(state)
                physics_accum = 0.0
                announced_exp = None
                engine.clear()
                if nxt is not None:
                    arm_experiment_cycle(engine, tour)
                if nxt is None:
                    message = "Los 4 experimentos estan completados."
                else:
                    message = f"Experimento {nxt.index} en curso..."
            elif tour.finished:
                message = "Tour completado. L = LIVE o REINICIAR."
            else:
                message = "Pulsa EXP1-4 o espera la conclusion."
        elif key == pygame.K_l:
            mode = "live"
            paused = False
            auto_control = True
            tour = ExperimentTour.build()
            state, engine = _reset_live(logger)
            arm_thermal_cycle(engine, state)
            _clear_view(dashboard)
            physics_accum = 0.0
            announced_exp = None
            message = "Modo LIVE."
        elif key == pygame.K_a and mode == "live":
            auto_control = True
            engine.clear()
            arm_thermal_cycle(engine, state)
            message = "Control automatico de barras ON"

        if paused:
            continue

        physics_accum += (1.0 / 60.0) * dashboard.sim_speed
        # Como mucho 1 suceso por frame. El dt lo puso el suceso anterior.
        physics_accum = min(physics_accum, FRAME_GATE_S * 1.5)
        steps = 0
        while physics_accum >= FRAME_GATE_S and steps < 1:
            ran = engine.step()
            if ran and mode == "experiments" and tour.session is not None:
                phase_key = (tour.session.index, tour.session.phase_i)
                if phase_key != last_exp_phase:
                    last_exp_phase = phase_key
                    logger.log_phase(
                        f"EXP{tour.session.index} fase {tour.session.phase_i + 1}",
                        tour.session.banner or tour.session.title,
                    )
            if (
                ran
                and mode == "experiments"
                and tour.active is not None
                and tour.active.status == "done"
                and announced_exp != tour.active.index
            ):
                announced_exp = tour.active.index
                message = (
                    f"Experimento {tour.active.index} terminado. "
                    "Pulsa N o EXP para continuar."
                )
                logger.log_phase(
                    f"EXP{tour.active.index} fin",
                    str(tour.active.result)[:180],
                )
                logger.log_state(state.model_dump(), force_text=True)
                logger.export_telemetry()
                if tour.active.result is not None:
                    finished_results[tour.active.index] = tour.active.result
                    logger.export_experiment_summary(
                        tour.active.index, tour.active.result
                    )
                    publish_experiment_charts(logger, finished_results)
            state.active_neutrons = min(state.active_neutrons, MAX_POPULATION)
            if ran and state.scram_active != last_scram:
                last_scram = state.scram_active
                if state.scram_active:
                    logger.log_decision(
                        "SCRAM activo",
                        f"T={state.coolant_temp_celsius:.1f} C | "
                        f"barras={state.control_rods_pct:.0f} %",
                    )
                else:
                    logger.log_decision(
                        "SCRAM liberado",
                        f"T={state.coolant_temp_celsius:.1f} C | "
                        f"barras={state.control_rods_pct:.0f} %",
                    )
                logger.log_state(state.model_dump(), force_text=True)
            physics_accum -= FRAME_GATE_S
            steps += 1

    logger.export_telemetry()
    publish_experiment_charts(logger, finished_results)
    dashboard.close()


def _manual_physics_step(state: CoreState) -> float:
    """Misma fisica y mismo SCRAM que el ciclo automatico, sin mover barras por keff.

    Devuelve la media de vuelo del lote, que es el salto hasta el paso manual
    siguiente. Las barras solo cambian por la entrada del operador o por el SCRAM.
    """
    floor = SOURCE_NEUTRONS_SCRAM if state.scram_active else SOURCE_NEUTRONS_LIVE
    state.active_neutrons = max(min(state.active_neutrons, MAX_POPULATION), floor)
    producidos, destruidos, flight_sum, sampled = simulate_neutron_generation(
        initial_neutrons=state.active_neutrons,
        control_rods_pct=state.control_rods_pct,
        scram_active=state.scram_active,
    )
    state.keff = calculate_keff(producidos, destruidos)
    apply_population_delta(state, producidos, destruidos)
    heat_scale = ACADEMIC_HEAT_PER_FISSION * (0.12 if state.scram_active else 1.0)
    power_scale = ACADEMIC_POWER_PER_FISSION * (0.12 if state.scram_active else 1.0)
    state.coolant_temp_celsius, state.electric_power_mwe = calculate_thermodynamics(
        producidos=producidos,
        flujo=state.coolant_flow,
        temp_actual=state.coolant_temp_celsius,
        scram_active=state.scram_active,
        heat_per_fission=heat_scale,
        power_per_fission=power_scale,
    )
    if state.coolant_temp_celsius > SCRAM_TRIP_C:
        state.scram_active = True
        state.control_rods_pct = 100.0
    elif state.scram_active:
        state.control_rods_pct = 100.0
        if state.coolant_temp_celsius < SCRAM_RESET_C:
            state.scram_active = False
            state.control_rods_pct = 55.0
    if sampled <= 0 or flight_sum <= 0.0:
        return NOMINAL_MEAN_FLIGHT_S
    return flight_sum / sampled


if __name__ == "__main__":
    main()
