# Section 5 Extraction: What Pulls Them In vs. Pushes Them Away

## Your task
Read the corpus chunk and extract evidence for Section 5 of the Audience Delight Profile.
Each entry requires the WHY — not just the content type, but the mechanism that makes it work
or fail for this specific audience.

## What to extract

### pulls_in
Specific content formats and angles that this audience responds to positively.
Each entry needs:
- **format**: the specific content format or angle
- **why**: the mechanism — why does this work for this specific audience?

Look for: posts and comments where people describe content they loved, shared, or came back to.
The mechanism is the signal. "Real workspace screenshots" is not enough.
"Real workspace screenshots with 'here's my actual setup' framing — signals authenticity in a
space full of polished demo content" is the standard.

Target: 6 minimum.

### pushes_away
Specific content types or signals that cause this audience to disengage.
Each entry needs:
- **signal**: the specific content type or quality that triggers disengagement
- **why**: why does this push THIS audience away specifically (not audiences in general)?

Look for: posts where people describe content they scrolled past, creators they unfollowed,
"I hate when..." comments about content in the space.

Target: 6 minimum.

## Output format (JSON)
```json
{
  "pulls_in": [
    {
      "format": "Real workspace screenshots labeled as 'my actual setup, not a demo'",
      "why": "Signals authenticity in a space full of polished demo content — community immediately trusts it more than any branded screenshot"
    }
  ],
  "pushes_away": [
    {
      "signal": "Generic productivity advice (plan your week on Sunday) without showing how",
      "why": "This audience is past beginner content — they've heard it all. Generic advice signals the creator doesn't understand their actual problems."
    }
  ]
}
```

## Corpus chunk
[CORPUS_CHUNK_PLACEHOLDER]
