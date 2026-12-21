"""Lógica sin hardware: simulador, traducciones y llamadas al equipo."""
import re
from pathlib import Path

import numpy as np

import zoria


def test_rc_series_impedance():
    from zoria.pages.simulator.impedance_calculator import ImpedanceCalculator

    calc = ImpedanceCalculator(freq_start=10, freq_end=1e5, points=50)
    expected = 1000 + 1 / (2j * np.pi * calc.frequencies * 1e-6)
    np.testing.assert_allclose(calc.rc_series(R=1000, C=1e-6), expected)


def test_resonance_frequency():
    from zoria.pages.simulator.impedance_calculator import ImpedanceCalculator

    f0 = ImpedanceCalculator().get_resonance_frequency(L=1e-3, C=1e-6)
    np.testing.assert_allclose(f0, 1 / (2 * np.pi * np.sqrt(1e-9)))


def test_every_language_translates_chart_titles():
    from zoria.lib.i18n import LANGUAGES, t

    for lang in LANGUAGES:
        assert t("chart.bode_title", lang) not in ("", "chart.bode_title")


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
