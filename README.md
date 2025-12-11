# MiniLang Interpreter Project

A comprehensive custom language interpreter built with a C backend (high performance), Python/Flask middleware (stability), and a Modern Web GUI (frontend). Also includes Python and Haskell reference implementations.

## 🚀 Quick Start

### Prerequisites
- **Python 3**: [Download Here](https://www.python.org/downloads/)
- **C Compiler**:
  - **Mac/Linux**: GCC (usually pre-installed or available via package manager).
  - **Windows**: MinGW-w64 (for `gcc`) or Visual Studio.

---

### Mac / Linux Setup

1.  **Clone the Repository**:
    ```bash
    git clone <repository-url>
    cd interpreterImproved
    ```

2.  **Compile the C Backend**:
    ```bash
    gcc ExpressionInterpreter_Mac.c -o ExpressionInterpreter_Mac -lm
    ```

3.  **Run the Web IDE**:
    ```bash
    python3 gui_server.py
    ```
    Then open [http://localhost:8000](http://localhost:8000).

---

### Windows Setup

1.  **Clone the Repository**:
    ```powershell
    git clone <repository-url>
    cd interpreterImproved
    ```

2.  **Compile the C Backend**:
    Assuming you have MinGW installed and added to PATH:
    ```powershell
    gcc ExpressionInterpreter_Mac.c -o ExpressionInterpreter_Mac.exe
    ```

3.  **Run the Web IDE**:
    ```powershell
    python gui_server.py
    ```
    Then open [http://localhost:8000](http://localhost:8000).

---

## 🛠 Project Structure
- **`ExpressionInterpreter_Mac.c`**: Core C interpreter (Recursive Descent Parser). Source of truth for features.
- **`gui_index.html`**: The frontend IDE with custom syntax highlighting.
- **`gui_server.py`**: The bridge that connects the Web UI to the C executable.
- **`pythoncopy.py`**: Reference implementation in Python.
- **`haskellcopy.hs`**: Functional port of the interpreter logic.

## 🧪 Troubleshooting
- **"Address already in use"**: Wait 10 seconds or kill the python process.
- **"File not found" (Windows)**: Ensure you compiled the C file and `gui_server.py` points to the correct `.exe` name.
- **Compiler Errors**: Ensure `gcc` is in your system PATH.