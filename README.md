# polyglot-lab

One pixi environment, one JupyterLab, six languages, all switchable from the browser's kernel
picker. Everything (kernels included) lives inside `.pixi/`, so nothing touches `~/.local/share/jupyter`
or your system packages. Delete `.pixi/` and it's gone.

| Kernel in the picker | What it is | Version (locked 2026-12-04) |
|---|---|---|
| Python 3 (ipykernel) | CPython + numpy/scipy/pandas/matplotlib, **`%%cpp` magic auto-loaded** | Python 3.14.10, ipykernel 7.4 |
| C++17 / C++20 / C++23 / C++23 + OpenMP | xeus-cpp (Clang-Repl, interpreted, state persists across cells) | xeus-cpp 0.11.0 on Clang 23 |
| C11 / C17 / C23 (+OpenMP) | same, C mode (shipped by xeus-cpp; ignore if you don't need them) | |
| Java (JJava) | DFLib's maintained fork of IJava | JJava 1.0a8 on OpenJDK 25 LTS |
| Rust | evcxr | evcxr 0.23.0, rustc 1.100.1 (both conda-forge) |
| TypeScript (Deno) | Deno's built-in kernel | Deno 2.9.8 / TypeScript 6.0 |

JupyterLab 4.6.7, Jupyter Server 2.21. Disk: ~3.3 GB env + ~0.6 GB pixi cache.

## Install (WSL2 Ubuntu)

```bash
# 1. pixi (once)
curl -fsSL https://pixi.sh/install.sh | sh        # then open a new shell

# 2. put this folder on the Linux filesystem (NOT /mnt/c: 10-50x slower file I/O)
cp -r /mnt/c/<where you saved it>/polyglot-lab ~/polyglot-lab
cd ~/polyglot-lab

# 3. build the env from pixi.lock and register the kernels
pixi install
pixi run kernels          # lists all 12 kernelspecs

# 4. optional: run every sample notebook headlessly (first Rust build takes ~20 s)
pixi run test
```

Prerequisites already on your machine: `g++`/`clang++` (used by `%%cpp`, and `cc` is the linker
rustc calls for evcxr). Nothing else is needed: Java, Rust, Deno and Clang for xeus-cpp all come
from conda-forge.

## Run

```bash
cd ~/polyglot-lab && pixi run lab
```

Open the `http://127.0.0.1:8888/lab?token=…` URL it prints in your **Windows** browser
(`http://localhost:8888/lab?token=…` also works). WSL2 forwards Windows' localhost to WSL's
localhost by default, so no port setup is needed. The server listens on 127.0.0.1 only.

Switching languages: Kernel ▸ Change Kernel, or the kernel name at the top right of a notebook.
Kernels start on demand and are shut down when you close them, or after 30 min idle (below).
Stop the server with Ctrl+C in the terminal (or File ▸ Shut Down).

Tip: WSL stops a distro shortly after its last terminal closes, so keep that terminal open, or run
the lab inside `tmux`.

## Configuration (`config/jupyter_server_config.py`)

- **Idle culling:** kernels idle 30 min are shut down, checked every 5 min. `cull_connected = False`
  spares kernels whose notebook tab is still open, so a calibrated curve doesn't vanish over lunch.
  Set it `True` if forgotten tabs eat your RAM. Busy kernels are never culled.
- **Root folder:** your WSL home by default. `LAB_ROOT=~/work pixi run lab` to change it.
- **Port** 8888, fails rather than silently moving if it's taken.
- `pixi run lab` sets `JUPYTER_CONFIG_PATH` to `./config`, so your own `~/.jupyter` still applies on top.

## `%%cpp`: optimised native C++ from a Python notebook

xeus-cpp is an interpreter: great for exploration, not for benchmarks. For real builds, use a
Python notebook:

```text
%%cpp                               defaults: g++ -std=c++23 -O2 -Wall -Wextra
%%cpp -c clang++ -O3 --march-native
%%cpp --flags "-ffast-math -fopenmp" --args "1000000 0.2" --time --show
%%cpp --std c++20 -l tbb
%cpp_config -c clang++ -O3          change the defaults for this kernel (no args: show them)
```

It uses the **system** compiler (`/usr/bin/g++` or `clang++`) with conda variables stripped from its
environment, caches binaries in `~/.cache/cppmagic` by hash of source + flags (an unchanged cell runs
instantly), streams program output live, and Kernel ▸ Interrupt kills the program. Defaults can
also come from `CPPMAGIC_CXX`, `CPPMAGIC_STD`, `CPPMAGIC_OPT`, `CPPMAGIC_FLAGS`. Source:
`cppmagic/src/cppmagic/__init__.py`.

## WSL2 memory (`C:\Users\<you>\.wslconfig`)

With 16 GB, give WSL a fixed budget and let it hand cache back to Windows:

```ini
[wsl2]
memory=10GB        # default is 50% of RAM; 10 GB leaves Windows + browser comfortable
swap=4GB
processors=8       # optional, defaults to all

[experimental]
autoMemoryReclaim=gradual   # current default is dropCache (frees cache at once); gradual keeps
                            # some page cache, which helps repeated compiles
sparseVhd=true              # new VHDs shrink when files are deleted
```

Then `wsl --shutdown` in PowerShell, wait ~8 s, reopen Ubuntu. (Windows 11's "WSL Settings" app
edits the same file.) Check from WSL with `free -h`.

## Day to day

| Task | Command |
|---|---|
| Add a Python package | `pixi add polars` (conda-forge) or `pixi add --pypi QuantLib` |
| Add a C++ lib for xeus-cpp | `pixi add eigen` (headers land in the env's `include/`, already on the kernel's `-I`) |
| Rust crate in a notebook | `:dep rand = "0.9"` in a cell |
| Java dependency | `%maven org.apache.commons:commons-math3:3.6.1` in a cell |
| Deno package | `import _ from "npm:lodash";` |
| Upgrade everything | `pixi update && pixi run test` |
| Re-register kernels | `pixi run register-kernels` (also runs before every `lab`) |

## Files

```
pixi.toml / pixi.lock          environment + tasks (lab, kernels, test, register-kernels)
config/jupyter_server_config.py
scripts/register-kernels.sh    idempotent: Rust + Deno kernelspecs, pins Java to env JDK, enables %%cpp
scripts/test-notebooks.sh      runs every notebook in notebooks/ with papermill
scripts/make_notebooks.py      regenerates the samples
cppmagic/                      the %%cpp IPython extension (installed editable)
notebooks/                     01-python, 02-cpp-magic, 03-cpp-xeus, 04-java, 05-rust, 06-typescript
```

Each sample prices the same 5y 4% annual bond at a 4.5% yield (price 97.8050, Macaulay duration
4.6251), so the outputs should agree across languages.
