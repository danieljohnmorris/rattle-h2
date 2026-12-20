# Contributing to `rattle-h2`

1. Plain `.rt` crate roots only; every crate strictly `<= 1,000 LOC` (`python3 scripts/ci_check.py`).
2. Zero C, zero `unsafe`, zero `async fn` in traits.
3. Zero proof cheating: `0 axioms`, `0 holes`, and every new protocol invariant must ship with a negative mutation test in `scripts/prove.py`.
4. Run all gates before opening a PR: `ci_check.py`, `prove.py --negative`, `test_h2_async`, and `scripts/test_curl_interop.sh`.
