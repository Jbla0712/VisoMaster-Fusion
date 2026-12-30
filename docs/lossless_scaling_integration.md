# Lossless Scaling integration

VisoMaster Fusion can launch Lossless Scaling and send its configured global Scale hotkey from the video controls. The integration does not implement or replace the LSFG engine; frame generation and scaling remain managed by Lossless Scaling.

## Setup

1. Install and configure Lossless Scaling normally.
2. In Lossless Scaling, choose the desired Frame Generation and scaling options and assign its global Scale hotkey.
3. In Lossless Scaling settings, enable **Minimize to tray** if you do not want its window to remain in the Windows taskbar after activation.
4. In VisoMaster Fusion, open **Settings → Video Playback Settings**. Select the Lossless Scaling installation folder (or enter the full `LosslessScaling.exe` path). Leave it empty to try automatic Steam discovery.
5. Set the VisoMaster hotkey field to exactly the same shortcut as the one configured in Lossless Scaling. It defaults to `F8`.

The preferences are stored locally with Windows settings and are independent of workspace files.

## Use

Click **LSFG** in the video controls to launch Lossless Scaling if it is not already running, return focus to VisoMaster, and send the configured hotkey. Click again to send the same hotkey a second time (normally toggling scaling/frame generation off). The LS window is then asked to minimize; the tray behavior depends on the **Minimize to tray** option inside Lossless Scaling.

For reliable capture, use VisoMaster in windowed or borderless-fullscreen mode. Lossless Scaling's standard capture workflow does not support ordinary exclusive fullscreen.