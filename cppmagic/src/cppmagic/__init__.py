"""%%cpp cell magic: compile the cell with a real compiler (g++ / clang++), run it, show output.

Usage in a Python notebook (the extension is auto-loaded in this lab):

    %%cpp                                   # defaults: $CPPMAGIC_CXX or g++, -O2 -std=c++23
    %%cpp -c clang++ -O3 --march-native
    %%cpp --flags "-O3 -ffast-math -fopenmp" --args 1000000
    %%cpp --std c++20 -l tbb --time
    %%cpp --show                            # print the compile command, then build and run

    %cpp_config                             # show defaults
    %cpp_config -c clang++ -O3              # change defaults for this kernel

Builds are cached in ~/.cache/cppmagic by a hash of (source, compiler, flags), so re-running an
unchanged cell does not recompile. Binaries are built and run by the system toolchain
(/usr/bin/g++ etc.), not the conda env's clang used by xeus-cpp.
"""

from __future__ import annotations

import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

from IPython.core.magic import Magics, cell_magic, line_magic, magics_class
from IPython.core.magic_arguments import argument, magic_arguments, parse_argstring

__version__ = "0.1.0"

CACHE_DIR = Path(os.environ.get("CPPMAGIC_CACHE", Path.home() / ".cache" / "cppmagic"))


def _resolve_compiler(name: str) -> str:
    """Prefer the system compiler (/usr/bin, /usr/local/bin) over anything on the env PATH."""
    if os.path.sep in name:
        return name
    for d in ("/usr/local/bin", "/usr/bin"):
        p = Path(d) / name
        if p.exists():
            return str(p)
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"compiler '{name}' not found (try: sudo apt install g++ clang)")
    return found


def _clean_env() -> dict:
    """Environment for the system compiler/binary: drop conda-env variables that could make the
    system toolchain pick up the env's headers or libraries."""
    env = dict(os.environ)
    for k in ("CPATH", "CPLUS_INCLUDE_PATH", "C_INCLUDE_PATH", "LIBRARY_PATH", "LD_LIBRARY_PATH",
              "CXXFLAGS", "CFLAGS", "LDFLAGS", "CPPFLAGS"):
        env.pop(k, None)
    return env


@magics_class
class CppMagics(Magics):
    def __init__(self, shell):
        super().__init__(shell)
        self.compiler = os.environ.get("CPPMAGIC_CXX", "g++")
        self.std = os.environ.get("CPPMAGIC_STD", "c++23")
        self.opt = os.environ.get("CPPMAGIC_OPT", "-O2")
        self.extra = shlex.split(os.environ.get("CPPMAGIC_FLAGS", "-Wall -Wextra -pipe"))

    # ----------------------------------------------------------------- config
    @magic_arguments()
    @argument("-c", "--compiler", help="g++, clang++, g++-14, or a full path")
    @argument("--std", help="language standard, e.g. c++20, c++23, c++2c")
    @argument("-O", dest="opt", help="optimisation level: 0,1,2,3,s,fast")
    @argument("--flags", help="replace the default extra flags (quoted string)")
    @line_magic
    def cpp_config(self, line):
        """Show or set %%cpp defaults for this kernel."""
        a = parse_argstring(self.cpp_config, line)
        if a.compiler:
            self.compiler = a.compiler
        if a.std:
            self.std = a.std
        if a.opt:
            self.opt = f"-O{a.opt}"
        if a.flags is not None:
            self.extra = shlex.split(a.flags)
        try:
            ver = subprocess.run([_resolve_compiler(self.compiler), "--version"], capture_output=True,
                                 text=True, env=_clean_env()).stdout.splitlines()[0]
        except Exception as e:  # noqa: BLE001
            ver = f"<{e}>"
        print(f"compiler : {self.compiler}  ({ver})\nstd      : {self.std}\nopt      : {self.opt}\n"
              f"flags    : {' '.join(self.extra)}\ncache    : {CACHE_DIR}")

    # ------------------------------------------------------------------- cell
    @magic_arguments()
    @argument("-c", "--compiler", help="compiler for this cell (default: %%cpp_config value)")
    @argument("--std", help="language standard for this cell")
    @argument("-O", dest="opt", help="optimisation level for this cell: 0,1,2,3,s,fast")
    @argument("--flags", default="", help="extra compiler flags, appended (quoted string)")
    @argument("--march-native", action="store_true", help="add -march=native")
    @argument("-l", dest="libs", action="append", default=[], help="link a library, e.g. -l tbb")
    @argument("--args", default="", help="command-line arguments for the program (quoted string)")
    @argument("--time", action="store_true", help="report compile and run wall time")
    @argument("--show", action="store_true", help="print the compile command")
    @argument("--no-cache", action="store_true", help="always recompile")
    @argument("-o", "--output", help="also copy the built binary to this path")
    @cell_magic
    def cpp(self, line, cell):
        """Compile the cell as a C++ translation unit with a native compiler, then run it."""
        a = parse_argstring(self.cpp, line)
        cxx = _resolve_compiler(a.compiler or self.compiler)
        opt = f"-O{a.opt}" if a.opt else self.opt
        flags = [f"-std={a.std or self.std}", opt, *self.extra, *shlex.split(a.flags)]
        if a.march_native:
            flags.append("-march=native")
        libs = [f"-l{x}" for x in a.libs]

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256("\0".join([cxx, *flags, *libs, cell]).encode()).hexdigest()[:16]
        src = CACHE_DIR / f"cell_{key}.cpp"
        exe = CACHE_DIR / f"cell_{key}"
        cmd = [cxx, *flags, str(src), "-o", str(exe), *libs]
        env = _clean_env()

        if a.show:
            print("$ " + shlex.join(cmd), flush=True)
        t0 = time.perf_counter()
        if a.no_cache or not exe.exists():
            src.write_text(cell)
            r = subprocess.run(cmd, capture_output=True, text=True, env=env)
            if r.stderr:  # warnings or errors
                print(r.stderr.replace(str(src), "<cell>"), file=sys.stderr, flush=True)
            if r.returncode != 0:
                print(f"[cppmagic] compilation failed (exit {r.returncode})", file=sys.stderr)
                return
            built = True
        else:
            built = False
        t1 = time.perf_counter()

        if a.output:
            shutil.copy2(exe, a.output)

        # Stream the program's stdout/stderr into the cell as it runs.
        proc = subprocess.Popen([str(exe), *shlex.split(a.args)], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
        try:
            for out_line in proc.stdout:
                print(out_line, end="", flush=True)
            rc = proc.wait()
        except KeyboardInterrupt:  # Kernel > Interrupt stops the native program too
            proc.kill()
            proc.wait()
            print("\n[cppmagic] interrupted", file=sys.stderr)
            return
        t2 = time.perf_counter()

        if rc != 0:
            print(f"[cppmagic] program exited with code {rc}", file=sys.stderr)
        if a.time:
            ctime = f"{t1 - t0:.2f}s" if built else "cached"
            print(f"[cppmagic] compile: {ctime} | run: {t2 - t1:.3f}s | {Path(cxx).name} {' '.join(flags)}",
                  file=sys.stderr)


def load_ipython_extension(ipython):
    ipython.register_magics(CppMagics)
