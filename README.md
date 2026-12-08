# Optilang

A lightweight, pipeline-oriented Domain-Specific Language (DSL) designed to minimize LLM token overhead and enforce contiguous, fixed-width memory layouts.

## Motivation

Standard Python workflows introduce two bottlenecks when working with AI-assisted code generation and constrained data pipelines:

1. **Token Inflation:** Verbose syntax structures increase prompt and completion token counts.
2. **Memory Overhead:** Standard Python integers carry per-object metadata overhead (~28 bytes per `PyObject` on 64-bit systems), making tight numerical buffers memory-heavy.

Optilang addresses both using compact symbolic operators (`|>`, `?`, `:`, `~`, `!`) and explicit, fixed-width container declarations (`@arr:i16`, `@stk:i8`, `@que:i32`).

## Syntax Example

```text
struct Sensor { id: i16, temp: f32 }

fn check(data) {
    @arr:i16 data |> if(>50) { *2 } else { *0 } |> !
}
```

## Architecture & Parallel Implementations

To evaluate parsing throughput, memory footprint, and runtime ergonomics, Optilang is being developed as two independent implementations:

* **`/cpp` (C++17):** A standalone compiler frontend using a single-pass character state machine (`std::string_view` source slicing) with zero external dependencies.
* **`/python` (Python 3):** A rapid-prototyping implementation using named regular expression group matching.

Both frontends enforce identical lexical rules, default `i32` type inference, and line-isolated caret (`^`) syntax error reporting.

## Prerequisites

Ensure the following tools are installed and available in your system `PATH` before building:

* **C++17 Compiler:** `g++` (GCC 7+ / MinGW-w64) or `clang++`
* **Python:** Python 3.8 or higher

### Verify Installation
```bash
g++ --version
python --version
```

### Installing `g++` (If Missing)
* **Windows (via WinGet):**
I used WinLibs because is a clean, lightweight, pre-packaged version of GCC/MinGW that runs great on low-spec laptops without bloatware. You can use any.
  ```powershell
  winget install -e --id BrechtSanders.WinLibs.POSIX.UCRT
  ```
  *(Restart your terminal after installation so the updated `PATH` loads.)*
* **Linux (Ubuntu/Debian):**
  ```bash
  sudo apt update && sudo apt install -y g++
  ```
* **macOS:**
  ```bash
  xcode-select --install
  ```

## Quick Start

### C++17 Lexer
```bash
cd cpp
g++ -std=c++17 -O2 main.cpp -o optilang

# On Windows (PowerShell):
.\optilang.exe

# On Linux / macOS:
./optilang
```

### Python Lexer
```bash
cd python
python lexer.py
```

## Roadmap
[x] Lexical analysis & syntax diagnostics (Python & C++17)

[ ] Recursive descent parser & Abstract Syntax Tree (AST)

[ ] Contiguous buffer execution engine

[ ] Token-count (tiktoken) and peak-RAM comparative benchmarks