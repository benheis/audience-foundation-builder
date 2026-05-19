# Audience Foundation Builder

Build Kieran Flanagan's Audience Delight Profile — automatically.

This tool scrapes Reddit threads, YouTube transcripts, and app reviews, then uses Claude as an agent to extract a structured audience intelligence document. The result is a `.md` file you load into every content conversation so Claude knows who your audience actually is before you write a single word.

---

## What you get

A five-section profile built from real posts, comments, and reviews:

1. **Who They Are** — how the audience describes themselves, in their exact words
2. **What Makes Them Light Up** — specific topics and angles that generate real enthusiasm (including "finally someone said it" lines that stop the scroll)
3. **What Frustrates Them** — pain points with the structural *why* they stay unresolved
4. **Vocabulary** — a "they say / they don't say" table built from verbatim quotes, plus in-group terms and vendor speak to avoid
5. **What Pulls Them In vs. Pushes Them Away** — content format signals with the mechanism, not just the category

Every claim in the profile is traceable to a verbatim corpus quote. No synthesis dressed as evidence.

---

## How it works

```
You talk to Claude → Claude runs scripts → Scripts pull data → 
Agent reviews titles → Agent selects best content → Scripts deep-pull → 
Corpus processed → Claude extracts section by section → Output validated → 
Profile ready to load
```

The agent never touches raw data directly. Scripts collect and write. Claude reads pre-processed, chunked summaries and applies structured extraction prompts. This separation prevents hallucination on data-heavy work.

---

## Data sources

### Reddit + YouTube
- Reddit post threads, comments, and replies (via Apify `automation-lab/reddit-scraper`)
- YouTube video transcripts and comments (via YouTube Data API v3 + yt-dlp)
- Requires: Apify account + YouTube Data API key

### Full
- Everything above + App Store reviews (iOS + Android, 3–4 star "gold zone") + Trustpilot verified reviews
- Requires: Apify account + YouTube Data API key

Both paths use Apify. Cost depends on your Apify subscription plan.

---

## Requirements

- Python 3.10+
- Claude (Claude.ai or Claude Code)
- Apify account (required — used for Reddit data collection and optionally App Store + Trustpilot)
- Google account (for YouTube Data API v3 key — free, 10,000 units/day)

---

## Install

```bash
git clone https://github.com/benheis/audience-foundation-builder
cd audience-foundation-builder
pip install -r requirements.txt
```

Then in Claude, start with:
> "Build an Audience Delight Profile for [brand name]"

Claude will walk you through the rest — API setup, subreddit and creator selection, and the full data collection run.

---

## What the agent does vs. what the scripts do

| Agent (Claude) | Scripts (Python) |
|---|---|
| Asks setup questions | Check dependencies |
| Infers subreddits + creators via web search | Pull Reddit posts and comments |
| Reviews Stage 1 titles and selects what to deep-pull | Pull YouTube transcripts and comments |
| Extracts profile sections from corpus | Deduplicate and chunk corpus |
| Validates output and presents results | Generate markdown output |
| Guides post-run decisions | Run validation checks |

The split is deliberate. Anything deterministic runs in Python — fast, verifiable, no hallucination risk. Anything that requires judgment runs in Claude — selection, extraction, synthesis.

---

## Two-stage data collection

Stage 1 pulls titles and metadata only — fast, low API cost. The agent reviews all titles and karma/view counts, then selects which posts and videos are worth deep-pulling. Stage 2 pulls full content for only those selected items.

This means you're not paying API quota or scraping time for irrelevant content. It also means the agent has already read what's worth reading before extraction begins.

---

## Output location

```
~/audience-foundation/
└── [brand-slug]/
    ├── raw/              ← Collected data (not for reading directly)
    ├── processed/        ← Deduplicated corpus chunks + validation report
    └── output/
        ├── audience-delight-profile.md   ← Load this into Claude
        └── vocabulary-evidence.md        ← Quote evidence for vocabulary section
```

---

## Using the profile in Claude

After the profile is built, load it in your Claude Code project:

```md
## Audience Context
@.claude/foundation/[brand-slug]/audience-delight-profile.md
Load this file before writing any content for [brand]. It contains audience vocabulary,
pain points, and content format guidance derived from [N] real posts and reviews.
```

Or reference it manually in any Claude conversation by uploading the file.

---

## Configuration

**Deduplication threshold** (`dedup_threshold` in `~/.audience-foundation-config.json`)

Default: `0.7` (70% n-gram overlap = flagged as duplicate, lower-signal item dropped).

Tune after your first run:
- Corpus feels thin → lower to `0.6`
- Extraction agent sees too much repetition → raise to `0.8`

Do not adjust before your first end-to-end run. The right value depends on your specific corpus.

---

## YouTube quota note

The YouTube Data API v3 free tier gives 10,000 units/day. Each search call costs 100 units. A typical run (30 videos + comments) uses 1,000–3,000 units — well within the limit. If you're running multiple brands in the same day, watch your quota at [console.cloud.google.com](https://console.cloud.google.com).

---

## Built by

Ben Heiser · [LinkedIn](https://linkedin.com/in/benheiser)

Part of an ongoing series on building AI-powered marketing systems that work on real evidence. This tool came out of thinking through [Kieran Flanagan's Audience Delight Profile framework](https://www.linkedin.com/in/kieranjflanagan/) and figuring out what it would take to automate the research layer.

---

## Contributing

Issues and PRs welcome. If you run this on a brand and find the dedup threshold, corpus chunking, or extraction prompts need tuning — open an issue with your corpus stats and I'll incorporate the learning.
