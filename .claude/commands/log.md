---
description: Add an engineering log entry for the current stage
argument-hint: <stage or topic>
---
Create the entry for: $ARGUMENTS with `python tools/data.py log <topic> --problem "…" --change "…" --evidence "…"
--result "…"` (fills the template, the commits since `origin/develop` and the README index row). Verify every fact
against code, files and `git log`; mark "(deduced)" where needed; distinguish estimate / simulation / measured.
