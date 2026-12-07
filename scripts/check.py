"""Run the same quality checks locally and in CI."""

import subprocess
import sys


def main() -> int:
    checks = (
        ("ruff", "check", "."),
        ("ruff", "format", "--check", "."),
        ("pyright",),
        ("pytest", "--cov=cheating_simulator", "--cov-branch", "--cov-report=term-missing"),
    )
    failures = []
    for check in checks:
        print("\n>>> " + " ".join(check), flush=True)
        try:
            result = subprocess.run([sys.executable, "-m", *check], check=False)
        except OSError as exc:
            print(f"Could not execute {check[0]}: {exc}", file=sys.stderr)
            failures.append(check[0])
            continue
        if result.returncode:
            failures.append(check[0])
    if failures:
        print("Failed: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("All quality checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
