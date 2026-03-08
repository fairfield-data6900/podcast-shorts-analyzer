---
name: podcast-shorts-analyzer
description: Use this skill when the user wants to analyze a podcast transcript and identify strong short-form video moments for Instagram Reels, YouTube Shorts, TikTok, or similar vertical clips. Trigger when the user asks to cut a podcast episode into short videos, find clip-worthy moments, extract hooks from a transcript, propose timestamps for social video snippets, or turn a long interview into short promotional segments. Also use when the user provides transcript files with timestamps and wants candidate clips, titles, captions, or an edit decision list for short-form social content.
---

# Podcast Shorts Analyzer

Analyze podcast transcripts and turn them into a practical shortlist of short-form video clip candidates.

The goal is not to summarize the whole episode. The goal is to find moments that can stand alone as compelling, high-retention clips for platforms like Instagram Reels.

This skill includes deterministic helper tools:

- `scripts/analyze_transcript.py`: parses transcript files and scores candidate clip windows
- `scripts/render_markdown_report.py`: turns analyzer JSON into a clean markdown handoff
- `assets/clip_candidates.schema.json`: schema for structured clip output
- `assets/clip_report_template.md`: reference shape for the markdown report
- `assets/speakers.json`: canonical speaker names, titles, nicknames, and roles for AI4U episodes
- `assets/branding.md`: required AI and Tech Institute branding and CTA guidance
- `assets/clip_candidate_rules.md`: viral short-form clip selection rubric

## When To Use This Skill

Use this skill when the user wants to:

- find the best moments in a podcast transcript for short videos
- cut an episode into Instagram-short style clips
- extract hooks, timestamps, and titles from transcript files
- identify social-media-ready highlights from interviews or panel discussions
- produce an edit decision list for a video editor

Do not use this skill for:

- full-episode summaries with no clip-selection goal
- long-form article writing or show notes unless the user also wants clip selection
- direct video editing when no transcript or episode content is available

## Inputs To Inspect First

Start by identifying what material the user has provided:

- transcript text
- SRT or SRT-like timestamped transcript
- speaker labels, if any
- episode topic, audience, and platform goal, if mentioned

Always read the skill assets before finalizing recommendations:

- read `assets/speakers.json` to map host and guest names into the episode overview and final handoff
- read `assets/branding.md` so every recommended short includes the required AI and Tech Institute call-to-action
- read `assets/clip_candidate_rules.md` to apply the current viral clip rubric during selection and ranking

If the transcript includes timestamps, preserve them and use them as the basis for clip recommendations.

If timestamps are missing, still identify likely clip boundaries, but clearly mark them as approximate.

## Preferred Execution Pattern

When the user provides a transcript file in the workspace, prefer this workflow:

1. Run `scripts/analyze_transcript.py` to generate a first-pass ranked clip list in JSON.
2. Inspect the highest-ranked clips yourself rather than trusting the heuristic ranking blindly.
3. Drop weak clips that are too context-dependent, repetitive, or intro-heavy.
4. Enrich the overview and clip notes with any matching speaker identities from `assets/speakers.json`.
5. Tag each clip with a likely primary speaker using transcript cues plus `assets/speakers.json`, and make the confidence explicit when the attribution is heuristic.
6. Check each candidate against `assets/clip_candidate_rules.md` and prefer clips with stronger alignment to the viral rubric.
7. Refine titles, hooks, captions, and CTAs so the final output feels editorial rather than machine-generated and complies with `assets/branding.md`.
8. If the user wants a handoff file, run `scripts/render_markdown_report.py` to create it.

Use the scripts for speed and structure. Use human judgment for final selection.

Example commands:

```bash
python .github/skills/podcast-shorts-analyzer/scripts/analyze_transcript.py \
	podcast_marketing_tool/data/AI4U\ Episode\ 9.txt \
	--output /tmp/episode9_clips.json \
	--top-k 5

python .github/skills/podcast-shorts-analyzer/scripts/render_markdown_report.py \
	/tmp/episode9_clips.json \
	--output /tmp/episode9_clips.md \
	--transcript-path podcast_marketing_tool/data/AI4U\ Episode\ 9.txt
```

## Core Workflow

### 1. Understand the episode context

Quickly determine:

- who is speaking
- what the episode is mainly about
- what audience the episode seems aimed at
- whether the tone is educational, inspirational, controversial, personal, tactical, or story-driven

This matters because a good short clip is context-sensitive. A strong educational clip often has a sharp takeaway, while a strong story clip often has tension, surprise, or emotional specificity.

### 2. Scan for clip-worthy moments

Look for moments with one or more of these traits:

- a strong opening hook in the first 1 to 2 lines
- a surprising claim or contrarian point
- a personal story with emotional stakes
- a concise explanation of a useful concept
- a memorable quote or sharp phrasing
- a clear before-and-after transformation
- a disagreement, tension point, or myth-busting moment
- a concrete list, framework, or how-to step sequence

Prefer moments that make sense without needing too much prior episode context.

Avoid moments that are weak for short-form use, such as:

- long setup with no payoff
- excessive filler words with little substance
- references that depend heavily on unseen earlier context
- clips that are repetitive, vague, or purely transitional

### 3. Choose clip boundaries

For each candidate clip:

- define a clear start timestamp
- define a clear end timestamp
- keep the clip tight and self-contained
- preserve enough lead-in for the hook to make sense
- trim trailing explanation once the key payoff lands

Default target length is 20 to 45 seconds.

If a moment is exceptionally strong, it can run up to about 60 seconds. If it needs more than that to make sense, it is probably not a strong Instagram-short candidate and should be deprioritized.

### 4. Score and rank candidates

Rank candidates using these factors:

- hook strength
- standalone clarity
- emotional or practical payoff
- likely retention value
- ease of editing into a vertical short
- relevance to the episode's target audience

Also apply the explicit rubric in `assets/clip_candidate_rules.md`:

- Unique Viewpoints
- Strong Personal Opinions
- Teachable Moments
- Emotional Hooks
- Concise Storytelling

If multiple clips are similar, prefer the one that is:

- more concise
- more vivid
- less dependent on surrounding context
- more likely to generate curiosity, comments, or shares

Treat the script scores as a starting point, not a verdict. A lower-scoring clip with a much cleaner standalone hook can still be the better Instagram-short choice.

When possible, explain which viral rules a chosen clip satisfies so the ranking is defensible.

### 5. Produce an editor-friendly output

Return the results in a structured format that a human editor can use immediately.

## Output Format

When the user does not specify another format, use this structure:

```markdown
# Short-Form Clip Candidates

## Episode Overview
- Episode title or file:
- Core topic:
- Target audience:
- Overall short-form angle:

## Top Clips

### Clip 1
- Working title:
- Start:
- End:
- Estimated length:
- Likely primary speaker:
- Speaker confidence:
- Viral rule alignment:
- Hook:
- Why this works:
- Transcript excerpt:
- Suggested on-screen caption:
- Instagram caption:
- Pinned comment:
- End-card text:
- Suggested CTA or end beat:

### Clip 2
- Working title:
- Start:
- End:
- Estimated length:
- Hook:
- Why this works:
- Transcript excerpt:
- Suggested on-screen caption:
- Suggested CTA or end beat:
```

Unless the user asks otherwise, provide 3 to 7 clip candidates.

If the user asks for structured data, return JSON that conforms to `assets/clip_candidates.schema.json`.

## Quality Bar

Each recommended clip should:

- start with a recognizable hook or immediate point of interest
- contain a complete idea, payoff, or story beat
- be short enough to edit cleanly into vertical video
- be understandable to someone who has not heard the full episode
- include timestamps that map back to the transcript when available

If no segment truly meets that bar, say so directly and explain why instead of forcing weak recommendations.

## Decision Rules And Edge Cases

If the transcript is messy or auto-generated:

- normalize obvious formatting mentally
- preserve original timestamps if they appear reliable
- mention uncertainty when wording is unclear

If there are multiple strong moments around the same theme:

- either merge them into one tighter candidate if the transitions are natural
- or keep them separate and explain the editorial difference

If the transcript contains multiple speakers:

- note when speaker interplay improves the clip
- avoid recommendations that depend on confusing back-and-forth with no setup
- if exact diarization is unavailable, use heuristic attribution and state the confidence clearly

If the user asks for only the best clips:

- return the top 3 ranked candidates and be more selective

If the user asks for a production-ready handoff:

- include clip IDs, exact timestamps, titles, and subtitle or caption suggestions
- prefer generating both JSON and markdown so an editor can scan the report while downstream tools use the structured output
- include the required AI and Tech Institute CTA and link from `assets/branding.md`
- include branded social metadata such as Instagram caption, pinned comment, and end-card text

If the transcript starts with host introductions or sponsor-like framing:

- aggressively deprioritize those segments unless they contain an unusually strong hook

If the best moment begins after a weak question:

- start the clip at the shortest point that still preserves meaning
- prefer trimming the question if the answer alone carries the hook

If the clip is powerful but slightly too long:

- propose a primary cut and a tighter alternate cut

## Writing Style

Be editorial, concrete, and selective.

Do not just list timestamps mechanically. Explain why each moment is worth cutting.

Prefer language that reflects actual short-form performance instincts, such as:

- strong hook
- clean payoff
- self-contained moment
- high curiosity
- emotionally resonant
- easy to cut
- too context-dependent

Do not pretend the heuristics are smarter than they are. When the script ranking and editorial judgment differ, explain the override briefly.

Treat `assets/branding.md` as mandatory policy, not optional flavor. Every final recommendation should include the required promotional link in the suggested metadata or CTA guidance.

## Files In This Skill

- `scripts/analyze_transcript.py`: deterministic parser and heuristic clip scorer
- `scripts/render_markdown_report.py`: markdown handoff generator with branding CTA injection
- `assets/clip_candidates.schema.json`: schema for structured results
- `assets/clip_report_template.md`: output template reference
- `assets/speakers.json`: canonical AI4U speaker roster
- `assets/branding.md`: required branding instructions and promotional link
- `assets/clip_candidate_rules.md`: viral clip selection rubric

- `scripts/analyze_transcript.py`: deterministic parser and heuristic clip scorer
- `scripts/render_markdown_report.py`: markdown handoff generator
- `assets/clip_candidates.schema.json`: schema for structured results
- `assets/clip_report_template.md`: output template reference

## Example Prompts

- Analyze this podcast transcript and suggest the best Instagram Reel clips.
- Find 5 short-form video moments from this interview transcript with timestamps and hooks.
- Turn this episode transcript into a ranked list of social video cuts.
- Read this SRT-style transcript and give me the top 3 clips for Instagram Shorts.