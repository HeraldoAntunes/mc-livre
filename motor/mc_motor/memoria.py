# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Teto de memória do processo que calcula. Uma conta pode pedir memória sem fim antes de o prazo acabar, e aí quem trava é o computador da pessoa: o arquivo de
paginação do Windows cresce até encher o disco. Com o teto, o pedido é negado, e a linha sai recusada."""
from __future__ import annotations

import sys
from .mensagens import diz

TETO = 1024**3  # bytes: as folhas mais pesadas dos testes usam menos de 0,1 GB
MEMORIA = diz("memoria.conta_precisa_memoria_demais_simplifique", "a conta precisa de memória demais. Simplifique a expressão ou divida em partes")
PAROU = diz("memoria.calculo_parou_nesta_conta_ela", "o cálculo parou nesta conta. Ela pode precisar de memória demais: simplifique a expressão ou divida em partes")


def limitar(bytes_: int = TETO) -> bool:
    """Prende este processo a um teto de memória. Só no Windows, por um Job Object; False se o sistema não deixou, e aí vale só o prazo."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes as w

    class Basico(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("bandeiras", w.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", w.DWORD), ("f", ctypes.c_size_t),
                    ("g", w.DWORD), ("h", w.DWORD)]

    class Estendido(ctypes.Structure):
        _fields_ = [("basico", Basico), ("io", ctypes.c_uint64 * 6), ("por_processo", ctypes.c_size_t), ("por_grupo", ctypes.c_size_t), ("pico", ctypes.c_size_t), ("pico_do_grupo", ctypes.c_size_t)]
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        grupo = k.CreateJobObjectW(None, None)
        dados = Estendido()
        dados.basico.bandeiras = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        dados.por_processo = bytes_
        return bool(grupo and k.SetInformationJobObject(grupo, 9, ctypes.byref(dados), ctypes.sizeof(dados)) and k.AssignProcessToJobObject(grupo, k.GetCurrentProcess()))
    except (OSError, AttributeError):
        return False
