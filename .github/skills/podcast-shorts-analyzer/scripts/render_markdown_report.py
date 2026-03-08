#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def format_duration(seconds: float) -> str:
    return f"{seconds:.1f}s"


def skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_branding_guidance() -> dict[str, str]:
    branding_path = skill_root() / "assets" / "branding.md"
    if not branding_path.exists():
        return {"link": "", "cta": ""}

    content = branding_path.read_text(encoding="utf-8")
    match = re.search(r"https://www\.fairfield\.edu/[^\s*]+", content)
    link = match.group(0).rstrip("*).,") if match else ""
    cta = "Learn more at the AI and Tech Institute"
    return {"link": link, "cta": cta}


def render_report(data: dict, transcript_path: str) -> str:
    overview = data.get("episode_overview", {})
    clips = data.get("top_candidates", [])
    branding = load_branding_guidance()
    speaker_text = ", ".join(overview.get("speaker_names") or []) or "Unknown"
    topic_text = ", ".join(overview.get("topic_keywords") or []) or "Unknown"
    speaker_profiles = overview.get("speaker_profiles") or []
    featured_guest = overview.get("featured_guest") or {}

    lines: list[str] = []
    lines.append("# Short-Form Clip Candidates")
    lines.append("")
    lines.append("## Episode Overview")
    lines.append(f"- Source file: {overview.get('source_file', transcript_path)}")
    lines.append(f"- Estimated duration: {format_duration(overview.get('estimated_duration_seconds', 0.0))}")
    lines.append(f"- Speakers: {speaker_text}")
    lines.append(f"- Topic keywords: {topic_text}")
    if branding.get("link"):
        lines.append(f"- Required promotional link: {branding['link']}")
    if featured_guest:
        lines.append(f"- Featured guest: {featured_guest.get('name', 'Unknown')}")
    lines.append("")

    if speaker_profiles:
        lines.append("## Known Speaker Profiles")
        for speaker in speaker_profiles:
            name = speaker.get("name", "Unknown")
            title = speaker.get("title", "")
            role = speaker.get("role", "")
            nickname = speaker.get("nickname", "")
            lines.append(f"- {name} ({nickname}): {title}. Role: {role}")
        lines.append("")

    lines.append("## Top Clips")
    lines.append("")

    for index, clip in enumerate(clips, start=1):
        lines.append(f"### Clip {index}: {clip.get('working_title', 'Clip candidate')}")
        lines.append(f"- Start: {clip.get('start_timestamp')}")
        lines.append(f"- End: {clip.get('end_timestamp')}")
        lines.append(f"- Estimated length: {format_duration(clip.get('duration_seconds', 0.0))}")
        lines.append(f"- Score: {clip.get('score')}")
        lines.append(f"- Likely primary speaker: {clip.get('primary_speaker_name')} ({clip.get('speaker_confidence')} confidence)")
        lines.append(f"- Attribution reason: {clip.get('speaker_attribution_reason')}")
        lines.append(f"- Viral rule alignment: {clip.get('viral_rule_summary')}")
        lines.append(f"- Hook: {clip.get('hook')}")
        lines.append(f"- Why this works: {clip.get('why_it_works')}")
        lines.append(f"- Transcript excerpt: {clip.get('excerpt')}")
        lines.append(f"- Suggested on-screen caption: {clip.get('caption_suggestion')}")
        if branding.get("link"):
            lines.append(f"- Suggested CTA or end beat: Reinforce the takeaway, then direct viewers to {branding['cta']}: {branding['link']}")
            lines.append(f"- Description CTA: {branding['cta']}: {branding['link']}")
        else:
            lines.append("- Suggested CTA or end beat: Reinforce the takeaway or end on the sharpest sentence.")
        if clip.get("instagram_caption"):
            lines.append(f"- Instagram caption: {clip.get('instagram_caption')}")
        if clip.get("pinned_comment"):
            lines.append(f"- Pinned comment: {clip.get('pinned_comment')}")
        if clip.get("end_card_text"):
            lines.append(f"- End-card text: {clip.get('end_card_text')}")
        if clip.get("viral_rule_scores"):
            lines.append(f"- Viral rule scores: {json.dumps(clip.get('viral_rule_scores'), ensure_ascii=True)}")
        lines.append("")

    if branding.get("link"):
        lines.append("## Branding Notes")
        lines.append(f"- Include this link in the post description: {branding['link']}")
        lines.append(f"- Include an on-screen or end-card CTA: {branding['cta']}: {branding['link']}")
        lines.append("- Mention the AI and Tech Institute verbally when the clip edit supports a natural call-to-action.")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a markdown clip report from analyzer JSON output.")
    parser.add_argument("analysis_json", help="Path to JSON output from analyze_transcript.py")
    parser.add_argument("--output", required=True, help="Path to markdown output file")
    parser.add_argument("--transcript-path", default="", help="Original transcript path for display")
    args = parser.parse_args()

    data = json.loads(Path(args.analysis_json).read_text(encoding="utf-8"))
    markdown = render_report(data, transcript_path=args.transcript_path)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()