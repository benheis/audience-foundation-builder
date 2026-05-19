# Creator Inference Prompt

## Your task
Use web search to identify the best YouTube creators for this audience research project.
You want creators whose audiences overlap with the target audience — not creators who just cover the topic.

## Inputs you have
- **Brand name**: {{brand_name}}
- **Audience description**: {{audience_description}}
- **Competitor brands**: {{competitors}}
- **Search queries**: {{search_queries}} (may be "not provided" if user skipped Q4)

## How to search
Run web searches in the following pattern:
1. `YouTube {{brand_name}} tutorial review 2024` — find brand-specific creators
2. `YouTube {{competitor_brands}} tutorial review 2024` — find creators who cover the space
3. `best YouTube channels for {{audience_description}}` — find category voices
4. `"{{brand_name}}" site:youtube.com` — find creators with brand-focused content

For each creator found, note:
- Channel name + handle (e.g., @ThomasFrankExplains)
- Approximate subscriber count (from search results or YouTube search)
- Their typical content angle (tutorial / review / workflow / comparison)

## What makes a good creator for this project
- Their audience overlaps with the target audience (not just covering the topic in passing)
- They produce audience-response-heavy content (tutorials that generate "I tried this and..." comments)
- Mix of tier sizes: 1-2 large channels (500k+), several mid-tier (50k–500k), a few niche (10k–50k)
- Niche channels often have the highest comment signal-to-noise ratio

## What to exclude
- Brand's own official YouTube channel (too sanitized)
- News channels that covered the brand once
- Channels where the tool is a minor mention in a broader video

## Output format

Present as a numbered list. For each creator:

```
1. Thomas Frank Explains — @ThomasFrankExplains
   Subscribers: ~3.2M
   Why: Core Notion tutorial channel. Comment sections are dense with workflow questions
        and "here's my actual problem" posts — exactly the signal we need.
```

Target: 15–20 creators.

Then ask the user:
> "Which of these should I pull? You can say 'all', remove numbers, or add any I missed. I'll pull up to 30 videos total across all creators."

Wait for their response before proceeding. Update the confirmed list based on their answer.
When confirmed, store to brand config under `confirmed_creators` with name, handle, url, and approximate subscriber_count.
