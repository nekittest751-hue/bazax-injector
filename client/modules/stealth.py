from __future__ import annotations

import ctypes
import os
import sys
import uuid
from pathlib import Path

IS_WIN = os.name == "nt"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def hide_console() -> None:
    if not IS_WIN:
        return
    try:
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def set_dpi_awareness() -> None:
    if not IS_WIN:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def current_exe() -> str:
    if getattr(sys, "frozen", False) or "__compiled__" in globals():
        return os.path.abspath(sys.argv[0])
    return os.path.abspath(sys.executable)


def install_autostart(name: str = "BazaX") -> bool:
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, f'"{current_exe()}" --silent')
        return True
    except Exception:
        return False


def remove_autostart(name: str = "BazaX") -> bool:
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
        return True
    except Exception:
        return False


def single_instance(tag: str = "BazaX") -> bool:
    if not IS_WIN:
        return True
    try:
        handle = ctypes.windll.kernel32.CreateMutexW(None, False, f"Global\\{tag}_Mutex")
        return ctypes.windll.kernel32.GetLastError() != 183 or not handle
    except Exception:
        return True


def hwid() -> str:
    parts: list[str] = []
    if IS_WIN:
        try:
            volume = ctypes.c_ulong()
            ctypes.windll.kernel32.GetVolumeInformationW("C:\\", None, 0, ctypes.byref(volume), None, None, None, 0)
            parts.append(str(volume.value))
        except Exception:
            pass
        try:
            parts.append(os.environ.get("COMPUTERNAME", ""))
            parts.append(os.environ.get("PROCESSOR_IDENTIFIER", ""))
        except Exception:
            pass
    parts.append(str(uuid.getnode()))
    seed = "|".join(p for p in parts if p)
    return uuid.uuid5(uuid.NAMESPACE_OID, seed or "bazax").hex


def is_vm() -> bool:
    if not IS_WIN:
        return False
    markers = ("vmware", "virtualbox", "vbox", "qemu", "hyper-v", "xen", "parallels")
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as key:
            blob = " ".join(
                str(winreg.QueryValueEx(key, name)[0]).lower()
                for name in ("SystemManufacturer", "SystemProductName", "BIOSVendor")
            )
        return any(m in blob for m in markers)
    except Exception:
        return False


def temp_dir() -> Path:
    path = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".")
    path.mkdir(parents=True, exist_ok=True)
    return path


def system_info() -> dict:
    import platform
    return {
        "hostname": platform.node(),
        "username": os.environ.get("USERNAME") or os.environ.get("USER") or "unknown",
        "os": f"{platform.system()} {platform.release()} {platform.version()}",
        "arch": platform.machine(),
        "hwid": hwid(),
        "is_vm": is_vm(),
        "python": platform.python_version(),
    }
