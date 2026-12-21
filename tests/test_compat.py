"""Compatibilidad entre sistemas: detección de puertos y codificación de la salida."""
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from zoria.lib.utils import get_preferred_usb_serial_ports, is_likely_admx_port, is_usb_serial_port

ROOT = Path(__file__).resolve().parent.parent


def port(device, hwid="n/a", description="n/a", manufacturer=None):
    return SimpleNamespace(
        device=device, hwid=hwid, description=description, manufacturer=manufacturer
    )


@pytest.mark.parametrize(
    "device, hwid, expected",
    [
        ("/dev/ttyUSB0", "USB VID:PID=0403:6001", True),
        ("/dev/ttyACM0", "n/a", True),
        ("/dev/ttyS0", "n/a", False),
        ("/dev/cu.usbserial-1", "n/a", True),
        ("COM3", "USB VID:PID=0403:6001 SER=A1", True),
        ("COM12", "n/a", True),
        ("COM1", r"ACPI\PNP0501\0", False),
        ("COM4", r"PCI\VEN_8086&DEV_9D3D", False),
        ("COM5", r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}", False),
    ],
)
def test_only_usb_ports_are_offered(device, hwid, expected):
    assert is_usb_serial_port(port(device, hwid)) is expected


@pytest.mark.parametrize("device", ["COM3", "/dev/ttyUSB0"])
def test_ftdi_adapter_is_preferred(device):
    ftdi = port(device, "USB VID:PID=0403:6001", "USB Serial Port", "FTDI")
    other = port("COM2" if device == "COM3" else "/dev/ttyACM0", "USB VID:PID=1234:5678")
    assert get_preferred_usb_serial_ports([other, ftdi])[0] is ftdi
    assert is_likely_admx_port(ftdi)


@pytest.mark.skipif(os.name != "nt", reason="cp1252 solo es habitual en Windows")
def test_redirected_output_accepts_any_character():
    result = subprocess.run(
        [sys.executable, "-c", "import zoria.app; print('\\u23f3 \\u2192 \\u03a9')"],
        cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr


def test_runs_without_console():
    """El ejecutable de Windows y pythonw arrancan con stdout y stderr a None."""
    code = (
        "import sys; sys.stdout = sys.stderr = None\n"
        "import zoria.app as app; print('hola'); app.logger.error('hola')"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, timeout=60)
    assert result.returncode == 0
