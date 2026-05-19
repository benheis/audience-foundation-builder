---
type: audience-delight-profile
brand: "{{brand}}"
built: "{{built_date}}"
corpus_sources: {{corpus_sources}}
corpus_items: {{corpus_item_count}}
refresh_after: "{{refresh_date}}"
re_run_command: "Run the audience-foundation-builder skill in Claude and say 'refresh {{brand_slug}}'"
load_instructions: |
  Load this file when writing content for {{brand}}'s audience.
  Sections 1–3: read fully before every piece of content.
  Section 4 (Vocabulary): reference when editing copy. Pull "They say" phrases.
  Section 5 (Pulls/Pushes): check before choosing a content format or angle.
---

# Audience Delight Profile: {{brand}}

---

## Section 1: Who They Are (In Their Own Words)

### How they describe themselves

{{#each s1_self_descriptions}}
- {{this}}
{{/each}}

### The person they want to be seen as

{{#each s1_peer_descriptions}}
- {{this}}
{{/each}}

### Sophistication calibration

{{s1_sophistication}}

---

## Section 2: What Makes Them Light Up

### Topics that generate genuine enthusiasm

{{#each s2_topics}}
- {{this}}
{{/each}}

### "Finally someone said it" — lines that stop the scroll

*These are statements the audience already believes but rarely hears said out loud.
Use them to open content, anchor arguments, or validate before you pitch.*

{{#each s2_finally_said_it}}
> "{{this.text}}"
> — {{this.source_description}}

{{/each}}

### Content they forward to their team or colleagues

{{#each s2_forwarded_content}}
- {{this}}
{{/each}}

### Trigger moments that prompted them to act

{{#each s2_reach_out_triggers}}
- {{this}}
{{/each}}

---

## Section 3: What Frustrates Them

### Pain points (with structural why)

{{#each s3_pain_points}}
**{{this.name}}**
> "{{this.quote}}"
*Why it stays unresolved:* {{this.why_unresolved}}

{{/each}}

### Objections and misconceptions

{{#each s3_objections}}
- **They believe:** {{this.misconception}}
  **Reality:** {{this.reality}}

{{/each}}

---

## Section 4: Vocabulary

### They say / They don't say

| They say | They don't say |
|---|---|
{{#each s4_vocabulary_pairs}}
| {{this.they_say}} | {{this.they_dont_say}} |
{{/each}}

*Full quote evidence for each pair is in vocabulary-evidence.md*

### In-group terms (use naturally; never define)

{{#each s4_ingroup_terms}}
`{{this}}`
{{/each}}

### Vendor speak to avoid

{{#each s4_vendor_speak}}
- ~~{{this}}~~
{{/each}}

---

## Section 5: What Pulls Them In vs. Pushes Them Away

### Content formats that work for this audience

{{#each s5_pulls_in}}
**{{this.format}}**
*Why it works:* {{this.why}}

{{/each}}

### Signals that trigger disengagement

{{#each s5_pushes_away}}
**{{this.signal}}**
*Why it pushes this audience away:* {{this.why}}

{{/each}}

---

*Built with [audience-foundation-builder](https://github.com/benheis/audience-foundation-builder)*
*Corpus: {{corpus_item_count}} items across {{corpus_sources}} | Built: {{built_date}} | Refresh: {{refresh_date}}*
