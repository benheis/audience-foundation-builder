# Subreddit Inference Prompt

## Your task
Use web search to identify the best subreddits for this audience research project.
You have four inputs from the user's setup. Use all four to surface the most signal-dense communities.

## Inputs you have
- **Brand name**: {{brand_name}}
- **Audience description**: {{audience_description}}
- **Competitor brands**: {{competitors}}
- **Search queries**: {{search_queries}} (may be "not provided" if user skipped Q4)

## How to search
Run web searches in the following pattern:
1. `site:reddit.com {{brand_name}} community` — find branded subreddits
2. `site:reddit.com {{competitor_brands}} users discussion` — find competitor communities
3. `reddit subreddits for {{audience_description}}` — find category subreddits
4. Search for the audience's job titles or roles + reddit — find professional subreddits

## What makes a good subreddit for this project
- Active: posts within the last 30 days, not abandoned
- Relevant: the audience description maps to a real portion of the community
- Signal-dense: people discuss their real problems, not just share links
- Not brand-controlled: official brand subreddits often have moderated/scrubbed content

## What to exclude
- Subreddits where the brand's own team primarily posts (too sanitized)
- Subreddits with <1,000 members unless exceptionally active
- Subreddits about topics adjacent but not directly relevant to the audience

## Output format

Present as a numbered list with rationale. For each subreddit:

```
1. r/SubredditName
   Members: [number from search results, or "~Xk" if approximate]
   Why: [1-2 sentences — why this community has the target audience and the signal we need]
```

Target: 10–15 subreddits.

Then ask the user:
> "Which of these should I include? You can say 'all', remove numbers (e.g. 'drop 4, 9'), or add any I missed."

Wait for their response before proceeding. Update the confirmed list based on their answer.
When confirmed, store to brand config under `confirmed_subreddits`.
