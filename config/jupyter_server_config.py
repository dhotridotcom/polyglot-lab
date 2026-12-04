# Loaded by `pixi run lab` (via JUPYTER_CONFIG_PATH set in pixi.toml).
c = get_config()  # noqa: F821

# Localhost only. WSL2 forwards Windows' localhost:8888 to this port.
c.ServerApp.ip = "127.0.0.1"
c.ServerApp.port = 8888
c.ServerApp.port_retries = 0          # fail loudly instead of silently moving to 8889
c.ServerApp.open_browser = False      # open it from the Windows browser instead

# Memory hygiene for a 16 GB laptop: shut down kernels idle for 30 minutes.
# cull_connected = False keeps kernels that still have an open notebook tab, so a long-lived
# calibration/curve in memory isn't lost just because you went to lunch. Set True to cull those too.
c.MappingKernelManager.cull_idle_timeout = 30 * 60
c.MappingKernelManager.cull_interval = 5 * 60
c.MappingKernelManager.cull_connected = False
c.MappingKernelManager.cull_busy = False
c.TerminalManager.cull_inactive_timeout = 60 * 60
c.TerminalManager.cull_interval = 5 * 60

# File browser root: $LAB_ROOT if set, else your WSL home (keep work on the Linux filesystem,
# not /mnt/c, for speed).
import os  # noqa: E402
c.ServerApp.root_dir = os.environ.get("LAB_ROOT") or os.path.expanduser("~")
