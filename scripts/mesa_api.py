"""Inspect the installed Mesa API without guessing signatures."""

import argparse
import importlib
import inspect
from importlib.metadata import version
from typing import Any


def resolve(symbol: str) -> Any:
    parts = symbol.split(".")
    if parts[0] != "mesa" or not all(p.isidentifier() and not p.startswith("_") for p in parts):
        raise ValueError("Only public Mesa symbols are supported")
    for end in range(len(parts), 0, -1):
        module = ".".join(parts[:end])
        try:
            obj = importlib.import_module(module)
        except ModuleNotFoundError as exc:
            if exc.name != module and not module.startswith(f"{exc.name}."):
                raise
            continue
        for part in parts[end:]:
            obj = getattr(obj, part)
        return obj
    raise ImportError(symbol)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", action="append", help="Public Mesa dotted symbol; repeatable")
    parser.add_argument("--source", action="store_true", help="Print implementation if available")
    args = parser.parse_args()
    print(f"Mesa {version('mesa')}")
    for symbol in args.symbol or ["mesa.Model", "mesa.Agent"]:
        obj = resolve(symbol)
        print(f"\n{symbol}")
        try:
            print(inspect.signature(obj))
        except (TypeError, ValueError):
            print("Signature unavailable")
        print(inspect.getdoc(obj) or "No docstring")
        if args.source:
            try:
                print(inspect.getsource(obj))
            except (TypeError, OSError):
                print("Source unavailable")


if __name__ == "__main__":
    main()
