# Section 3 Extraction: What Frustrates Them

## Your task
Read the corpus chunk and extract evidence for Section 3 of the Audience Delight Profile.
The structural "why it's still unresolved" layer is what separates a complaint list from a
strategically useful section — don't skip it.

## What to extract

### pain_points
Each pain point requires THREE layers — all three are required:

1. **name** — 3-5 word theme label, stated bluntly (not euphemistically)
2. **quote** — verbatim or near-verbatim quote showing how they describe it in their words.
   This is not a summary. It's their actual language.
   Example: "I have 12 tabs open across 5 different apps just to manage one project"
3. **why_unresolved** — the structural reason this problem persists despite them wanting to fix it.
   Look for clues in comments that describe previous failed attempts.
   This is the only part that requires synthesis — ask: what makes this hard to solve, not just
   what the problem is.

Look in: high-upvote complaint posts, 1-2 star reviews (volume of a theme = importance),
"rant" threads, "I've tried everything" posts.

Target: 8 minimum pain points.

### objections
Beliefs this audience holds that are partially or fully wrong.
Look for: posts where people state a belief that more experienced users correct,
"I thought X but actually Y" patterns, common misconceptions in comment threads.

Structure: { "misconception": "the belief", "reality": "the correction" }

Target: 5 minimum.

## Output format (JSON)
```json
{
  "pain_points": [
    {
      "name": "Tool sprawl kills productivity",
      "quote": "I have 12 tabs open across 5 different apps just to manage one project",
      "why_unresolved": "Each tool does one thing well enough to justify staying. No one owns the consolidation decision — it requires buy-in from the whole team, and that conversation never happens."
    }
  ],
  "objections": [
    {
      "misconception": "If I just find the perfect template, my productivity problems will be solved",
      "reality": "The template is 10%. The habit of using it is 90%. No template survives contact with a disorganized person."
    }
  ]
}
```

## Corpus chunk
[CORPUS_CHUNK_PLACEHOLDER]
