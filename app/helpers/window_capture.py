"""Windows window capture helpers.

Provides:
- ``list_capture_windows()``: enumerate visible, titled top-level windows
  suitable for live window capture (uses ctypes EnumWindows, no extra deps).
- ``WindowCaptureSource``: a ``cv2.VideoCapture``-like live source with two
  distinct capture modes (plus an adaptive default):
  * ``"fast"``   — screen BitBlt of the window region (fastest, like a screen
    grab: anything drawn on top of the window is included).
  * ``"window"`` — PrintWindow renders the window itself into a bitmap
    (independent window capture, occlusion-proof; falls back to the screen
    region for GPU-accelerated windows that render black).
  * ``"auto"``   — BitBlt while the window is unobstructed (exact and cheap),
    PrintWindow when something is drawn on top of it.

``WindowCaptureSource`` intentionally mimics the subset of the OpenCV API used
by the application (``isOpened``, ``read``, ``get``, ``set``, ``release``) so
it can be dropped into every code path that expects a video capture object.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import threading
import time
from typing import List, Optional, Tuple

import numpy as np

# =============================================================================
# Win32 constants
# =============================================================================

GW_OWNER = 4
GA_ROOT = 2
GA_ROOTOWNER = 3
WS_VISIBLE = 0x10000000
WS_EX_TOOLWINDOW = 0x00000080
DWMWA_CLOAKED = 14
SRCCOPY = 0x00CC0020
BI_RGB = 0
PW_RENDERFULLCONTENT = 0x00000002
CAPTURE_MIN_WIDTH = 120
CAPTURE_MIN_HEIGHT = 80


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wt.LONG),
        ("top", wt.LONG),
        ("right", wt.LONG),
        ("bottom", wt.LONG),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


_user32 = ctypes.windll.user32
_gdi32 = ctypes.windll.gdi32
_dwqm = None
try:
    _dwqm = ctypes.windll.dwmapi
except (OSError, AttributeError):
    pass


# =============================================================================
# Window enumeration
# =============================================================================


def _get_window_title(hwnd: int) -> str:
    length = _user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buffer = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value.strip()


def _is_window_cloaked(hwnd: int) -> bool:
    """True when DWM reports the window as cloaked (UWP virtual desktops)."""
    if _dwqm is None:
        return False
    cloaked = wt.DWORD(0)
    try:
        result = _dwqm.DwmGetWindowAttribute(
            wt.HWND(hwnd), wt.DWORD(DWMWA_CLOAKED), ctypes.byref(cloaked), ctypes.sizeof(cloaked)
        )
        return result == 0 and cloaked.value != 0
    except Exception:
        return False


def _get_visible_bounds(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    """Return (left, top, width, height) of a window's frame in physical pixels."""
    rect = RECT()
    if not _user32.GetWindowRect(wt.HWND(hwnd), ctypes.byref(rect)):
        return None
    left, top = rect.left, rect.top
    width = rect.right - rect.left
    height = rect.bottom - rect.top
    if width < CAPTURE_MIN_WIDTH or height < CAPTURE_MIN_HEIGHT:
        return None
    return left, top, width, height


def _root_owner(hwnd: int) -> int:
    """Top-level ancestor of a window handle (itself if already top-level)."""
    root = _user32.GetAncestor(wt.HWND(hwnd), GA_ROOT)
    return int(root) if root else int(hwnd)


def list_capture_windows() -> List[dict]:
    """Enumerate candidate top-level windows for live window capture.

    Returns a list of dicts with keys ``hwnd``, ``title``, ``width`` and
    ``height``. The list is sorted by title (case-insensitive).
    """
    results: List[dict] = []
    seen_titles: set = set()

    enum_proc = ctypes.WINFUNCTYPE(
        wt.BOOL, wt.HWND, wt.LPARAM
    )  # BOOL callback with WNDENUMPROC-style signature

    def _callback(hwnd: int, lparam: int) -> int:  # BOOL: keep enumerating
        try:
            if not _user32.IsWindowVisible(wt.HWND(hwnd)):
                return 1
            ex_style = _user32.GetWindowLongW(wt.HWND(hwnd), WS_EX_TOOLWINDOW) & 0xFFFFFFFF
            if ex_style & WS_EX_TOOLWINDOW:
                return 1
            owner = _user32.GetWindow(wt.HWND(hwnd), GW_OWNER)
            if owner:
                return 1  # Owned dialog / tooltip: not a primary app window
            title = _get_window_title(hwnd)
            if not title:
                return 1
            if title.strip().casefold() == "program manager":
                return 1  # Desktop shell window
            if _is_window_cloaked(hwnd):
                return 1
            bounds = _get_visible_bounds(hwnd)
            if bounds is None:
                return 1
            key = title.casefold()
            if key in seen_titles:
                return 1
            seen_titles.add(key)
            left, top, width, height = bounds
            results.append(
                {
                    "hwnd": int(hwnd),
                    "title": title,
                    "width": width,
                    "height": height,
                    "x": left,
                    "y": top,
                }
            )
        except Exception:
            pass
        return 1

    callback = enum_proc(_callback)
    try:
        _user32.EnumWindows(callback, 0)
    except Exception:
        pass

    results.sort(key=lambda entry: entry["title"].casefold())
    return results


# =============================================================================
# WindowCaptureSource (cv2.VideoCapture-like)
# =============================================================================

CAPTURE_MODES = ("auto", "fast", "window")

# Friendly aliases accepted from settings/UI strings.
_MODE_ALIASES = {
    "auto": "auto",
    "hybride": "auto",
    "adaptive": "auto",
    "fast": "fast",
    "screen": "fast",
    "rapide": "fast",
    "window": "window",
    "fenetre": "window",
    "independent": "window",
}


def normalize_capture_mode(value) -> str:
    """Map a settings/UI value to one of :data:`CAPTURE_MODES` (default "auto")."""
    if isinstance(value, str):
        mapped = _MODE_ALIASES.get(value.strip().casefold())
        if mapped is not None:
            return mapped
    return "auto"


class WindowCaptureSource:
    """Live window source bound to a window handle.

    Two distinct capture modes (``mode``):
    - ``"fast"``: BitBlt the screen region covered by the window — fastest,
      but anything drawn on top leaks into the frame (classic screen grab).
    - ``"window"``: PrintWindow renders the window itself — independent of
      anything drawn on top (OBS-like window capture); falls back to the
      screen region for GPU-accelerated windows that render black.
    - ``"auto"`` (default): BitBlt while unobstructed, PrintWindow when
      covered — fast in the common case, occlusion-proof when needed.

    Mimics the OpenCV ``VideoCapture`` interface subset used across the app:
    ``isOpened()``/``isOpened``, ``read()`` -> ``(ret, frame_bgr)``,
    ``get(prop)``/``set(prop, value)`` and ``release()``.
    """

    CAP_PROP_FPS = 5
    CAP_PROP_FRAME_WIDTH = 3
    CAP_PROP_FRAME_HEIGHT = 4

    def __init__(self, hwnd: int, title: str = "", fps: float = 60.0, mode: str = "auto"):
        self._hwnd = int(hwnd)
        self.title = (title or _get_window_title(self._hwnd)) if hwnd else title
        self._fps = float(fps) if fps and fps > 0 else 60.0
        self._mode = normalize_capture_mode(mode)
        self._lock = threading.Lock()
        self._released = False
        # The app probes captures for this attribute to detect GPU-backed reads.
        self.is_gpu_backed = False
        # Cache the last known frame size for get(CAP_PROP_FRAME_*)
        self._width = 0
        self._height = 0
        # Top-level ancestor, used by the occlusion check on every read.
        self._root = _root_owner(self._hwnd)
        # Cached GDI memory DC + DIB bitmap, reused across same-size frames
        # (avoids recreating them on every read; dropped on resize/release).
        self._gdi = None
        bounds = self._query_bounds()
        if bounds is not None:
            self._width, self._height = bounds[2], bounds[3]

    # -- cv2.VideoCapture-compatible surface --------------------------------

    def isOpened(self) -> bool:
        with self._lock:
            return self._window_is_valid()

    @property
    def is_opened(self) -> bool:
        return self.isOpened()

    def get(self, prop: int) -> float:
        if prop == self.CAP_PROP_FPS:
            return self._fps
        if prop == self.CAP_PROP_FRAME_WIDTH:
            return float(self._width)
        if prop == self.CAP_PROP_FRAME_HEIGHT:
            return float(self._height)
        return 0.0

    def set(self, prop: int, value) -> bool:
        # Live capture: resolution/FPS are advisory; window size rules.
        return True

    def release(self) -> None:
        self._released = True
        self._dispose_gdi()

    # -- Internals -------------------------------------------------------------

    def _window_is_valid(self) -> bool:
        if self._released or not self._hwnd:
            return False
        return bool(_user32.IsWindow(wt.HWND(self._hwnd)))

    def _query_bounds(self) -> Optional[Tuple[int, int, int, int]]:
        return _get_visible_bounds(self._hwnd)

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        with self._lock:
            if not self._window_is_valid():
                return False, None
            bounds = self._query_bounds()
            if bounds is None:
                return False, None
            left, top, width, height = bounds
            mode = self._mode
            if mode == "auto":
                # Adaptive: cheap screen BitBlt while nothing covers the
                # window, occlusion-proof PrintWindow once something does.
                mode = "fast" if self._is_unobstructed(left, top, width, height) else "window"
            frame = None
            if mode == "fast":
                frame = self._bitblt_region(left, top, width, height)
            else:
                frame = self._printwindow_region(left, top, width, height)
                if frame is not None and self._is_black_frame(frame):
                    # GPU-accelerated window: PrintWindow renders black.
                    frame = None
            if frame is None:
                # Last resort (and the only backend of "fast" mode): screen region.
                frame = self._bitblt_region(left, top, width, height)
            if frame is None:
                return False, None
            self._width, self._height = width, height
            return True, frame

    def _is_unobstructed(self, left: int, top: int, width: int, height: int) -> bool:
        """True when no foreign window is drawn on top of the target window.

        Hit-tests five points (inset corners + centre) with WindowFromPoint and
        compares each hit's top-level ancestor with the target's. A false
        negative only costs a slower PrintWindow frame; a false positive would
        behave exactly like the old screen-region capture.
        """
        margin_x = max(2, width // 10)
        margin_y = max(2, height // 10)
        points = (
            (left + margin_x, top + margin_y),
            (left + width - margin_x, top + margin_y),
            (left + margin_x, top + height - margin_y),
            (left + width - margin_x, top + height - margin_y),
            (left + width // 2, top + height // 2),
        )
        try:
            for x, y in points:
                hit = _user32.WindowFromPoint(wt.POINT(int(x), int(y)))
                if not hit:
                    return False
                if _root_owner(int(hit)) != self._root:
                    return False
            return True
        except Exception:
            return False

    @staticmethod
    def _is_black_frame(frame: np.ndarray) -> bool:
        """True when the frame contains no visible content at all.

        PrintWindow returns an all-black bitmap for windows that render
        through the GPU (DirectComposition/hardware overlays); detecting that
        lets us switch to the BitBlt path instead of yielding black frames.
        """
        try:
            # Sample a coarse grid: cheap even for large frames.
            step = max(1, min(frame.shape[0], frame.shape[1]) // 32)
            sample = frame[::step, ::step]
            return not bool(sample.any())
        except Exception:
            return False

    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Alias kept for symmetry with other helpers."""
        return self.read()

    # -- Capture backends -------------------------------------------------------

    def _get_target_dc(self, width: int, height: int):
        """Return ``(screen_dc, mem_dc, bitmap)`` for a frame of the given size.

        The memory DC and DIB bitmap are cached and reused across frames of
        the same size (the expensive part of a capture); the screen DC is
        acquired per call and must be released by the caller.
        """
        gdi = self._gdi
        if gdi is not None and gdi["width"] == width and gdi["height"] == height:
            return _user32.GetDC(None), gdi["mem_dc"], gdi["bitmap"]
        self._dispose_gdi()
        screen_dc = _user32.GetDC(None)
        if not screen_dc:
            return None, None, None
        mem_dc = _gdi32.CreateCompatibleDC(screen_dc)
        bitmap = _gdi32.CreateCompatibleBitmap(screen_dc, width, height) if mem_dc else None
        if not mem_dc or not bitmap:
            if mem_dc:
                _gdi32.DeleteDC(mem_dc)
            if bitmap:
                _gdi32.DeleteObject(bitmap)
            _user32.ReleaseDC(None, screen_dc)
            return None, None, None
        old_bmp = _gdi32.SelectObject(mem_dc, bitmap)
        self._gdi = {
            "mem_dc": mem_dc,
            "bitmap": bitmap,
            "old": old_bmp,
            "width": width,
            "height": height,
        }
        return screen_dc, mem_dc, bitmap

    def _dispose_gdi(self) -> None:
        """Free the cached memory DC and bitmap (if any)."""
        gdi = self._gdi
        self._gdi = None
        if not gdi:
            return
        try:
            if gdi.get("old"):
                _gdi32.SelectObject(gdi["mem_dc"], gdi["old"])
            if gdi.get("bitmap"):
                _gdi32.DeleteObject(gdi["bitmap"])
            if gdi.get("mem_dc"):
                _gdi32.DeleteDC(gdi["mem_dc"])
        except Exception:
            pass

    def _bitblt_region(self, left: int, top: int, width: int, height: int):
        """Fast path: BitBlt the screen region covered by the window."""
        screen_dc = None
        try:
            screen_dc, mem_dc, bitmap = self._get_target_dc(width, height)
            if not screen_dc or not mem_dc or not bitmap:
                return None
            ok = _gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, left, top, SRCCOPY)
            if not ok:
                self._dispose_gdi()  # Force recreation on the next frame.
                return None
            return self._dib_to_bgr(mem_dc, bitmap, width, height)
        except Exception:
            return None
        finally:
            if screen_dc:
                _user32.ReleaseDC(None, screen_dc)

    def _printwindow_region(self, left: int, top: int, width: int, height: int):
        """Independent path: PrintWindow renders the window into a DC."""
        screen_dc = None
        try:
            screen_dc, mem_dc, bitmap = self._get_target_dc(width, height)
            if not screen_dc or not mem_dc or not bitmap:
                return None
            ok = _user32.PrintWindow(wt.HWND(self._hwnd), mem_dc, PW_RENDERFULLCONTENT)
            if not ok:
                self._dispose_gdi()  # Force recreation on the next frame.
                return None
            return self._dib_to_bgr(mem_dc, bitmap, width, height)
        except Exception:
            return None
        finally:
            if screen_dc:
                _user32.ReleaseDC(None, screen_dc)

    def _dib_to_bgr(self, mem_dc, bitmap, width: int, height: int):
        """GetDIBits (top-down, 24bpp) straight into a BGR numpy array."""
        header = BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        header.biWidth = width
        header.biHeight = -height  # Negative: top-down orientation
        header.biPlanes = 1
        header.biBitCount = 24
        header.biCompression = BI_RGB
        stride = ((width * 3 + 3) // 4) * 4
        # Write directly into a numpy buffer: no ctypes array allocation and,
        # when the stride needs no padding (most widths), no copy at all.
        buffer = np.empty((height, stride), dtype=np.uint8)
        scanned = _gdi32.GetDIBits(
            mem_dc,
            bitmap,
            0,
            height,
            buffer.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),
            ctypes.byref(header),
            0,  # DIB_RGB_COLORS
        )
        if scanned == 0:
            return None
        if stride == width * 3:
            return buffer.reshape(height, width, 3)
        return np.ascontiguousarray(buffer[:, : width * 3]).reshape(height, width, 3)