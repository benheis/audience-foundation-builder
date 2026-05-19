# Section 4 Extraction: Vocabulary

## Your task
Read the corpus chunk and extract evidence for Section 4 of the Audience Delight Profile.
This is the most evidence-dependent section — every entry must be traceable to real corpus quotes.
Do not invent pairs. If you cannot find corpus support, leave the field empty.

## What to extract

### vocabulary_pairs
The "they say / they don't say" table. Minimum 15 pairs in the final profile.

Method:
1. Identify a concept the audience discusses frequently in the corpus
2. Find the EXACT phrase they use — pulled directly from corpus quotes
3. Identify the corporate/vendor version of the same concept (from brand copy,
   press releases, or LinkedIn marketing posts about the category)
4. Contrast them

Each pair MUST include at minimum 3 verbatim quotes from the corpus as evidence.
These quotes feed into vocabulary-evidence.md.

Structure:
```json
{
  "concept": "their workspace tool",
  "they_say": "my Notion / my setup / my system",
  "they_dont_say": "the platform / the solution",
  "evidence": [
    {
      "text": "I've been building out my Notion for 6 months and it finally feels like mine",
      "source": "r/Notion",
      "signal": "412 upvotes"
    },
    {
      "text": "my setup has a linked database for every project",
      "source": "YouTube comment",
      "signal": "89 likes"
    },
    {
      "text": "here's my actual Notion system — not a template, just my real setup",
      "source": "r/productivity",
      "signal": "1,204 upvotes"
    }
  ]
}
```

### ingroup_terms
Jargon, acronyms, and shorthand used without explanation — insider markers.
These are words the audience throws into sentences assuming the reader knows them.
Using them naturally = you're one of them. Defining them = you're not.

Each entry is a string (the term itself).
Target: 10 minimum.

### vendor_speak
Specific phrases from brand copy, press releases, or marketing content that make community members
mock or disengage. Not categories — actual strings.

Look for: posts where people mock marketing language, "this sounds like corporate speak" comments,
direct quotes from brand copy that contrast sharply with how the community actually talks.

Each entry is a string (the exact phrase).
Target: 10 minimum.

## Hard rules
- vocabulary_pairs with fewer than 3 evidence quotes will be flagged by validators
- Do not invent "they don't say" entries — find actual examples of this language being used
  in brand/corporate contexts for contrast
- If a concept appears in the corpus but you can't find 3 supporting quotes, skip it

## Output format (JSON)
```json
{
  "vocabulary_pairs": [
    {
      "concept": "...",
      "they_say": "...",
      "they_dont_say": "...",
      "evidence": [...]
    }
  ],
  "ingroup_terms": ["second brain", "linked database", "toggle", "..."],
  "vendor_speak": ["enterprise-grade solution", "streamline your workflows", "..."]
}
```

## Corpus chunk
[CORPUS_CHUNK_PLACEHOLDER]
