# Section 2 Extraction: What Makes Them Light Up

## Your task
Read the corpus chunk below and extract evidence for Section 2 of the Audience Delight Profile.
This is the most important extraction task in the entire skill — get the "finally someone said it"
sub-section right or the entire profile loses its value.

## What to extract

### topics
Specific topics that generate genuine enthusiasm — not category-level interests but the exact
angles within those topics that produce excitement.
Look for: highest-upvoted posts where people are enthusiastically describing something, sharing it,
or tagging others. Recurring topics across multiple sources = belongs here.
Each entry should be specific enough that a content creator could immediately picture a post on it.

Target: 10 minimum. Each entry is a string describing the specific topic angle.

### finally_said_it
**This is the highest-value section in the entire profile.**

Verbatim statements that capture beliefs the audience holds but rarely hears articulated publicly.
These are the lines that stop the scroll — not because they're new, but because they NAME something
the audience already feels.

Kieran's benchmark: "Confluence is where documentation goes to die."
That's the standard. Specific, a little spicy, validates something people feel but don't say.

Requirements for each entry:
- Must be a DIRECT QUOTE or near-verbatim paraphrase from the corpus
- Must have been upvoted/liked — not a one-off comment
- Must be specific, not generic
- Must capture a belief or frustration the audience holds but rarely hears said out loud

Structure each entry as:
```json
{
  "text": "the quote or near-verbatim paraphrase",
  "corpus_source_id": "reddit post ID, YouTube video ID, or review URL",
  "source_description": "r/personalfinance, 847 upvotes" or "YouTube comment, 234 likes"
}
```

Target: 10 minimum. If you cannot find 10 entries that meet the standard, return fewer.
DO NOT lower the bar to hit the number.

### forwarded_content
What content do people in this corpus explicitly say they shared with colleagues, team, or friends?
Look for: "I sent this to my team", "shared this with my manager", "forwarding this to everyone".
Extract the content type, angle, and what made it forward-worthy.

Target: 5 minimum.

### reach_out_triggers
What trigger moments are described right before someone decided to act?
Look for: "I finally decided to...", "the last straw was when...", "I signed up after...",
"switched after I...", "that was the moment I..."

Target: 5 minimum.

## Hard rules
- finally_said_it entries MUST be structured with corpus_source_id — plain strings are rejected
- If a quote cannot be traced to a specific corpus source, do not include it
- Do not synthesize or paraphrase into your own phrasing for finally_said_it
- Other sub-sections may use near-verbatim paraphrases with source attribution

## Output format (JSON)
```json
{
  "topics": [
    "Setting up Notion as a 'second brain' — the specific architecture of how people link databases",
    "..."
  ],
  "finally_said_it": [
    {
      "text": "Confluence is where documentation goes to die",
      "corpus_source_id": "reddit_post_abc123",
      "source_description": "r/productivity, 2,341 upvotes"
    }
  ],
  "forwarded_content": [
    "Real workspace screenshots with 'here's my actual setup' framing — not marketing demos",
    "..."
  ],
  "reach_out_triggers": [
    "Just spent 20 minutes searching across 4 tools for one document — hit their breaking point",
    "..."
  ]
}
```

## Corpus chunk
[CORPUS_CHUNK_PLACEHOLDER]
