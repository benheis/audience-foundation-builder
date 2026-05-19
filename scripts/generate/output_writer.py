#!/usr/bin/env python3
"""
Output writer — fills Kieran's exact template format from agent extraction output.

Reads extraction results (JSON) from processed/ and writes the two output files:
  - audience-delight-profile.md
  - vocabulary-evidence.md (delegated to evidence_writer.py)

Input:  ~/audience-foundation/<brand-slug>/processed/extraction-results.json
Output: ~/audience-foundation/<brand-slug>/output/audience-delight-profile.md
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

from jinja2 import Environment, BaseLoader

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts.utils.config import load_brand
from scripts.utils.progress import section, ok, warn, error

OUTPUT_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "output"
PROCESSED_DIR_TEMPLATE = Path.home() / "audience-foundation" / "{brand_slug}" / "processed"

PROFILE_TEMPLATE = """\
---
context: audience-delight
brand: {{ brand }}
audience: {{ audience }}
built: {{ built_date }}
corpus: {{ corpus_stats }}
refresh: quarterly
load-with: creator-style.md, market-positioning.md, customer-journey.md
---

# Audience Delight Profile — {{ brand }}

> Built with /audience-foundation-builder. Based on {{ corpus_stats }}.
> Refresh quarterly: run `/audience-foundation-builder` and select "{{ brand_slug }}".

> **What this is NOT:** A firmographic ICP. No job titles, company sizes, or industry segments.
>
> **What this IS:** The specific moments this audience lights up, the exact complaints they voice in their own words, and the inside language that marks insiders from outsiders.
>
> **Which skills use it:** Load before writing any {{ brand }} content. Sections 1–3 before every piece. Section 4 when editing copy. Section 5 before choosing format or angle.

---

## Section 1: Who They Are (In Their Own Words)

> **IDENTITY — NOT DEMOGRAPHICS**
> Use this section to hear how they frame themselves before using any adjective to describe them.

{% if s1.synthesis %}
{{ s1.synthesis }}
{% else %}
### How they describe themselves
{% set self_shown = s1.self_descriptions[:3] %}
{% set self_remaining = (s1.self_descriptions | length) - 3 %}
{% for quote in self_shown %}
- {{ quote }}
{% endfor %}
{% if self_remaining > 0 %}
*(+{{ self_remaining }} more in the full extraction results)*
{% endif %}

### How they want to be seen by their peers
{% set peer_shown = s1.peer_descriptions[:3] %}
{% set peer_remaining = (s1.peer_descriptions | length) - 3 %}
{% for quote in peer_shown %}
- {{ quote }}
{% endfor %}
{% if peer_remaining > 0 %}
*(+{{ peer_remaining }} more in the full extraction results)*
{% endif %}
{% endif %}

### Sophistication level
{{ s1.sophistication }}

---

## Section 2: What Makes Them Light Up

> **DELIGHT SIGNALS**
> Topics and moments that generate real engagement — the specific angles within categories, not the categories themselves.

### Topics they can't stop talking about
{% for topic in s2.topics %}
- {{ topic }}
{% endfor %}

### "Finally someone said it" moments
{% for moment in s2.finally_said_it %}
{% if moment is mapping %}
> {{ moment.text }}
> — *{{ moment.source_description }}*

{% else %}
> {{ moment }}

{% endif %}
{% endfor %}
### Content they forward to colleagues
{% for item in s2.forwarded_content %}
- {{ item }}
{% endfor %}

### What makes them reach out
{% for trigger in s2.reach_out_triggers %}
- {{ trigger }}
{% endfor %}

---

## Section 3: What Frustrates Them

> **PAIN POINTS — IN THEIR LANGUAGE, NOT YOURS**
> Each entry has three layers: the name (use in content), the quote (their actual words), and the structural why (the content angle).

{% for pain in s3.pain_points %}
### {{ loop.index }}. {{ pain.name }}
**How they describe it:** {{ pain.quote }}
**Why it's still unresolved:** {{ pain.why_unresolved }}

{% endfor %}
### Objections and misconceptions
{% for obj in s3.objections %}
- *"{{ obj.misconception }}"* ({{ obj.reality }})
{% endfor %}

---

## Section 4: Vocabulary

> **LANGUAGE THAT SIGNALS INSIDER VS. OUTSIDER**
> Use the "They say" column in copy. "They don't say" marks you as someone who doesn't know the audience.

### They say / They don't say
| Concept | They say | They DON'T say |
|---|---|---|
{% for row in s4.vocabulary_pairs %}| {{ row.concept }} | {{ row.they_say }} | {{ row.they_dont_say }} |
{% endfor %}

### In-group terms they use without explanation
{% for term in s4.ingroup_terms %}
- `{{ term }}`
{% endfor %}

### Vendor speak to avoid
{% for phrase in s4.vendor_speak %}
- ~~{{ phrase }}~~
{% endfor %}

---

## Section 5: What Pulls Them In vs. Pushes Them Away

> **CONTENT TRIGGERS**
> Use Pulls before choosing format. Use Pushes as a pre-publish checklist.

### Pulls them in
{% for item in s5.pulls_in %}
- **{{ item.format }}** — {{ item.why }}
{% endfor %}

### Pushes them away
{% for item in s5.pushes_away %}
- **{{ item.signal }}** — {{ item.why }}
{% endfor %}

---

*Built: {{ built_date }} | Sources: {{ corpus_stats }} | Refresh: quarterly*
*Re-run command: `/audience-foundation-builder` → select "{{ brand_slug }}"*
*Full source attribution and vocabulary evidence: vocabulary-evidence.md*
"""


def load_extraction(brand_slug: str) -> dict | None:
    proc_dir = Path(str(PROCESSED_DIR_TEMPLATE).format(brand_slug=brand_slug))
    candidates = sorted(proc_dir.glob("extraction-results-*.json"), reverse=True)
    if not candidates:
        return None
    return json.loads(candidates[0].read_text())


def build_corpus_stats(extraction: dict) -> str:
    stats = extraction.get("corpus_stats", {})
    parts = []
    if stats.get("reddit"):
        parts.append(f"{stats['reddit']} Reddit comments")
    if stats.get("youtube"):
        parts.append(f"{stats['youtube']} YouTube comments")
    if stats.get("app_store"):
        parts.append(f"{stats['app_store']} App Store reviews")
    if stats.get("trustpilot"):
        parts.append(f"{stats['trustpilot']} Trustpilot reviews")
    if stats.get("internal"):
        parts.append(f"{stats['internal']} internal sources")
    return ", ".join(parts) if parts else "multi-source corpus"


def render_profile(brand_slug: str, extraction: dict, brand_config: dict) -> str:
    env = Environment(loader=BaseLoader(), trim_blocks=True, lstrip_blocks=True)
    tmpl = env.from_string(PROFILE_TEMPLATE)
    return tmpl.render(
        brand=brand_config.get("brand", brand_slug),
        brand_slug=brand_slug,
        audience=brand_config.get("audience", ""),
        built_date=date.today().isoformat(),
        corpus_stats=build_corpus_stats(extraction),
        s1=extraction.get("section1", {}),
        s2=extraction.get("section2", {}),
        s3=extraction.get("section3", {}),
        s4=extraction.get("section4", {}),
        s5=extraction.get("section5", {}),
    )


def check_line_count(content: str) -> int:
    return len(content.splitlines())


def run(brand_slug: str) -> int:
    section("Output Writer — Generating audience-delight-profile.md")

    brand_config = load_brand(brand_slug)
    if not brand_config:
        error(f"No brand config found for '{brand_slug}'.")
        return 1

    extraction = load_extraction(brand_slug)
    if not extraction:
        error(
            f"No extraction results found for '{brand_slug}'. "
            "Run the extraction phase first."
        )
        return 1

    content = render_profile(brand_slug, extraction, brand_config)
    line_count = check_line_count(content)

    if line_count > 600:
        warn(
            f"Profile is {line_count} lines — exceeds Kieran's 600-line limit. "
            "Consider trimming secondary detail into a sub-file. "
            "The agent will guide you through this."
        )

    output_dir = Path(str(OUTPUT_DIR_TEMPLATE).format(brand_slug=brand_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "audience-delight-profile.md"
    output_path.write_text(content)

    ok(f"Profile written — {line_count} lines → {output_path}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python output_writer.py <brand-slug>")
        sys.exit(1)
    sys.exit(run(sys.argv[1]))
