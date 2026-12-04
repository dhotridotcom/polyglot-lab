import nbformat as nbf
from nbformat.v4 import new_notebook, new_code_cell as C, new_markdown_cell as M

def ks(name, display, lang):
    return {"kernelspec": {"name": name, "display_name": display, "language": lang}}

BOND = "5y annual-pay bond, 4% coupon, priced at 4.5% yield: expect price 97.8050, Macaulay duration 4.6251"

nbs = {
"01-python.ipynb": (ks("python3", "Python 3 (ipykernel)", "python"), [
 M("# Python\n" + BOND),
 C("import sys, numpy as np, pandas as pd\nprint(sys.version)\n\ncf = np.array([4, 4, 4, 4, 104.0]); t = np.arange(1, 6); y = 0.045\ndf = (1 + y) ** -t\nprice = cf @ df\nmacd = (t * cf * df).sum() / price\nprint(f'price={price:.4f}  macaulay={macd:.4f}')\npd.DataFrame({'t': t, 'cf': cf, 'df': df, 'pv': cf * df}).round(6)"),
]),
"02-cpp-magic.ipynb": (ks("python3", "Python 3 (ipykernel)", "python"), [
 M("# Native C++ from a Python notebook: `%%cpp`\nThe cell is compiled with the **system** g++/clang++ (real optimiser, real `-march=native`), "
   "run, and its output is shown. Rebuilds only when the cell or flags change.\n\n`%cpp_config` shows / changes the defaults."),
 C("%cpp_config"),
 C("%%cpp --time\n#include <cmath>\n#include <cstdio>\n#include <vector>\nint main() {\n    std::vector<double> cf{4, 4, 4, 4, 104};\n    double y = 0.045, p = 0, d = 0;\n    for (std::size_t i = 0; i < cf.size(); ++i) {\n        double t = i + 1, pv = cf[i] * std::pow(1 + y, -t);\n        p += pv; d += t * pv;\n    }\n    std::printf(\"price=%.4f  macaulay=%.4f\\n\", p, d / p);\n}"),
 M("Monte Carlo GBM call price vs Black-Scholes, `-O3 -march=native`, path count passed as an argument:"),
 C("%%cpp -O3 --march-native --args 4000000 --time --show\n#include <cmath>\n#include <cstdio>\n#include <cstdlib>\n#include <random>\nint main(int argc, char** argv) {\n    const long n = argc > 1 ? std::atol(argv[1]) : 1'000'000;\n    const double S = 100, K = 100, r = 0.03, sig = 0.2, T = 1;\n    std::mt19937_64 rng(42); std::normal_distribution<double> N;\n    const double drift = (r - 0.5 * sig * sig) * T, vol = sig * std::sqrt(T);\n    double sum = 0;\n    for (long i = 0; i < n; ++i) sum += std::fmax(S * std::exp(drift + vol * N(rng)) - K, 0.0);\n    auto Phi = [](double x) { return 0.5 * std::erfc(-x / std::sqrt(2.0)); };\n    double d1 = (std::log(S / K) + (r + 0.5 * sig * sig) * T) / vol, d2 = d1 - vol;\n    std::printf(\"MC  %.4f (n=%ld)\\nBS  %.4f\\n\", std::exp(-r * T) * sum / n, n, S * Phi(d1) - K * std::exp(-r * T) * Phi(d2));\n}"),
 C("%%cpp -c clang++ --std c++20 --show\n#include <iostream>\n#include <ranges>\nint main() {\n    for (int x : std::views::iota(1, 6) | std::views::transform([](int i) { return i * i; })) std::cout << x << ' ';\n    std::cout << '\\n';\n}"),
]),
"03-cpp-xeus.ipynb": (ks("xcpp23", "C++23", "cpp"), [
 M("# C++23 interpreter (xeus-cpp, Clang-Repl)\nState persists across cells, like Python. Use this for exploration; use `%%cpp` in a Python notebook for optimised builds."),
 C("#include <cmath>\n#include <iostream>\n#include <vector>\n#include <numeric>"),
 C("double price(const std::vector<double>& cf, double y) {\n    double p = 0;\n    for (std::size_t i = 0; i < cf.size(); ++i) p += cf[i] * std::pow(1 + y, -double(i + 1));\n    return p;\n}\nstd::vector<double> cf{4, 4, 4, 4, 104};"),
 C("double p = price(cf, 0.045);\ndouble num = 0;\nfor (std::size_t i = 0; i < cf.size(); ++i) num += (i + 1) * cf[i] * std::pow(1.045, -double(i + 1));\nstd::cout << \"price=\" << p << \"  macaulay=\" << num / p << std::endl;"),
 C("#if __cplusplus >= 202302L\nstd::cout << \"__cplusplus = \" << __cplusplus << \" (C++23)\" << std::endl;\n#endif"),
]),
"04-java.ipynb": (ks("java", "Java (JJava)", "java"), [
 M("# Java (JJava on OpenJDK 25)\n" + BOND + "\n\nMaven deps: `%maven groupId:artifactId:version`"),
 C("System.out.println(\"Java \" + Runtime.version());"),
 C("double[] cf = {4, 4, 4, 4, 104};\ndouble y = 0.045, p = 0, d = 0;\nfor (int i = 0; i < cf.length; i++) {\n    double pv = cf[i] * Math.pow(1 + y, -(i + 1));\n    p += pv; d += (i + 1) * pv;\n}\nString.format(\"price=%.4f  macaulay=%.4f\", p, d / p)"),
 C("record Bond(double coupon, int years) {\n    double price(double y) {\n        double p = 0;\n        for (int t = 1; t <= years; t++) p += (coupon + (t == years ? 100 : 0)) / Math.pow(1 + y, t);\n        return p;\n    }\n}\nnew Bond(4, 5).price(0.045)"),
]),
"05-rust.ipynb": (ks("rust", "Rust", "rust"), [
 M("# Rust (evcxr)\n" + BOND + "\n\nFirst cell compiles slowly (~10-30 s); later cells are incremental. Crates: `:dep rand = \"0.9\"`."),
 C("let cf = [4.0_f64, 4.0, 4.0, 4.0, 104.0];\nlet y = 0.045_f64;\nlet (p, d) = cf.iter().enumerate().fold((0.0, 0.0), |(p, d), (i, c)| {\n    let t = (i + 1) as f64;\n    let pv = c * (1.0 + y).powf(-t);\n    (p + pv, d + t * pv)\n});\nprintln!(\"price={:.4}  macaulay={:.4}\", p, d / p);"),
 C("fn ytm(cf: &[f64], target: f64) -> f64 {\n    // Newton on price(y) - target\n    let mut y: f64 = 0.05;\n    for _ in 0..50 {\n        let (mut p, mut dp) = (0.0_f64, 0.0_f64);\n        for (i, c) in cf.iter().enumerate() {\n            let t = (i + 1) as f64;\n            p += c * (1.0 + y).powf(-t);\n            dp -= t * c * (1.0 + y).powf(-t - 1.0);\n        }\n        y -= (p - target) / dp;\n    }\n    y\n}\nytm(&cf, 97.8050)"),
]),
"06-typescript.ipynb": (ks("deno", "TypeScript (Deno)", "typescript"), [
 M("# TypeScript (Deno)\n" + BOND + "\n\nnpm/jsr packages import directly: `import { z } from \"npm:zod\";`"),
 C("console.log(`Deno ${Deno.version.deno}, TypeScript ${Deno.version.typescript}`);"),
 C("const cf: number[] = [4, 4, 4, 4, 104];\nconst y = 0.045;\nconst pv = cf.map((c, i) => c * (1 + y) ** -(i + 1));\nconst price = pv.reduce((a, b) => a + b, 0);\nconst mac = pv.reduce((a, v, i) => a + (i + 1) * v, 0) / price;\n`price=${price.toFixed(4)}  macaulay=${mac.toFixed(4)}`;"),
]),
}
for fn, (meta, cells) in nbs.items():
    nb = new_notebook(cells=cells, metadata=meta)
    nbf.write(nb, f"notebooks/{fn}")
    print("wrote", fn)
