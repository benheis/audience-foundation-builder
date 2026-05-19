# Backlog

---

## Skill Scope

### Decide scope: build Kieran's companion files or keep skill scoped to Audience Delight Profile
**Filed:** 2026-05-09

Kieran Flanagan's framework includes three companion files alongside the Audience Delight Profile:
- **Creator Style** — the voice and format signature that resonates with this audience
- **Market Positioning** — how this audience perceives competing solutions
- **Customer Journey** — the stages this audience moves through before and after finding the brand

These are referenced in the `load-with:` frontmatter of every generated profile. Currently this skill only builds the Audience Delight Profile — the companion file slots are placeholders.

**Decision needed:** Spec and build Creator Style, Market Positioning, and Customer Journey as part of this skill, or keep the skill scoped to Audience Delight Profile only and document the others as manual outputs.

Both options are viable. Expanding scope adds significant extraction and prompt work but makes the skill fully self-contained. Keeping scope narrow ships faster and lets the companion files evolve separately.
