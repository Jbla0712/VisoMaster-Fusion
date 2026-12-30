# Live window capture

VisoMaster Fusion can use any open window as a live input source, the same way it uses a webcam or a video file. The feature lives in `app/helpers/window_capture.py` and needs no extra dependency: window enumeration and frame capture go through the Win32 API via `ctypes`.

## Use

1. Open the window you want to capture.
2. Tick the **Window Capture** filter in the target videos panel. Every visible, titled top-level window is enumerated and added to the list with a thumbnail. Windows already present are not duplicated.
3. Select the window card and start processing. Frames are read live from the window, like a webcam feed.

The **Window Capture** checkbox in the target videos filter controls whether window sources are shown in the list.

## Capture modes

Set in **Settings → Webcam and Virtualcam Settings → Window Capture Mode**:

| Mode | Behaviour |
| --- | --- |
| **Auto** (default) | Uses a fast screen BitBlt while the window is unobstructed, and switches to PrintWindow as soon as something is drawn on top of it. |
| **Fast** | Always BitBlts the screen region covered by the window. The cheapest path, but overlapping windows leak into the frame. |
| **Window** | Always renders the window itself with PrintWindow, independently of anything on top (OBS-like window capture). If PrintWindow returns a fully black bitmap — typical for GPU-composited windows — it falls back to the screen region so you never get black frames. |

Occlusion is detected by hit-testing five points inside the window (inset corners plus centre) with `WindowFromPoint` and comparing each hit's top-level ancestor with the target's. A false negative only costs a slower frame; a false positive behaves exactly like the Fast mode.

## Filtering

Enumerated windows must be visible, titled, and at least 120×80 pixels. Skipped: tool windows (`WS_EX_TOOLWINDOW`), owned dialogs and tooltips, cloaked windows from other virtual desktops (`DWMWA_CLOAKED`), the shell window, and duplicate titles. The list is sorted alphabetically.

## Implementation notes

- `WindowCaptureSource` mimics the subset of the OpenCV `VideoCapture` API used across the app (`isOpened`, `read`, `get`, `set`, `release`), so it can be dropped into every code path expecting a capture object.
- The GDI memory DC and DIB bitmap are cached and reused between same-size frames; they are dropped on resize or release.
- `GetDIBits` writes straight into a NumPy buffer, avoiding an extra copy when the row stride needs no padding.
- Frame size follows the window: resizing the captured window changes the reported width and height.
- Processing behaves like a webcam source: stopping does not close the feed, and re-opening prepares the source for the next play.

## Limitations

- Windows only.
- DRM-protected or hardware-overlay content may render black in PrintWindow mode; Auto and Fast fall back to the screen region.
- Capturing a window that covers VisoMaster Fusion itself is a bad idea: the two captures then compete for the same screen area.