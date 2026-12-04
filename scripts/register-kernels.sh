#!/usr/bin/env bash
# Idempotent: registers the kernels that conda packages don't register themselves, all inside
# the pixi env ($CONDA_PREFIX/share/jupyter/kernels), so nothing leaks into ~/.local/share/jupyter.
# Runs automatically before `pixi run lab`; safe to run any number of times.
set -euo pipefail
: "${CONDA_PREFIX:?run via 'pixi run register-kernels'}"
KDIR="$CONDA_PREFIX/share/jupyter/kernels"
mkdir -p "$KDIR"

# Rust (evcxr_jupyter from conda-forge; uses the env's rustc/cargo)
if [[ ! -f "$KDIR/rust/kernel.json" ]] || ! grep -q "$CONDA_PREFIX/bin/evcxr_jupyter" "$KDIR/rust/kernel.json"; then
  JUPYTER_PATH="$CONDA_PREFIX/share/jupyter/" evcxr_jupyter --install >/dev/null
  echo "registered: rust (evcxr)"
fi

# TypeScript (Deno). deno only installs to the user dir, so install into a scratch HOME and move it.
if [[ ! -f "$KDIR/deno/kernel.json" ]] || ! grep -q "$CONDA_PREFIX/bin/deno" "$KDIR/deno/kernel.json"; then
  tmp=$(mktemp -d)
  HOME="$tmp" XDG_DATA_HOME="$tmp/.local/share" deno jupyter --install --force -d "TypeScript (Deno)" >/dev/null 2>&1
  src=$(dirname "$(find "$tmp" -name kernel.json -path '*kernels/deno/*' | head -1)")
  rm -rf "$KDIR/deno" && cp -r "$src" "$KDIR/deno" && rm -rf "$tmp"
  echo "registered: deno"
fi

# Java (JJava wheel ships a kernelspec whose argv says plain "java"): pin it to the env's JDK.
python - "$KDIR/java/kernel.json" "$CONDA_PREFIX/bin/java" <<'PY'
import json, sys
path, java = sys.argv[1], sys.argv[2]
k = json.load(open(path))
changed = k["argv"][0] != java or k["display_name"] != "Java (JJava)"
k["argv"][0] = java
k["display_name"] = "Java (JJava)"
if changed:
    # write-then-rename: the wheel's file may be a hardlink into uv's cache; never edit it in place
    import os
    with open(path + ".tmp", "w") as f:
        json.dump(k, f, indent=2)
    os.replace(path + ".tmp", path)
    print("registered: java (jjava)")
PY

# %%cpp magic: auto-load in every Python kernel of this env.
mkdir -p "$CONDA_PREFIX/etc/ipython"
cfg="$CONDA_PREFIX/etc/ipython/ipython_kernel_config.py"
want='c.InteractiveShellApp.extensions = ["cppmagic"]'
if ! grep -qxF "$want" "$cfg" 2>/dev/null; then
  printf '# written by scripts/register-kernels.sh\n%s\n' "$want" > "$cfg"
  echo "enabled: %%cpp magic"
fi
