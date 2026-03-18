"""
Titan-CP — Code Execution Engine
Compiles C++ solutions and runs them against test cases.
"""

import subprocess
import os
import tempfile
import threading
import time
from typing import Optional


class CodeRunner:
    def __init__(self, workspace_dir: str):
        self.workspace_dir = workspace_dir

    def _sol_path(self) -> str:
        # On Windows, compiled executable
        return os.path.join(self.workspace_dir, "sol.exe")

    def _solution_path(self) -> str:
        return os.path.join(self.workspace_dir, "solution.cpp")

    def compile(self, code: Optional[str] = None) -> tuple[bool, str]:
        """
        Compile solution.cpp.
        If `code` is provided, write it first.
        Returns (success, output_message).
        """
        sol_cpp = self._solution_path()
        if code:
            os.makedirs(self.workspace_dir, exist_ok=True)
            with open(sol_cpp, "w", encoding="utf-8") as f:
                f.write(code)

        if not os.path.exists(sol_cpp):
            return False, "solution.cpp not found."

        sol_exe = self._sol_path()
        try:
            result = subprocess.run(
                ["g++", "-O2", "-std=c++17", "-o", sol_exe, sol_cpp],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode == 0:
                return True, "Compilation successful."
            else:
                return False, result.stderr
        except FileNotFoundError:
            return False, "g++ not found. Install MinGW/MSYS2 and add to PATH."
        except subprocess.TimeoutExpired:
            return False, "Compilation timed out."

    def run_single(self, input_data: str, timeout: float = 5.0) -> tuple[str, float, str]:
        """
        Run compiled solution against `input_data`.
        Returns (stdout, elapsed_seconds, error_message).
        """
        sol_exe = self._sol_path()
        if not os.path.exists(sol_exe):
            return "", 0.0, "Not compiled yet."

        start = time.perf_counter()
        try:
            result = subprocess.run(
                [sol_exe],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            elapsed = time.perf_counter() - start
            if result.returncode != 0:
                return result.stdout, elapsed, result.stderr
            return result.stdout, elapsed, ""
        except subprocess.TimeoutExpired:
            return "", timeout, f"Time Limit Exceeded (>{timeout}s)"
        except Exception as e:
            return "", 0.0, str(e)

    def run_tests(self, test_cases: list) -> list:
        """
        Run all test cases.
        Each test_case: {"input": str, "output": str}
        Returns list of result dicts.
        """
        results = []
        for i, tc in enumerate(test_cases):
            stdin = tc.get("input", "")
            expected = tc.get("output", "").strip()
            stdout, elapsed, err = self.run_single(stdin)
            actual = stdout.strip()
            passed = (actual == expected) and not err
            results.append({
                "index": i + 1,
                "passed": passed,
                "input": stdin,
                "expected": expected,
                "actual": actual,
                "time": elapsed,
                "error": err,
            })
        return results

    def compile_and_test(self, code: str, test_cases: list,
                         on_result=None):
        """Full pipeline in background thread."""
        def _worker():
            ok, msg = self.compile(code)
            if not ok:
                if on_result:
                    on_result({"compile_error": msg, "results": []})
                return
            results = self.run_tests(test_cases)
            if on_result:
                on_result({"compile_error": "", "results": results})

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

    def setup_workspace(self, problem_id: str, template: str = "", test_cases: list = None):
        """
        Create workspace directory with:
        - solution.cpp (from template or empty)
        - input.txt
        - output.txt
        """
        os.makedirs(self.workspace_dir, exist_ok=True)
        sol_path = self._solution_path()
        if not os.path.exists(sol_path):
            with open(sol_path, "w", encoding="utf-8") as f:
                f.write(template or DEFAULT_CPP_TEMPLATE)

        inp_path = os.path.join(self.workspace_dir, "input.txt")
        out_path = os.path.join(self.workspace_dir, "output.txt")
        if test_cases and not os.path.exists(inp_path):
            with open(inp_path, "w", encoding="utf-8") as f:
                f.write(test_cases[0].get("input", "") if test_cases else "")
        elif not os.path.exists(inp_path):
            open(inp_path, "w").close()
        if not os.path.exists(out_path):
            open(out_path, "w").close()

        return sol_path


DEFAULT_CPP_TEMPLATE = """\
#include <bits/stdc++.h>
using namespace std;

typedef long long ll;
typedef vector<int> vi;
typedef pair<int,int> pii;
#define all(x) x.begin(), x.end()
#define pb push_back
#define FF first
#define SS second

void solve() {
    // your code here
}

int main() {
    ios_base::sync_with_stdio(false);
    cin.tie(NULL);
    int t = 1;
    // cin >> t;
    while (t--) solve();
    return 0;
}
"""
