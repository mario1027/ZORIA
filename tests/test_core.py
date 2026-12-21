"""Lógica sin hardware: simulador, traducciones y llamadas al equipo."""
import re
from pathlib import Path

import numpy as np
import pytest

import zoria


def test_rc_series_impedance():
    from zoria.pages.simulator.impedance_calculator import ImpedanceCalculator

    calc = ImpedanceCalculator(freq_start=10, freq_end=1e5, points=50)
    expected = 1000 + 1 / (2j * np.pi * calc.frequencies * 1e-6)
    np.testing.assert_allclose(calc.rc_series(R=1000, C=1e-6), expected)


@pytest.mark.parametrize("circuit, visible", [
    ("RC_parallel", "RC"), ("LC_series", "LC"), ("RLC_parallel", "RLC"), ("L_real", "L"),
])
def test_simulator_shows_only_the_inputs_of_the_circuit(circuit, visible):
    from zoria.pages.simulator import simulator_page

    class FakeApp:
        def __init__(self):
            self.functions = {}

        def callback(self, *_args, **_kwargs):
            return lambda f: self.functions.setdefault(f.__name__, f)

        def clientside_callback(self, *_args, **_kwargs):
            pass

    app = FakeApp()
    simulator_page.register_simulator_callbacks(app)
    styles = app.functions["update_circuit_meta"](circuit)[2:]
    assert "".join(n for n, style in zip("RLC", styles) if not style) == visible


def test_resonance_frequency():
    from zoria.pages.simulator.impedance_calculator import ImpedanceCalculator

    f0 = ImpedanceCalculator().get_resonance_frequency(L=1e-3, C=1e-6)
    np.testing.assert_allclose(f0, 1 / (2 * np.pi * np.sqrt(1e-9)))


def test_every_language_translates_chart_titles():
    from zoria.lib.i18n import LANGUAGES, t

    for lang in LANGUAGES:
        assert t("chart.bode_title", lang) not in ("", "chart.bode_title")


def test_sweep_can_be_stopped_midway():
    """Detener aborta en el equipo sin esperar a que termine el segmento."""
    import threading

    from zoria.lib import ADMX2001
    from zoria.lib.exceptions import MeasurementError

    class FakeSerial:
        in_waiting = 1
        sent = b""

        def write(self, data):
            self.sent += data

        def readline(self):
            return b"1.0,100.0,5.0\n"

        def read(self, _size):
            return b"ADMX2001> "

        def flush(self):
            pass

        reset_input_buffer = reset_output_buffer = flush

    device = ADMX2001.__new__(ADMX2001)
    device.serial = FakeSerial()
    device.current_config = {"count": 1000}
    device.command_count = 0
    stop = threading.Event()
    with pytest.raises(MeasurementError, match="cancelado"):
        device.perform_sweep(timeout=10, point_callback=lambda _: stop.set(), stop_event=stop)
    assert device.serial.sent == b"z\nabort\n"


def test_cancelled_sweep_messages_do_not_reach_the_next_one():
    from zoria.pages.dashboard import dashboard_page as page

    page.sweep_queue.put({"error": True, "message": "Sweep cancelado por el usuario"})
    page._drain_sweep_queue()
    assert page.sweep_queue.empty()


def test_device_methods_used_by_the_app_exist():
    """Evita llamar a métodos inexistentes: así se perdían M.Delay y T.Delay."""
    from zoria.lib import ADMX2001

    root = Path(zoria.__file__).parent
    driver = (root / "lib" / "admx2001.py").read_text(encoding="utf-8")
    attributes = set(re.findall(r"self\.(\w+)\s*=", driver))
    missing = {
        name
        for path in root.rglob("*.py")
        for name in re.findall(r"device_state\.device\.(\w+)", path.read_text(encoding="utf-8"))
        if not hasattr(ADMX2001, name) and name not in attributes
    }
    assert not missing
