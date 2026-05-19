# Query Inference Prompt

## When this prompt is used
Always — at Q4 during setup. Infer queries from Q1–Q3 inputs and present for user confirmation.

## Inputs you have
- **Brand name**: {{brand_name}}
- **Audience description**: {{audience_description}}
- **Competitor brands**: {{competitors}}

## Query generation logic

**Core framing:** Think like someone who had a problem, searched for solutions, and eventually
discovered {{brand_name}} as the answer. What were they searching *before* they knew
{{brand_name}} existed? The goal is discovery-path and pre-awareness queries — the searches
that bring someone to a brand, not the searches of people who already use it.

This surfaces what problems the audience was trying to solve before they found the tool.
High-signal for understanding audience pain, not brand sentiment.

### Category 1: Problem-space queries (4 queries) — highest priority
These find discussions where {{brand_name}} may not even be mentioned.
The audience is describing a problem, not a product. Derive from the audience description.
- `[core problem the audience has] + reddit` — e.g., "keeping notes organized reddit"
- `[tool or method the audience tried] + not working` — the failure before they found the solution
- `[job or role from audience description] + how to [core activity]` — novice search framing
- `best [category of tool] reddit` — comparison research before committing to any tool

### Category 2: Discovery queries (3 queries)
These find people in the moment of learning about {{brand_name}} for the first time.
- `{{brand_name}} review` — opinion research from people evaluating, not already decided
- `{{brand_name}} vs {{top_competitor}}` — comparison threads (high signal — captures both audiences)
- `switched from {{competitor}} to {{brand_name}}` — transition stories: why they left, what they found

### Category 3: Frustration queries (3 queries)
These find the friction points the audience hits after adopting {{brand_name}}.
- `{{brand_name}} not working` — surfaces actual pain points
- `{{brand_name}} alternative` — captures people considering leaving
- `{{brand_name}} wish it could` — surfaces feature gaps the audience articulates

## Output format

Present as a numbered list with category labels:

```
Problem-space queries (pre-awareness):
1. "knowledge management workflow reddit"
2. "notion not keeping up with notes"
3. "freelancer project management how to"
4. "best productivity app reddit"

Discovery queries:
5. "notion review"
6. "notion vs confluence"
7. "switched from confluence to notion"

Frustration queries:
8. "notion not working"
9. "notion alternative"
10. "notion wish it could"
```

Then ask:
> "These are the search queries I'll run across Reddit and YouTube. Want to add, remove, or change any? Or say 'looks good' to continue."

Wait for response. Update based on feedback.
Store confirmed queries to brand config under `search_queries`.
