import numpy as np
import pytest

from src.models.entities import CoreState
from src.scripts.run_gui import (
    _manual_physics_step,
    _reset_live,
    enqueue_experiment_tick,
    enqueue_manual_step,
)
from src.utils.logger import SimulationLogger
from src.visualization.experiment_panel import ExperimentTour
from src.visualization.live_experiments import LiveExperimentSession


def test_reset_live_creates_stable_initial_state(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    state, engine = _reset_live(SimulationLogger("t"))
    assert state.active_neutrons == 24
    assert state.control_rods_pct == 45.0
    assert engine.state is state


def test_manual_physics_step_keeps_source_neutrons() -> None:
    np.random.seed(2)
    state = CoreState(active_neutrons=10, control_rods_pct=30.0, scram_active=False)
    _manual_physics_step(state)
    from src.core.control_loop import MAX_POPULATION, SOURCE_NEUTRONS_LIVE

    assert state.active_neutrons >= SOURCE_NEUTRONS_LIVE
    assert state.active_neutrons <= MAX_POPULATION
    assert state.keff > 0


def test_live_exp1_sets_rod_phase_on_start() -> None:
    state = CoreState()
    session = LiveExperimentSession.create(1)
    session.start(state)
    # Exp1 fija las barras al valor de fase desde el inicio.
    assert session._target_rods == 0.0
    assert state.control_rods_pct == 0.0
    assert session.status == "running"


def test_live_exp1_sweeps_all_rod_positions() -> None:
    np.random.seed(1)
    state = CoreState(active_neutrons=24)
    session = LiveExperimentSession.create(1)
    session.start(state)
    seen = {0.0}
    for _ in range(400):
        if session.status != "running":
            break
        session.tick(state)
        seen.add(state.control_rods_pct)
    assert session.status == "done"
    assert {0.0, 25.0, 50.0, 75.0, 100.0}.issubset(seen)
    assert len(session.result["resultados"]) == 5


def test_live_exp3_narrative_reaches_recovery() -> None:
    np.random.seed(9)
    state = CoreState(active_neutrons=24, control_rods_pct=45.0, coolant_temp_celsius=300.0)
    session = LiveExperimentSession.create(3)
    session.start(state)
    saw_zero_rods = False
    saw_scram = False
    saw_recovery = False
    for _ in range(2500):
        if session.status != "running":
            break
        session.tick(state)
        if session.phase_i == 1 and state.control_rods_pct == 0.0:
            saw_zero_rods = True
        if session.phase_i == 2 or state.scram_active:
            saw_scram = True
        if session.phase_i == 3:
            saw_recovery = True
            assert state.scram_active is False
    assert session.status == "done"
    assert saw_zero_rods, "El trip debe ocurrir con barras a 0%, no a 45%"
    assert saw_scram
    assert saw_recovery
    assert state.control_rods_pct == pytest.approx(45.0, abs=2.0)


def test_live_exp2_keeps_rods_fixed_at_45() -> None:
    np.random.seed(2)
    state = CoreState(active_neutrons=24, control_rods_pct=45.0)
    session = LiveExperimentSession.create(2)
    session.start(state)
    for _ in range(200):
        if session.status != "running":
            break
        session.tick(state)
        assert state.control_rods_pct == 45.0
    assert session.status == "done"
    mwes = [p["mwe"] for p in session.result["muestras"]]
    keffs = [p["keff_medio"] for p in session.result["muestras"]]
    assert max(mwes) > min(mwes), "La moderacion debe cambiar MWe con barras fijas"
    # τ bajo (mejor moderacion) → keff mayor que τ alto, con barras fijas.
    assert keffs[-1] > keffs[0]
    assert "autoadaptativo" in session.result.get("leccion", "")


def test_neutron_delta_is_capped_per_step() -> None:
    from src.core.control_loop import MAX_NEUTRON_DELTA_PER_STEP, apply_population_delta

    state = CoreState(active_neutrons=20, scram_active=False)
    apply_population_delta(state, producidos=100, destruidos=0)
    assert state.active_neutrons == 20 + MAX_NEUTRON_DELTA_PER_STEP


def test_live_exp4_completes_without_nameerror() -> None:
    np.random.seed(4)
    state = CoreState(active_neutrons=24, control_rods_pct=45.0)
    session = LiveExperimentSession.create(4)
    session.start(state)
    for _ in range(400):
        if session.status != "running":
            break
        session.tick(state)
    assert session.status == "done"
    assert len(session.result["resultados"]) == 4


def test_tour_jump_to_starts_selected_experiment() -> None:
    from src.visualization.experiment_panel import ExperimentTour

    state = CoreState(active_neutrons=24)
    tour = ExperimentTour.build()
    step = tour.jump_to(4, state)
    assert step is not None
    assert step.index == 4
    assert tour.current == 3
    assert tour.session is not None
    assert tour.session.index == 4


def test_live_scram_recovers_when_temp_cools() -> None:
    from src.core.control_loop import SCRAM_RESET_C, apply_thermal_neutron_step

    np.random.seed(11)
    state = CoreState(
        active_neutrons=30,
        control_rods_pct=100.0,
        scram_active=True,
        coolant_temp_celsius=340.0,
        electric_power_mwe=50.0,
    )
    for _ in range(250):
        apply_thermal_neutron_step(state)
        if not state.scram_active:
            break
    assert state.coolant_temp_celsius < SCRAM_RESET_C
    assert state.scram_active is False
    assert state.control_rods_pct < 100.0


def test_manual_step_advances_through_event_queue(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    np.random.seed(2)
    state, engine = _reset_live(SimulationLogger("manual_des"))
    before = state.sim_time
    enqueue_manual_step(engine, state, 0.2)
    assert engine.step() is True
    assert state.sim_time == pytest.approx(before + 0.2)
    log_text = (engine.logger.log_dir / "execution.log").read_text(encoding="utf-8")
    assert "EVENTO | PasoManual" not in log_text
    assert "ITERACION" in log_text


def test_experiment_tick_is_one_event(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    np.random.seed(1)
    state, engine = _reset_live(SimulationLogger("exp_des"))
    tour = ExperimentTour.build()
    tour.jump_to(1, state)
    enqueue_experiment_tick(engine, tour, state, 0.2)
    assert engine.step() is True
    assert tour.session is not None
    assert tour.session.total_steps == 1
    log_text = (engine.logger.log_dir / "execution.log").read_text(encoding="utf-8")
    assert "EVENTO | TickExperimento" not in log_text
