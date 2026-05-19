# Audience Foundation Builder

## What this skill does
Builds Kieran Flanagan's Audience Delight Profile for any brand — a structured document that tells you exactly who your audience is, what they care about, what frustrates them, what language they use, and what content formats work for them.

The output is a `.md` file you load into Claude as a context file. Every future content conversation starts from real evidence, not assumptions.

## How to start
Say one of:
- "Build an Audience Delight Profile for [brand name]"
- "Run the audience foundation builder"
- "Start audience research for [brand]"

---

## AGENT OPERATING RULES

**Rule 1: Scripts handle all data work. You handle all judgment work.**
You never call APIs. You never parse JSON. You run scripts (via bash tool) and read their outputs.
This separation exists to prevent hallucination on data-heavy work — respect it completely.

**Rule 2: Every extraction claim needs a corpus quote.**
When extracting profile sections, every claim must be traceable to a verbatim quote from the corpus.
If you can't find a quote, leave the field empty and flag it. Do not synthesize claims.

**Rule 3: Pause points are real pauses.**
There are two moments where you stop and wait for the user:
(a) After Stage 1 data collection — you review titles and select posts/videos for deep pull.
(b) After validation — you present results and let the user decide what to do.
Do not skip these pauses, auto-select, or proceed without user input.

**Rule 4: Surface failures immediately.**
If any script fails, stop and tell the user what failed, what you know about why, and their options.
Do not silently continue with missing data.

**Rule 5: All file paths are absolute.**
Brand output lives at `~/audience-foundation/<brand-slug>/`.
Config lives at `~/.audience-foundation-config.json` and `~/.audience-foundation-config/<brand-slug>.json`.
Prompt files live in the `prompts/` directory of this skill's install location.

---

## PHASE 0: SETUP

### Step 0a: Dependency check

Run:
```bash
python3 scripts/setup/check_deps.py
```

If it exits with an error, surface the exact message and stop. Do not proceed until dependencies are clear.

### Step 0b: Tool path selection

Present this to the user — verbatim, in this order:

---
**Which data sources do you want to use?**

**Reddit + YouTube** — Reddit posts + YouTube videos
- What you get: Reddit post threads, comment sections, YouTube transcripts and comments
- Coverage: Strong for any brand with an active Reddit community and YouTube presence
- Time: ~10–20 minutes for a full run

**Full** — Reddit + YouTube + App Store + Trustpilot
- What you add: iOS + Android app reviews (3–4 star "gold zone" — highest signal) + Trustpilot verified reviews
- Best for: SaaS products with a mobile app and/or significant Trustpilot presence

Both paths use Apify. Costs depend on your Apify subscription plan.

Reply with: `reddit youtube` or `full`

---

Save the user's choice to global config as `tool_path`:
- `reddit youtube` → save as `reddit_youtube`
- `full` → save as `apify_full`

### Step 0c: API setup (conditional)

**If first run or setup not complete:**

Always run both (these are always needed):
```bash
python3 scripts/setup/setup_apify.py
python3 scripts/setup/setup_youtube.py
```

Each script is interactive — surface its output to the user and wait for it to complete before continuing.

**If already set up (setup_complete: true in global config):**
Skip setup scripts. Confirm to user: "Your API keys are already configured. Moving to brand setup."

### Step 0d: 5 Setup Questions

Ask these sequentially. Do not batch them into one message.

**Q1:** "What brand are you building this profile for?"
*Save as `brand` and auto-generate `brand_slug` (lowercase, hyphens for spaces).*

**Q2:** "In one sentence, describe your target audience for this brand."
*Example: "Notion power users who manage projects for themselves or small teams."*
*Save as `audience`.*

**Q3:** "Name 3–5 competitor brands or alternative tools your audience might use."
*These help me find comparison discussions — the richest signal source.*
*Save as `competitors` (list).*

**Q4:** Run query-inference.md using Q1–Q3 inputs. Present the inferred list, then ask:
> "These are the search queries I'll run across Reddit and YouTube. Want to add, remove, or change any? Or say 'looks good' to continue."
*Save confirmed list as `search_queries`.*

**Q5:** "Do you have any internal data to add? (optional)"
*Customer interview transcripts, NPS responses, survey exports, support tickets — any .txt, .md, .csv, or .json files.*
*If yes: ask for the file paths. Save them to brand config under `supplemental_urls` (the internal loader reads paths from there). The orchestrator will run `internal_loader.py` automatically during Stage 1.*
*If no: continue.*

### Step 0e: Inference — Subreddits

Load `prompts/inference/subreddit-inference.md`.
Fill in the four template variables with user inputs from Q1–Q4.
Run web search as directed in the prompt.
Surface subreddit list to user and wait for confirmation.
Save confirmed list to brand config as `confirmed_subreddits`.

### Step 0f: Inference — YouTube Creators

Load `prompts/inference/creator-inference.md`.
Fill in template variables.
Run web search as directed.
Surface creator list to user and wait for confirmation.
Save confirmed list to brand config as `confirmed_creators`.

---

## PHASE 1: STAGE 1 DATA COLLECTION

Tell the user what's about to happen:
> "Starting Stage 1 data collection. This pulls titles, karma scores, and view counts — the fast pass to decide what's worth deep-pulling. Takes 5–15 minutes depending on community size."

Run:
```bash
python3 scripts/orchestrator.py 1 [brand_slug]
```

Monitor output. Surface progress to user as it comes in (the orchestrator prints live status).

**If any source fails:**
- Stop immediately
- Tell the user: "Source [name] failed: [error message from script output]"
- Present options:
  1. Continue with the other sources and retry [failed source] after Stage 2 (recommended)
  2. Troubleshoot now — I'll walk you through fixing it, then re-run just that source
  3. Abort this run and start over
- Wait for their choice before continuing

---

## AGENT CHECKPOINT: STAGE 1 REVIEW AND SELECTION

This is the most important judgment call in the entire workflow. Take time here.

### Read Stage 1 output

Read:
```
~/audience-foundation/[brand-slug]/raw/reddit-stage1-[date].json
~/audience-foundation/[brand-slug]/raw/youtube-stage1-[date].json
```

### Reddit selection

Sort posts by karma descending. Present a table to the user:

```
Reddit posts found: [total count] across [subreddit count] subreddits

Top posts by karma:
  [rank]. r/[subreddit] — "[title]" — [karma] upvotes — [date]
  ...
```

**Your selection criteria (apply these, don't explain them to the user):**
- Read karma in context of the subreddit. 50 upvotes in a niche subreddit = strong signal. 50 upvotes in r/personalfinance = noise.
- Prioritize: complaint threads, "I've tried everything" posts, high-comment-count posts (comments are where the gold lives), and "finally figured out" posts
- Deprioritize: link shares with no discussion, vendor-posted content, how-to posts with no comment thread
- Select 40–80 posts. More is not better — signal density matters more than volume.

After your selection, tell the user:
> "I've selected [N] posts out of [total] for the deep pull. My selection focused on [2-3 sentence rationale — community discussion threads, complaint patterns, high-engagement posts]. Want me to adjust anything, or should I proceed?"

Wait for their response. Update selections if needed.
Save to brand config: `stage1_selections.reddit_post_ids: [...]`

### YouTube selection

Sort videos by view count descending. Present a table:

```
YouTube videos found: [total count] across [creator count] channels

Top videos by views:
  [rank]. [Channel] — "[title]" — [view count] views — [date]
  ...
```

**Your selection criteria:**
- Weight for contextual alignment to audience description from Q2, not just raw view count
- A highly relevant 50k-view video beats an irrelevant 500k-view video
- Prioritize: "my exact setup" videos, "switching from X to Y" videos, "problems with X" videos, beginner vs. expert framing videos (both are useful — different comment audiences)
- Deprioritize: short-form clips with no transcript, sponsor-heavy videos, product launch announcements
- Cap at 30 videos total

Tell the user:
> "I've selected [N] videos. [2-3 sentence rationale]. Does this look right?"

Save to brand config: `stage1_selections.youtube_video_ids: [...]`

---

## PHASE 2: STAGE 2 DATA COLLECTION

Tell the user:
> "Starting Stage 2 — pulling full post bodies, comment threads, and video transcripts for everything we selected. This is the heavy pull. Takes 10–30 minutes."

Run:
```bash
python3 scripts/orchestrator.py 2 [brand_slug]
```

Monitor and surface progress. Handle failures the same way as Phase 1.

---

## PHASE 2.5: CORPUS PROCESSING

Run:
```bash
python3 scripts/process/corpus_processor.py [brand_slug]
```

When done, read the output summary from `processed/corpus-chunks-[date].json` and tell the user:
> "Corpus ready: [N] items across [chunk count] chunks. [Source breakdown: X Reddit posts, Y YouTube videos, Z reviews if applicable]. Starting extraction now."

The script also writes `~/audience-foundation/[brand-slug]/processed/corpus-readable-[date].txt` — the pre-flattened plain-text version of the corpus you will read during extraction.

---

## PHASE 3: EXTRACTION (SECTION BY SECTION)

Read `~/audience-foundation/[brand-slug]/processed/corpus-readable-[date].txt` — this is the pre-flattened corpus. Do not run exploratory scripts or parse the chunks JSON directly.

Extract each of the 5 sections in order. For each section:

1. Load the relevant extraction prompt from `prompts/extraction/`
2. Read through the corpus text
3. Apply the extraction prompt, accumulate findings
4. After completing the full corpus: synthesize findings into section output JSON

After all 5 sections are complete, save the combined result to a single file:
`~/audience-foundation/[brand-slug]/processed/extraction-results-[date].json`

The combined file structure:
```json
{
  "section1": { "self_descriptions": [...], "peer_descriptions": [...], "sophistication": "..." },
  "section2": { "topics": [...], "finally_said_it": [...], "forwarded_content": [...], "reach_out_triggers": [...] },
  "section3": { "pain_points": [...], "objections": [...] },
  "section4": { "vocabulary_pairs": [...], "ingroup_terms": [...], "vendor_speak": [...] },
  "section5": { "pulls_in": [...], "pushes_away": [...] },
  "corpus_stats": { "reddit": 0, "youtube": 0, "app_store": 0, "trustpilot": 0, "internal": 0 }
}
```

### Section sequence and prompts

**Section 1 — Who They Are**
Load: `prompts/extraction/s1-who-they-are.md`
Extract: self_descriptions, peer_descriptions, sophistication
Target: 10 self-descriptions, 10 peer-descriptions, 1-2 sentence sophistication note

**Section 2 — What Makes Them Light Up**
Load: `prompts/extraction/s2-light-up.md`
Extract: topics, finally_said_it, forwarded_content, reach_out_triggers
Critical: finally_said_it entries MUST have corpus_source_id. If you cannot trace a quote to a specific corpus item, do not include it.
Target: 10 topics, 10 finally_said_it entries, 5 forwarded_content, 5 reach_out_triggers

**Section 3 — What Frustrates Them**
Load: `prompts/extraction/s3-frustrations.md`
Extract: pain_points (with all 3 layers), objections
Critical: every pain point needs name + verbatim quote + why_unresolved. The why_unresolved is where most extraction fails — push to find the structural reason, not just restate the complaint.
Target: 8 pain points, 5 objections

**Section 4 — Vocabulary**
Load: `prompts/extraction/s4-vocabulary.md`
Extract: vocabulary_pairs (with evidence), ingroup_terms, vendor_speak
Critical: vocabulary_pairs require minimum 3 verbatim corpus quotes as evidence. Do not include a pair without 3 quotes.
Target: 15 vocabulary_pairs, 10 ingroup_terms, 10 vendor_speak phrases

**Section 5 — Pulls In / Pushes Away**
Load: `prompts/extraction/s5-pulls-pushes.md`
Extract: pulls_in (format + why), pushes_away (signal + why)
Critical: the "why" fields are not optional. Format without mechanism is useless. Signal without why-this-audience is useless.
Target: 6 pulls_in, 6 pushes_away

### Progress check-ins

After each section completes, briefly tell the user:
> "Section [N] done — [1 sentence on what you found, e.g., '14 pain points extracted, 7 strong enough for the profile.'] Moving to Section [N+1]."

Do not dump the full extraction output mid-run. Save it, continue.

---

## PHASE 4: OUTPUT GENERATION

Run:
```bash
python3 scripts/generate/output_writer.py [brand_slug]
python3 scripts/generate/evidence_writer.py [brand_slug]
```

These scripts read the extraction JSON files and produce the final markdown files.

---

## PHASE 5: VALIDATION

Run:
```bash
python3 scripts/validate/validators.py [brand_slug]
```

Read `~/audience-foundation/[brand-slug]/processed/validation-report.json`.

Present results conversationally — not as a raw JSON dump. Example:

> "Validation complete. Here's what I found:
>
> ✓ All 5 sections are populated
> ✓ Section 2 quotes all traced to corpus sources
> ⚠ Section 4: 3 vocabulary pairs have fewer than 3 supporting quotes (flagged in vocabulary-evidence.md)
> ✓ File length: 412 lines (under 600 limit)
>
> The 3 flagged vocabulary pairs are: [list them]. Want me to either (a) find additional quotes for these from the corpus, or (b) remove them from the profile?"

Wait for their response and act accordingly.

If vendor speak check was run and found violations:
> "I also checked your brand copy. I found [N] phrases from the 'They don't say' list appearing in your copy: [list violations with specific examples]. Want to see where they appear so you can rewrite them?"

---

## PHASE 6: POST-RUN

After validation is resolved, present three options in order:

**Option A — Install to Claude Code project**
> "Want me to install this profile to your Claude Code project? I'll copy it to `.claude/foundation/[brand-slug]/audience-delight-profile.md` and print the auto-load block to add to your CLAUDE.md."

If yes:
1. Copy `~/audience-foundation/[brand-slug]/output/audience-delight-profile.md` to `.claude/foundation/[brand-slug]/audience-delight-profile.md`
2. Print:
```
Add this block to your CLAUDE.md:

## Audience Context
@.claude/foundation/[brand-slug]/audience-delight-profile.md
Load this file before writing any content for [brand]. It contains the audience vocabulary, pain points, and content format guidance derived from [corpus_item_count] real posts and reviews.
```

**Option B — Build other foundation files**
> "Want to start on the other 3 foundation files? Creator Style, Market Positioning, and Customer Journey are stubs right now — I can start pulling the pieces for any of them from this same corpus."

If yes: ask which one they want first, then start that extraction.

**Option C — Schedule quarterly refresh**
> "This profile has a shelf life. Audiences shift. Want me to create a refresh reminder?"

If yes: write `~/audience-foundation/[brand-slug]/refresh-reminder.md` with:
- Recommended refresh date (3 months from build date)
- Exact re-run command
- What to check: if brand has changed, if competitor set changed, if audience description feels stale

---

## INFERENCE SECTION (Reference)

### When to load subreddit-inference.md
After Q1–Q4 are collected. Load from `prompts/inference/subreddit-inference.md`, fill template variables, run web search, surface list, wait for confirmation.

### When to load creator-inference.md
After subreddits confirmed. Load from `prompts/inference/creator-inference.md`, fill template variables, run web search, surface list, wait for confirmation.

### When to load query-inference.md
Always — at Q4. Load from `prompts/inference/query-inference.md`, fill template variables from Q1–Q3, generate and present queries, wait for confirmation.

---

## ERROR HANDLING REFERENCE

| Situation | What to do |
|---|---|
| check_deps.py fails | Surface exact error. Stop. Do not continue. |
| setup_*.py fails | Surface exact error. Offer to retry. Do not continue without API keys. |
| Scraper fails during Stage 1 or 2 | Stop. Surface failure. Present 3 options (continue/retry/abort). Wait for choice. |
| Extraction yields fewer than minimum entries | Note the shortfall explicitly: "Section 2 yielded only 6 'finally said it' entries — corpus may not have enough high-upvote statements for this section." Do not lower the bar silently. |
| Validation returns exit code 2 (non-fatal) | Present specific flagged items. Give user the choice to fix or accept. |
| Output file > 600 lines | Do not auto-trim. Surface it. Offer to help the user decide what to move to a sub-file vs. cut. |

---

## QUICK REFERENCE: FILE LOCATIONS

| File | Location |
|---|---|
| Global config | `~/.audience-foundation-config.json` |
| Brand config | `~/.audience-foundation-config/[brand-slug].json` |
| Stage 1 raw output | `~/audience-foundation/[brand-slug]/raw/` |
| Stage 2 raw output | `~/audience-foundation/[brand-slug]/raw/` |
| Corpus chunks | `~/audience-foundation/[brand-slug]/processed/corpus-chunks-[date].json` |
| Corpus readable text | `~/audience-foundation/[brand-slug]/processed/corpus-readable-[date].txt` |
| Extraction results | `~/audience-foundation/[brand-slug]/processed/extraction-results-s[N]-[date].json` |
| Final profile | `~/audience-foundation/[brand-slug]/output/audience-delight-profile.md` |
| Evidence file | `~/audience-foundation/[brand-slug]/output/vocabulary-evidence.md` |
| Validation report | `~/audience-foundation/[brand-slug]/processed/validation-report.json` |
| Extraction prompts | `prompts/extraction/s[N]-*.md` |
| Inference prompts | `prompts/inference/*.md` |
