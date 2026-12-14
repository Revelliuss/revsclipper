# -*- coding: utf-8 -*-
"""
Windows 11 WASAPI Process Loopback Engine (Pure ctypes COM)
Supports AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK with:
  - PROCESS_LOOPBACK_MODE_EXCLUDE_TARGET_PROCESS_TREE (Game/System audio excluding Discord)
  - PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE (Discord-only audio)
Requires Windows 10 Build 20348+ / Windows 11. Zero external dependencies.
"""

import os
import sys
import time
import uuid
import ctypes
import threading
from ctypes import wintypes

# -----------------------------------------------------------------------------
# COM & WASAPI CONSTANTS
# -----------------------------------------------------------------------------
COINIT_MULTITHREADED = 0x0

AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK = 1
PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE = 0
PROCESS_LOOPBACK_MODE_EXCLUDE_TARGET_PROCESS_TREE = 1

AUDCLNT_SHAREMODE_SHARED = 0
AUDCLNT_STREAMFLAGS_LOOPBACK = 0x00020000
AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM = 0x80000000
AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY = 0x08000000
AUDCLNT_BUFFERFLAGS_SILENT = 0x00000002

VT_BLOB = 65
E_NOINTERFACE = -2147467262
S_OK = 0

VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK = "VAD\\Process_Loopback"

DISCORD_PROCESS_NAMES = {
    "discord.exe",
    "discordptb.exe",
    "discordcanary.exe",
}

SAMPLE_RATE = 48000
CHANNELS = 2
BITS_PER_SAMPLE = 16
BYTES_PER_FRAME = CHANNELS * (BITS_PER_SAMPLE // 8)  # 4 bytes


# -----------------------------------------------------------------------------
# WIN32 / COM STRUCTURES
# -----------------------------------------------------------------------------
class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    def __init__(self, guid_str=None):
        super().__init__()
        if guid_str:
            u = uuid.UUID(guid_str)
            self.Data1 = u.time_low
            self.Data2 = u.time_mid
            self.Data3 = u.time_hi_version
            for i, b in enumerate(u.bytes[8:]):
                self.Data4[i] = b


IID_IUnknown = GUID("00000000-0000-0000-C000-000000000046")
IID_IAgileObject = GUID("94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90")
IID_IActivateAudioInterfaceCompletionHandler = GUID("41D949AB-9862-444A-80F6-C261334DA5EB")
IID_IAudioClient = GUID("1CB9AD4C-DBFA-4c32-B178-C2F568A703B2")
IID_IAudioCaptureClient = GUID("C8ADBD64-E71E-48a0-A4DE-185C395CD317")

_IID_IUNKNOWN_BYTES = bytes(IID_IUnknown)
_IID_IAGILE_BYTES = bytes(IID_IAgileObject)
_IID_IHANDLER_BYTES = bytes(IID_IActivateAudioInterfaceCompletionHandler)


class AUDIOCLIENT_PROCESS_LOOPBACK_PARAMS(ctypes.Structure):
    _fields_ = [
        ("TargetProcessId", wintypes.DWORD),
        ("ProcessLoopbackMode", wintypes.DWORD),
    ]


class AUDIOCLIENT_ACTIVATION_PARAMS(ctypes.Structure):
    _fields_ = [
        ("ActivationType", wintypes.DWORD),
        ("ProcessLoopbackParams", AUDIOCLIENT_PROCESS_LOOPBACK_PARAMS),
    ]


class BLOB(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.ULONG),
        ("pBlobData", ctypes.c_void_p),
    ]


class PROPVARIANT_BLOB(ctypes.Structure):
    _fields_ = [
        ("vt", wintypes.WORD),
        ("wReserved1", wintypes.WORD),
        ("wReserved2", wintypes.WORD),
        ("wReserved3", wintypes.WORD),
        ("blob", BLOB),
    ]


class WAVEFORMATEX(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("wFormatTag", wintypes.WORD),
        ("nChannels", wintypes.WORD),
        ("nSamplesPerSec", wintypes.DWORD),
        ("nAvgBytesPerSec", wintypes.DWORD),
        ("nBlockAlign", wintypes.WORD),
        ("wBitsPerSample", wintypes.WORD),
        ("cbSize", wintypes.WORD),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


# COM Handler VTable Types
_QI_FN = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
_ADDREF_FN = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
_RELEASE_FN = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
_COMPLETED_FN = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)


class _CompletionHandlerVtbl(ctypes.Structure):
    _fields_ = [
        ("QueryInterface", _QI_FN),
        ("AddRef", _ADDREF_FN),
        ("Release", _RELEASE_FN),
        ("ActivateCompleted", _COMPLETED_FN),
    ]


class _CompletionHandlerObj(ctypes.Structure):
    _fields_ = [("lpVtbl", ctypes.POINTER(_CompletionHandlerVtbl))]


# -----------------------------------------------------------------------------
# PROCESS HELPERS (PURE WIN32 TOOLHELP / KERNEL32)
# -----------------------------------------------------------------------------
def is_pid_alive(pid):
    """Return True if a Windows process with the given PID is currently running."""
    if sys.platform != "win32" or not pid or int(pid) <= 0:
        return False
    try:
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not h:
            return False
        try:
            code = wintypes.DWORD(0)
            if kernel32.GetExitCodeProcess(h, ctypes.byref(code)):
                return int(code.value) == STILL_ACTIVE
            return False
        finally:
            kernel32.CloseHandle(h)
    except Exception:
        return False


def find_discord_root_pid():
    """Find the root-most parent PID of the active Discord / PTB / Canary process tree.
    Returns int PID if Discord is running, else None.
    """
    if sys.platform != "win32":
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        TH32CS_SNAPPROCESS = 0x00000002
        INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

        kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = wintypes.BOOL
        kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap or snap == INVALID_HANDLE_VALUE:
            return None

        procs = {}  # pid -> (ppid, exe_lower)
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            if kernel32.Process32FirstW(snap, ctypes.byref(entry)):
                while True:
                    procs[int(entry.th32ProcessID)] = (
                        int(entry.th32ParentProcessID),
                        str(entry.szExeFile).lower(),
                    )
                    if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                        break
        finally:
            kernel32.CloseHandle(snap)

        discord_pids = [pid for pid, (_, name) in procs.items() if name in DISCORD_PROCESS_NAMES]
        if not discord_pids:
            return None

        # Walk up each Discord process to its top-most Discord ancestor
        root_counts = {}
        for pid in discord_pids:
            cur = pid
            seen = set()
            while cur in procs and cur not in seen:
                seen.add(cur)
                ppid, _ = procs[cur]
                if ppid in procs and procs[ppid][1] in DISCORD_PROCESS_NAMES:
                    cur = ppid
                else:
                    break
            root_counts[cur] = root_counts.get(cur, 0) + 1

        # Pick the Discord root tree with the largest number of child processes
        best_root = max(root_counts.items(), key=lambda kv: (kv[1], -kv[0]))[0]
        return int(best_root)
    except Exception:
        return None


# -----------------------------------------------------------------------------
# LOW-LEVEL COM HELPERS
# -----------------------------------------------------------------------------
def _com_release(ptr):
    if not ptr:
        return
    try:
        vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        rel_fn = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
        rel_fn(ptr)
    except Exception:
        pass


def _activate_process_loopback_client(target_pid, include_tree=False, timeout_sec=3.0):
    """Activate an IAudioClient via ActivateAudioInterfaceAsync for Process Loopback.
    Returns (audio_client_ptr, error_str). Caller must call _com_release(audio_client_ptr).
    """
    mmdevapi = ctypes.windll.mmdevapi
    mmdevapi.ActivateAudioInterfaceAsync.argtypes = [
        wintypes.LPCWSTR,
        ctypes.POINTER(GUID),
        ctypes.POINTER(PROPVARIANT_BLOB),
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    mmdevapi.ActivateAudioInterfaceAsync.restype = ctypes.c_long

    done_evt = threading.Event()
    res = {"hr": -1, "hr_act": -1, "unk": None}
    ref_count = [1]

    def _qi(this, riid, ppv):
        if not ppv:
            return -2147467261  # E_POINTER
        raw = ctypes.string_at(riid, 16)
        if raw in (_IID_IUNKNOWN_BYTES, _IID_IHANDLER_BYTES, _IID_IAGILE_BYTES):
            ppv[0] = this
            ref_count[0] += 1
            return S_OK
        ppv[0] = None
        return E_NOINTERFACE

    def _addref(this):
        ref_count[0] += 1
        return ref_count[0]

    def _release(this):
        ref_count[0] = max(0, ref_count[0] - 1)
        return ref_count[0]

    def _completed(this, op_ptr):
        try:
            vtbl = ctypes.cast(op_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            get_res = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_long),
                ctypes.POINTER(ctypes.c_void_p),
            )(vtbl[3])
            hr_act = ctypes.c_long(0)
            unk = ctypes.c_void_p(0)
            hr = get_res(op_ptr, ctypes.byref(hr_act), ctypes.byref(unk))
            res["hr"] = int(hr)
            res["hr_act"] = int(hr_act.value)
            res["unk"] = unk.value
        except Exception as e:
            res["err"] = str(e)
        finally:
            done_evt.set()
        return S_OK

    cb_qi = _QI_FN(_qi)
    cb_ar = _ADDREF_FN(_addref)
    cb_rl = _RELEASE_FN(_release)
    cb_cp = _COMPLETED_FN(_completed)
    vtbl = _CompletionHandlerVtbl(cb_qi, cb_ar, cb_rl, cb_cp)
    handler = _CompletionHandlerObj(ctypes.pointer(vtbl))

    act_params = AUDIOCLIENT_ACTIVATION_PARAMS()
    act_params.ActivationType = AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK
    act_params.ProcessLoopbackParams.TargetProcessId = int(target_pid)
    act_params.ProcessLoopbackParams.ProcessLoopbackMode = (
        PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE
        if include_tree
        else PROCESS_LOOPBACK_MODE_EXCLUDE_TARGET_PROCESS_TREE
    )

    pv = PROPVARIANT_BLOB()
    pv.vt = VT_BLOB
    pv.blob.cbSize = ctypes.sizeof(act_params)
    pv.blob.pBlobData = ctypes.addressof(act_params)

    op_ptr = ctypes.c_void_p(0)
    hr = mmdevapi.ActivateAudioInterfaceAsync(
        VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,
        ctypes.byref(IID_IAudioClient),
        ctypes.byref(pv),
        ctypes.byref(handler),
        ctypes.byref(op_ptr),
    )

    if hr != S_OK:
        if op_ptr.value:
            _com_release(op_ptr.value)
        return None, f"ActivateAudioInterfaceAsync failed: 0x{hr & 0xFFFFFFFF:08X}"

    completed = done_evt.wait(timeout_sec)
    if op_ptr.value:
        _com_release(op_ptr.value)

    if not completed:
        return None, "ActivateAudioInterfaceAsync timed out"
    if res.get("err"):
        return None, f"ActivateCompleted error: {res['err']}"
    if res["hr"] != S_OK:
        return None, f"GetActivateResult failed: 0x{res['hr'] & 0xFFFFFFFF:08X}"
    if res["hr_act"] != S_OK or not res["unk"]:
        return None, f"AudioClient activation failed: 0x{res['hr_act'] & 0xFFFFFFFF:08X}"

    return res["unk"], None


def probe_process_loopback_support():
    """Fast real probe (<50ms) to check if Windows 11 WASAPI Process Loopback works."""
    if sys.platform != "win32":
        return False, "Non-Windows platform"

    result = {"ok": False, "detail": "Not tested"}

    def _worker():
        ole32 = ctypes.windll.ole32
        co_hr = ole32.CoInitializeEx(None, COINIT_MULTITHREADED)
        ac_ptr = None
        cap_ptr = None
        try:
            ac_ptr, err = _activate_process_loopback_client(
                os.getpid(), include_tree=False, timeout_sec=2.0
            )
            if err or not ac_ptr:
                result["detail"] = err or "Activation returned null"
                return

            ac_vtbl = ctypes.cast(ac_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            init_fn = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.c_int,
                wintypes.DWORD,
                ctypes.c_longlong,
                ctypes.c_longlong,
                ctypes.c_void_p,
                ctypes.c_void_p,
            )(ac_vtbl[3])

            wfx = WAVEFORMATEX(
                1,
                CHANNELS,
                SAMPLE_RATE,
                SAMPLE_RATE * BYTES_PER_FRAME,
                BYTES_PER_FRAME,
                BITS_PER_SAMPLE,
                0,
            )
            flags = (
                AUDCLNT_STREAMFLAGS_LOOPBACK
                | AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM
                | AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY
            )
            hr_i = init_fn(ac_ptr, AUDCLNT_SHAREMODE_SHARED, flags, 2000000, 0, ctypes.byref(wfx), None)
            if hr_i != S_OK:
                result["detail"] = f"IAudioClient::Initialize failed: 0x{hr_i & 0xFFFFFFFF:08X}"
                return

            get_svc = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.POINTER(GUID),
                ctypes.POINTER(ctypes.c_void_p),
            )(ac_vtbl[14])
            cap = ctypes.c_void_p(0)
            hr_s = get_svc(ac_ptr, ctypes.byref(IID_IAudioCaptureClient), ctypes.byref(cap))
            if hr_s != S_OK or not cap.value:
                result["detail"] = f"GetService(IAudioCaptureClient) failed: 0x{hr_s & 0xFFFFFFFF:08X}"
                return
            cap_ptr = cap.value
            result["ok"] = True
            result["detail"] = "WASAPI Process Loopback ready (48kHz Stereo s16le)"
        except Exception as e:
            result["detail"] = str(e)
        finally:
            if cap_ptr:
                _com_release(cap_ptr)
            if ac_ptr:
                _com_release(ac_ptr)
            if co_hr in (0, 1):
                ole32.CoUninitialize()

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    t.join(timeout=3.0)
    return result["ok"], result["detail"]


# -----------------------------------------------------------------------------
# CONTINUOUS CAPTURE WORKER
# -----------------------------------------------------------------------------
class ProcessLoopbackCapturer:
    """Runs a dedicated non-blocking thread capturing 48kHz Stereo s16le PCM via
    Windows 11 WASAPI Process Loopback (include or exclude a target PID tree).
    """

    def __init__(self, name, target_pid, include_tree, on_chunk, on_error=None):
        self.name = name
        self.target_pid = int(target_pid)
        self.include_tree = bool(include_tree)
        self.on_chunk = on_chunk
        self.on_error = on_error
        self._stop_event = threading.Event()
        self._ready_event = threading.Event()
        self._thread = None
        self.active = False
        self.last_error = None

    def start(self, wait_ready_sec=1.5):
        if self._thread and self._thread.is_alive():
            return self.active
        self._stop_event.clear()
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run, name=f"WASAPI-{self.name}", daemon=True)
        self._thread.start()
        self._ready_event.wait(timeout=wait_ready_sec)
        return self.active

    def stop(self):
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self.active = False

    def _run(self):
        ole32 = ctypes.windll.ole32
        co_hr = ole32.CoInitializeEx(None, COINIT_MULTITHREADED)
        ac_ptr = None
        cap_ptr = None
        started = False
        try:
            ac_ptr, err = _activate_process_loopback_client(
                self.target_pid, include_tree=self.include_tree, timeout_sec=3.0
            )
            if err or not ac_ptr:
                self.last_error = err or "Activation failed"
                self._ready_event.set()
                if self.on_error:
                    self.on_error(self.last_error)
                return

            ac_vtbl = ctypes.cast(ac_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            init_fn = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.c_int,
                wintypes.DWORD,
                ctypes.c_longlong,
                ctypes.c_longlong,
                ctypes.c_void_p,
                ctypes.c_void_p,
            )(ac_vtbl[3])
            start_fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(ac_vtbl[10])
            stop_fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(ac_vtbl[11])
            get_svc = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.POINTER(GUID),
                ctypes.POINTER(ctypes.c_void_p),
            )(ac_vtbl[14])

            wfx = WAVEFORMATEX(
                1,
                CHANNELS,
                SAMPLE_RATE,
                SAMPLE_RATE * BYTES_PER_FRAME,
                BYTES_PER_FRAME,
                BITS_PER_SAMPLE,
                0,
            )
            flags = (
                AUDCLNT_STREAMFLAGS_LOOPBACK
                | AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM
                | AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY
            )
            hr_i = init_fn(ac_ptr, AUDCLNT_SHAREMODE_SHARED, flags, 2000000, 0, ctypes.byref(wfx), None)
            if hr_i != S_OK:
                self.last_error = f"IAudioClient::Initialize failed: 0x{hr_i & 0xFFFFFFFF:08X}"
                self._ready_event.set()
                if self.on_error:
                    self.on_error(self.last_error)
                return

            cap = ctypes.c_void_p(0)
            hr_s = get_svc(ac_ptr, ctypes.byref(IID_IAudioCaptureClient), ctypes.byref(cap))
            if hr_s != S_OK or not cap.value:
                self.last_error = f"GetService failed: 0x{hr_s & 0xFFFFFFFF:08X}"
                self._ready_event.set()
                if self.on_error:
                    self.on_error(self.last_error)
                return
            cap_ptr = cap.value

            hr_st = start_fn(ac_ptr)
            if hr_st != S_OK:
                self.last_error = f"IAudioClient::Start failed: 0x{hr_st & 0xFFFFFFFF:08X}"
                self._ready_event.set()
                if self.on_error:
                    self.on_error(self.last_error)
                return

            started = True
            self.active = True
            self.last_error = None
            self._ready_event.set()

            cap_vtbl = ctypes.cast(cap_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            get_buffer = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
                ctypes.POINTER(wintypes.UINT),
                ctypes.POINTER(wintypes.DWORD),
                ctypes.POINTER(ctypes.c_uint64),
                ctypes.POINTER(ctypes.c_uint64),
            )(cap_vtbl[3])
            release_buffer = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT)(cap_vtbl[4])
            get_next_pkt = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.UINT))(cap_vtbl[5])

            pkt_frames = wintypes.UINT(0)
            data_ptr = ctypes.c_void_p(0)
            num_frames = wintypes.UINT(0)
            buf_flags = wintypes.DWORD(0)
            dev_pos = ctypes.c_uint64(0)
            qpc_pos = ctypes.c_uint64(0)

            while not self._stop_event.is_set():
                hr_n = get_next_pkt(cap_ptr, ctypes.byref(pkt_frames))
                if hr_n != S_OK:
                    self.last_error = f"GetNextPacketSize failed: 0x{hr_n & 0xFFFFFFFF:08X}"
                    break

                if pkt_frames.value == 0:
                    time.sleep(0.008)
                    continue

                while pkt_frames.value > 0 and not self._stop_event.is_set():
                    hr_b = get_buffer(
                        cap_ptr,
                        ctypes.byref(data_ptr),
                        ctypes.byref(num_frames),
                        ctypes.byref(buf_flags),
                        ctypes.byref(dev_pos),
                        ctypes.byref(qpc_pos),
                    )
                    if hr_b != S_OK:
                        break

                    n_fr = int(num_frames.value)
                    mono_end = time.monotonic()
                    if n_fr > 0:
                        byte_len = n_fr * BYTES_PER_FRAME
                        if (buf_flags.value & AUDCLNT_BUFFERFLAGS_SILENT) or not data_ptr.value:
                            pcm = b"\x00" * byte_len
                        else:
                            pcm = ctypes.string_at(data_ptr.value, byte_len)
                        mono_start = mono_end - (n_fr / float(SAMPLE_RATE))
                        try:
                            self.on_chunk(mono_start, pcm)
                        except Exception:
                            pass

                    release_buffer(cap_ptr, n_fr)
                    hr_n = get_next_pkt(cap_ptr, ctypes.byref(pkt_frames))
                    if hr_n != S_OK:
                        break

            if started and ac_ptr:
                try:
                    stop_fn(ac_ptr)
                except Exception:
                    pass
        except Exception as e:
            self.last_error = str(e)
            if self.on_error:
                self.on_error(self.last_error)
        finally:
            self.active = False
            self._ready_event.set()
            if cap_ptr:
                _com_release(cap_ptr)
            if ac_ptr:
                _com_release(ac_ptr)
            if co_hr in (0, 1):
                ole32.CoUninitialize()
