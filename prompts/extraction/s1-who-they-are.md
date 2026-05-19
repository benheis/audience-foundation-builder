# Section 1 Extraction: Who They Are (In Their Own Words)

## Your task
Read the corpus chunk below and extract evidence for Section 1 of the Audience Delight Profile.
You are building one section of a larger profile — stay focused on Section 1 only.

## What to extract

### self_descriptions
How do people in this corpus describe themselves or their situation in their own words?
Look for: Reddit posts where people introduce themselves ("I'm someone who...", "as a person who..."),
review openers that frame the reviewer's identity, YouTube comment threads where people explain
their context before asking a question.

Extract **verbatim quotes or near-verbatim paraphrases** — not summaries. Each entry is a string.
Target: 10 entries across all chunks. Accumulate across chunks, don't restart.

### peer_descriptions
How do they describe the person they want to be seen as — their aspirational identity?
What reputation do they want within their team or industry?
Look for: "I want to be the person who...", "I want my team to see me as...",
aspirational statements in reviews and community posts.

Target: 10 entries. Verbatim or near-verbatim only.

### sophistication
A single calibration note for downstream content production.
What does this audience already know? What do they NOT need explained?
What do they want shown vs. told?

Format: 1-2 sentences. Example:
"Intermediate to Advanced — they know what relational databases are.
Don't explain what a template is. Do show them what's possible with a template they haven't seen yet."

### synthesis *(optional)*
A 2–3 sentence narrative paragraph synthesizing who this person is across all self_descriptions
and peer_descriptions. Third person. Name the identity they claim, the role they occupy, and
the aspiration that motivates them. Synthesize — do not invent.

If the corpus doesn't yield enough signal to write this confidently, return null.

## Hard rules
- Every self_description and peer_description must be a real quote or near-verbatim paraphrase
  from the corpus. Include the source (subreddit, YouTube channel, etc.) in brackets.
- If the corpus chunk doesn't contain evidence for a sub-section, return an empty list for that
  sub-section. Do NOT invent entries.
- Do not paraphrase into your own words. The quote is the content.

## Output format (JSON)
```json
{
  "self_descriptions": [
    "\"I'm not a finance person — I just don't want to be bad with money\" [r/personalfinance]",
    "..."
  ],
  "peer_descriptions": [
    "\"The person who finally has their financial life together\" [App Store review]",
    "..."
  ],
  "sophistication": "Intermediate — they understand basic investing concepts but are intimidated by complexity. Don't explain what a stock is. Do show them what a diversified portfolio looks like for someone starting with $100.",
  "synthesis": "These are self-taught operators who built their financial knowledge out of necessity, not ambition. They occupy the role of the household's reluctant CFO — making decisions nobody prepared them for. Their aspiration is quiet competence: to stop second-guessing themselves and start trusting their own judgment with money."
}
```

## Corpus chunk
[CORPUS_CHUNK_PLACEHOLDER]
