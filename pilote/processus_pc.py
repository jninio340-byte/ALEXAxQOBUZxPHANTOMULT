"""Arrêter les enfants du relais lorsque son lanceur Windows disparaît."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import os
import subprocess


class _Limites(ctypes.Structure):
    # JOBOBJECT_BASIC_LIMIT_INFORMATION, avec alignement natif de SIZE_T et ULONG_PTR.
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _LimitesEtendues(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _Limites), ("IoInfo", ctypes.c_uint64 * 6),
        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


@contextmanager
def groupe_processus():
    """Fournir rattacher(Popen). Fermer le groupe termine aussi ses descendants."""
    if os.name != "nt":
        raise OSError("La surveillance des processus nécessite Windows.")
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = wintypes.HANDLE
    api.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    api.CreateJobObjectW.restype = handle
    api.SetInformationJobObject.argtypes = [handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    api.AssignProcessToJobObject.argtypes = [handle, handle]
    api.GetProcessId.argtypes = [handle]
    api.GetProcessId.restype = wintypes.DWORD
    api.CloseHandle.argtypes = [handle]

    # Groupe anonyme, handle non héritable. Aucun enfant ne le garde ouvert.
    groupe = api.CreateJobObjectW(None, None)
    if not groupe:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        limites = _LimitesEtendues()
        limites.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not api.SetInformationJobObject(groupe, 9, ctypes.byref(limites), ctypes.sizeof(limites)):
            raise ctypes.WinError(ctypes.get_last_error())

        def rattacher(processus):
            if not groupe or not isinstance(processus, subprocess.Popen):
                raise OSError("Un enfant Popen et un groupe ouvert sont requis.")
            # Emprunter le handle conservé par Popen. Ne jamais rouvrir un PID potentiellement recyclé.
            enfant = getattr(processus, "_handle", None)
            if (not enfant or processus.pid == os.getpid() or processus.poll() is not None
                    or api.GetProcessId(int(enfant)) != processus.pid):
                raise OSError("Le processus enfant n’est pas disponible.")
            if not api.AssignProcessToJobObject(groupe, int(enfant)):
                raise ctypes.WinError(ctypes.get_last_error())

        yield rattacher
    finally:
        ferme = api.CloseHandle(groupe)
        groupe = None
        if not ferme:
            raise ctypes.WinError(ctypes.get_last_error())
