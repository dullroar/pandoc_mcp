---
gist: "Read when: you start a plan, change its steps, or change how CI checks plans with the plan preflight."
---
# Plan preflight

Run the checker before the first run of a plan and after each change of its steps.

```bash
python3 scripts/plan_preflight.py plans/<plan>
```

CI runs `python3 scripts/plan_preflight.py --all` in the `check` job of `.github/workflows/context.yml`. Exit 0 is a pass. Exit 1 is a conflict.

Do not edit `scripts/plan_preflight.py`. It is an exact copy of the pinned template file.
