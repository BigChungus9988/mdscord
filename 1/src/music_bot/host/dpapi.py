"""Encryption tied to the Windows account: the Windows Data Protection API (DPAPI).

Windows encrypts the data with a key of the signed-in Windows user. Only that user on that
computer can decrypt it: the encrypted bytes copied to another computer or read under another
Windows account are useless. Programs that run under the same Windows account can decrypt it,
which is how the bot reads it back.
"""

import ctypes
import sys
from ctypes import wintypes
from typing import Any

# Mixed into the encryption, so that the data is not a plain DPAPI blob of this user: decrypting
# it needs to know this too. It is in the public code, so it is no secret; the key is Windows'.
_ENTROPY = b"music-bot: YouTube cookies v1"
_UI_FORBIDDEN = 0x01  # never show a Windows dialog


class DpapiError(Exception):
    """Windows could not encrypt or decrypt the data (or this is not Windows)."""


def available() -> bool:
    return sys.platform == "win32"


class _Blob(ctypes.Structure):
    _fields_ = (("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char)))


def _blob(data: bytes) -> tuple[_Blob, ctypes.Array[ctypes.c_char]]:
    buffer = ctypes.create_string_buffer(data, max(len(data), 1))
    return _Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), buffer


def _libraries() -> tuple[Any, Any]:
    # Own library objects with declared argument types, so that 64-bit pointers pass intact.
    win_dll = getattr(ctypes, "WinDLL")  # noqa: B009 - only exists on Windows
    crypt32 = win_dll("crypt32", use_last_error=True)
    kernel32 = win_dll("kernel32", use_last_error=True)
    blob = ctypes.POINTER(_Blob)
    for function, description in (
        (crypt32.CryptProtectData, ctypes.c_wchar_p),  # LPCWSTR: a name stored with the data
        (crypt32.CryptUnprotectData, ctypes.c_void_p),  # LPWSTR*: not wanted, pass NULL
    ):
        function.argtypes = (
            blob,
            description,
            blob,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob,
        )
        function.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = (ctypes.c_void_p,)
    kernel32.LocalFree.restype = ctypes.c_void_p
    return crypt32, kernel32


def _call(protect: bool, data: bytes) -> bytes:
    if not available():
        raise DpapiError("Windows encryption is only available on Windows")
    crypt32, kernel32 = _libraries()
    source, _keep_source = _blob(data)
    entropy, _keep_entropy = _blob(_ENTROPY)
    result = _Blob()
    if protect:
        ok = crypt32.CryptProtectData(
            ctypes.byref(source),
            "Music Bot",
            ctypes.byref(entropy),
            None,
            None,
            _UI_FORBIDDEN,
            ctypes.byref(result),
        )
    else:
        ok = crypt32.CryptUnprotectData(
            ctypes.byref(source),
            None,
            ctypes.byref(entropy),
            None,
            None,
            _UI_FORBIDDEN,
            ctypes.byref(result),
        )
    if not ok:
        raise DpapiError(f"Windows error {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel32.LocalFree(ctypes.cast(result.data, ctypes.c_void_p))


def protect(data: bytes) -> bytes:
    """Encrypt for the current Windows user on this computer."""
    return _call(True, data)


def unprotect(blob: bytes) -> bytes:
    """Decrypt what protect() made; fails for another user or another computer."""
    return _call(False, blob)
