# Engineering log — 2026-12-22 opus-5-6-time-estimates

- **Problem:** Claude Opus 5.6 estimates task duration as if Claude did the work, which misleads planning for a 7-person student team.
- **Hypothesis:**
- **Change:** CLAUDE.md rule 11: time estimates count the team doing the work by hand.
- **Evidence:** Anthropic's Opus 5.6 prompting guide (time estimates section); approved by Charles 2026-12-22.
- **Reasoning:**
- **Result:** Instruction text only; engineering process unchanged.
- **Commits:** b7313c8 docs(docs): time estimates count the team's hand work
