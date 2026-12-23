"""Capture the measurement environment so every timing result states where it was measured."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

import psutil


def _run(*cmd: str) -> str | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _power_source() -> str | None:
    if sys.platform == "win32":
        battery = psutil.sensors_battery()
        return None if battery is None else "AC Power" if battery.power_plugged else "Battery Power"
    if sys.platform != "darwin":
        return None
    out = _run("pmset", "-g", "batt")
    if not out or "'" not in out:
        return None
    return out.split("'")[1]  # e.g. "AC Power" / "Battery Power"


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text(errors="replace").strip("\x00 \n") or None
    except OSError:
        return None


def device_model() -> str | None:
    """The board's own name, on single-board computers that state one (e.g. "Raspberry Pi 4 Model B
    Rev 1.4"). None on laptops and servers, so a result is never labelled as a device by mistake."""
    return _read("/proc/device-tree/model") or _read("/sys/firmware/devicetree/base/model")


def _linux_cpu() -> str | None:
    info = _read("/proc/cpuinfo") or ""
    for key in ("model name", "Model", "Hardware"):
        for line in info.splitlines():
            if line.split(":")[0].strip() == key and ":" in line:
                return line.split(":", 1)[1].strip()
    return None


def _windows_cpu() -> str | None:
    """The processor's name, e.g. "Intel(R) Core(TM) i7-14650HX"; platform.processor() gives a code."""
    if sys.platform != "win32":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip() or None
    except OSError:
        return None


def cpu_temperature_c() -> float | None:
    raw = _read("/sys/class/thermal/thermal_zone0/temp")
    try:
        return round(int(raw) / 1000, 1) if raw else None
    except ValueError:
        return None


def capture_environment() -> dict:
    darwin = sys.platform == "darwin"
    model = device_model()
    return {
        # Present only when the run was measured on a single-board computer.
        "device_model": model,
        "cpu_governor": _read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
        "cpu_temperature_c": cpu_temperature_c(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": (_run("sysctl", "-n", "machdep.cpu.brand_string") if darwin else None) or _windows_cpu() or _linux_cpu() or model or platform.processor() or platform.machine(),
        "cores_logical": os.cpu_count(),
        "cores_performance": _run("sysctl", "-n", "hw.perflevel0.physicalcpu") if darwin else None,
        "cores_efficiency": _run("sysctl", "-n", "hw.perflevel1.physicalcpu") if darwin else None,
        "ram_gb": round(psutil.virtual_memory().total / 1e9, 1),
        "python": platform.python_version(),
        "packages": {p: importlib.metadata.version(p) for p in ("river", "numpy", "scipy", "pydantic", "psutil")},
        "power_source": _power_source(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "cpu_affinity_supported": hasattr(psutil.Process(), "cpu_affinity"),
    }
