"""Keep a measured process at full speed on Windows.

Windows slows down processes it takes for background work: it runs them at a lower clock and, on
processors with two kinds of core, on the slow ones. A trial runs in exactly such a process, and which
treatment it got changed from run to run, so the same work was measured at 140 to 270 µs per connection
on one laptop and comparisons between separately run methods came out either way. Opted out, repeated
runs agree within a few percent. This changes only the calling process. Other systems need nothing.
"""

from __future__ import annotations

import ctypes
import sys

_POWER_THROTTLING = 4  # PROCESS_INFORMATION_CLASS.ProcessPowerThrottling
_EXECUTION_SPEED = 0x1


class _PowerThrottlingState(ctypes.Structure):
    _fields_ = [("version", ctypes.c_ulong), ("control_mask", ctypes.c_ulong), ("state_mask", ctypes.c_ulong)]


def keep_full_speed() -> bool:
    """Ask Windows not to throttle this process. True if it agreed; never raises."""
    if sys.platform != "win32":
        return False
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        # Control the setting (mask set) and turn it off (state clear).
        state = _PowerThrottlingState(1, _EXECUTION_SPEED, 0)
        return bool(kernel.SetProcessInformation(kernel.GetCurrentProcess(), _POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)))
    except (AttributeError, OSError):  # a Windows version without the call
        return False
