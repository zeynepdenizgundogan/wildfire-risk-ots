"""Disk cache for a runner's _solve(): lets an interrupted K / switching-cost /
gap run continue where it stopped instead of starting again.

Active only when RISK_OTS_RESUME=1 (the pipeline sets it). Each finished solve
is pickled to <results>/_cache/<hash>.pkl; on a rerun the same call is read
back instead of being solved again. case_data / rep_df are not part of the key
(they are the same fixed inputs in every call).
"""
from __future__ import annotations

import functools
import hashlib
import os
import pickle
from pathlib import Path
from typing import Any, Callable

_SKIP = {"case_data", "rep_df"}


def cached_solve(fn: Callable[..., Any], cache_dir: Path) -> Callable[..., Any]:
    if os.environ.get("RISK_OTS_RESUME", "0") != "1":
        return fn

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key_items = [repr(a) for a in args if not isinstance(a, dict) and type(a).__name__ != "DataFrame"]
        key_items += [f"{k}={v!r}" for k, v in sorted(kwargs.items()) if k not in _SKIP]
        key = hashlib.sha1((fn.__name__ + "|" + "|".join(key_items)).encode()).hexdigest()[:20]
        path = Path(cache_dir) / f"{key}.pkl"
        if path.exists():
            with open(path, "rb") as fh:
                print(f"[RESUME] cached solve reused: {', '.join(key_items)}", flush=True)
                return pickle.load(fh)
        result = fn(*args, **kwargs)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            with open(tmp, "wb") as fh:
                pickle.dump(result, fh)
            tmp.replace(path)
        except Exception as exc:  # not picklable -> just do not cache
            print(f"[RESUME] could not cache solve ({exc}); it will be re-solved on rerun", flush=True)
        return result

    return wrapper
