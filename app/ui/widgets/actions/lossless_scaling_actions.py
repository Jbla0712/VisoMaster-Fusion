"""UI actions for the optional Lossless Scaling companion integration."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtCore, QtWidgets

from app.helpers.lsfg_bridge import LosslessScalingBridge
from app.ui.widgets.actions.common_actions import create_and_show_toast_message

if TYPE_CHECKING:
    from app.ui.main_ui import MainWindow


def _restore_visomaster_foreground(main_window: "MainWindow") -> None:
    """Restore VisoMaster above the briefly opened Lossless Scaling window."""
    if not LosslessScalingBridge.supported_platform():
        return
    try:
        import ctypes

        hwnd = int(main_window.winId())
        user32 = ctypes.windll.user32
        # SW_RESTORE also brings back a minimized VisoMaster window.
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
        user32.SetActiveWindow(hwnd)
    except Exception as exc:  # best effort: Windows may deny foreground activation
        print(f"[WARN] Could not restore VisoMaster to the foreground: {exc}")


def _minimize_lossless_scaling_window() -> None:
    """Minimize the LS control window after its global hotkey is handled.

    When Lossless Scaling's own "Minimize to tray" option is enabled, this
    keeps its window out of the Windows taskbar while leaving LS running.
    """
    if not LosslessScalingBridge.supported_platform():
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32

        @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        def enum_proc(hwnd: int, _lparam: int) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            title = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, title, length + 1)
            if "lossless scaling" in title.value.casefold():
                # Ask LS to minimize itself so its own tray preference is honored.
                user32.PostMessageW(hwnd, 0x0112, 0xF020, 0)  # WM_SYSCOMMAND / SC_MINIMIZE
            return True

        user32.EnumWindows(enum_proc, 0)
    except Exception as exc:
        print(f"[WARN] Could not minimize the Lossless Scaling window: {exc}")


def toggle_lossless_scaling(main_window: "MainWindow", enabled: bool) -> None:
    """Launch LS if needed, then send its configured global hotkey."""
    if not LosslessScalingBridge.supported_platform():
        create_and_show_toast_message(
            main_window,
            "Lossless Scaling",
            "This integration is available on Windows only.",
            "warning",
        )
        button = getattr(main_window, "losslessScalingButton", None)
        if button is not None:
            button.blockSignals(True)
            button.setChecked(False)
            button.blockSignals(False)
        return

    executable_setting = str(
        main_window.control.get("LosslessScalingPathText", "") or ""
    ).strip()
    hotkey = str(
        main_window.control.get("LosslessScalingHotkeyText", "F8") or "F8"
    ).strip()
    bridge = LosslessScalingBridge(executable_setting or None)

    if enabled:
        executable = bridge.find_executable()
        if executable is None:
            hint = (
                "Select LosslessScaling.exe in Settings > Video Playback Settings, "
                "or leave the path empty for automatic Steam discovery."
            )
            create_and_show_toast_message(
                main_window, "Lossless Scaling not found", hint, "error"
            )
            button = getattr(main_window, "losslessScalingButton", None)
            if button is not None:
                button.blockSignals(True)
                button.setChecked(False)
                button.blockSignals(False)
            return

        was_running = bridge.status().running
        try:
            bridge.launch()
        except Exception as exc:
            create_and_show_toast_message(
                main_window, "Could not launch Lossless Scaling", str(exc), "error"
            )
            button = getattr(main_window, "losslessScalingButton", None)
            if button is not None:
                button.blockSignals(True)
                button.setChecked(False)
                button.blockSignals(False)
            return

        # Give a fresh LS process time to initialize its registered hotkey.
        delay_ms = 1800 if not was_running else 180
    else:
        # The same LS hotkey toggles scaling/frame generation off.
        delay_ms = 100

    def restore_and_send() -> None:
        _restore_visomaster_foreground(main_window)

        def send_configured_hotkey() -> None:
            try:
                LosslessScalingBridge.send_hotkey(hotkey)
                if enabled:
                    # Let LS consume the global hotkey before hiding its UI.
                    QtCore.QTimer.singleShot(450, _minimize_lossless_scaling_window)
            except Exception as exc:
                create_and_show_toast_message(
                    main_window, "Lossless Scaling hotkey error", str(exc), "error"
                )
                button = getattr(main_window, "losslessScalingButton", None)
                if button is not None:
                    button.blockSignals(True)
                    button.setChecked(False)
                    button.blockSignals(False)

        QtCore.QTimer.singleShot(180, send_configured_hotkey)

    QtCore.QTimer.singleShot(delay_ms, restore_and_send)
