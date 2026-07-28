# BOLA / BFLA / SQL Injection mutation testing — full project + case study

## Setup (do this once)

```
python -m venv venv
venv\Scripts\activate          (Windows)
pip install -r requirements.txt
```
Wait for `(venv)` to appear before continuing.

## 1. Run the automated generator (strongest demo)

```
python auto_mutate.py
```
Finds all 7 authorization checks + 2 SQL sinks, generates 16 mutants, tests
every one automatically. Expect:
```
COMBINED (all 3 operator types, 16 mutants) - weak MSI: 0/16 = 0%   robust MSI: 16/16 = 100%
```

## 2. Confirm the secure app passes everything

```
set APP_MODULE=app
python -m pytest -v test_app.py
```
Expect: **32 passed**

## 3. THE CASE STUDY — reproduces the exact before/after story in the report

This is the "some tests fail" demonstration your professor asked for — a real
example of a test suite missing a bug, then being fixed.

**Step A — run the BEFORE test (the problem):**
```
set APP_MODULE=app_mutant_bola_weakening
python -m pytest -v case_study/test_before.py
```
Expect: **1 passed** — this PASS is the problem. The mutant (a hidden
`?debug=true` bypass on the note-reading check) is completely undetected,
even though the app is genuinely broken.

**Step B — run the AFTER test (the fix):**
```
python -m pytest -v case_study/test_after.py
```
(APP_MODULE is still set from Step A, no need to set it again)

Expect: **1 failed, 1 passed** — the new test (`test_get_other_users_note_with_debug_robust`)
specifically tries the debug flag and catches the bug. The FAILED result here
is the correct, desired outcome — it means the fix worked.

## 4. The other 7 hand-built mutants (optional, full picture)

Same pattern — set `APP_MODULE` to each, then run `test_app.py`:
`app_mutant_bola_1`, `app_mutant_bola_2`, `app_mutant_bola_3`,
`app_mutant_bfla_1`, `app_mutant_bfla_2`, `app_mutant_bfla_3`,
`app_mutant_sqli_1`, `app_mutant_sqli_2`
