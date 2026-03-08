#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TIMESTAMP_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[\.,]\d{3})\s*-->\s*(?P<end>\d{2}:\d{2}:\d{2}[\.,]\d{3})"
)
SPEAKER_RE = re.compile(r"^(?P<speaker>[A-Z][A-Za-z0-9 .'-]{1,40}):\s+(?P<text>.+)$")
WORD_RE = re.compile(r"[A-Za-z0-9']+")

HOOK_PHRASES = {
    "the hard part": 2.5,
    "what motivated": 2.0,
    "one of the things": 1.3,
    "the truth is": 2.5,
    "i think": 0.4,
    "i found this": 1.2,
    "tell us about": 1.2,
    "walk us through": 1.3,
    "people are not aware": 2.0,
    "i suffer from": 3.0,
    "completely online": 1.0,
    "very difficult": 1.5,
    "different approach": 2.3,
}

STORY_PHRASES = {
    "i suffer from": 3.5,
    "i've had": 2.4,
    "i found this": 1.4,
    "i started": 1.4,
    "i was helping": 1.8,
    "the hard part": 2.2,
    "you get used to it": 2.0,
    "i think it's hard": 2.3,
    "i realized": 2.2,
    "what happened": 1.8,
}

PAYOFF_PHRASES = {
    "because": 0.6,
    "so": 0.4,
    "but": 0.5,
    "that means": 1.8,
    "the result": 1.8,
    "the hard part": 1.6,
    "the key": 2.0,
    "what happened": 1.7,
    "i realized": 2.0,
    "it would have me": 1.2,
}

NEGATIVE_PHRASES = {
    "welcome back": -3.0,
    "joined by": -1.5,
    "today we have": -1.8,
    "last time we talked": -2.0,
    "this time we're going to": -1.5,
    "um": -0.2,
    "uh": -0.2,
}

SETUP_PHRASES = {
    "welcome back": -4.0,
    "today we have": -3.0,
    "let's start with": -2.8,
    "tell us about": -2.4,
    "walk us through": -2.4,
    "is that right": -1.8,
    "we're interviewing": -3.0,
    "joined by": -2.2,
    "last time we talked": -3.0,
    "this time we're going to": -2.5,
}


@dataclass
class Segment:
    index: int
    start: float
    end: float
    text: str
    speaker: str | None


def skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_speaker_profiles() -> list[dict[str, Any]]:
    speakers_path = skill_root() / "assets" / "speakers.json"
    if not speakers_path.exists():
        return []
    return json.loads(speakers_path.read_text(encoding="utf-8"))


def load_branding_guidance() -> dict[str, str]:
    branding_path = skill_root() / "assets" / "branding.md"
    if not branding_path.exists():
        return {"link": "", "cta": "Learn more at the AI and Tech Institute"}

    content = branding_path.read_text(encoding="utf-8")
    match = re.search(r"https://www\.fairfield\.edu/[^\s*]+", content)
    link = match.group(0).rstrip("*).,") if match else ""
    return {"link": link, "cta": "Learn more at the AI and Tech Institute"}


def load_clip_candidate_rules() -> list[str]:
    rules_path = skill_root() / "assets" / "clip_candidate_rules.md"
    if not rules_path.exists():
        return []
    content = rules_path.read_text(encoding="utf-8")
    return re.findall(r"\*\*(.+?)\*\*", content)


def speaker_aliases(profile: dict[str, Any]) -> list[str]:
    aliases: list[str] = []
    name = (profile.get("name") or "").strip()
    nickname = (profile.get("nickname") or "").strip()
    if name:
        aliases.append(name.lower())
        parts = [part.strip(".,") for part in name.split() if part.strip(".,")]
        if parts:
            aliases.append(parts[0].lower())
            aliases.append(parts[-1].lower())
    if nickname:
        aliases.append(nickname.lower())
    return [alias for alias in aliases if alias]


def choose_featured_guest(segments: list[Segment], matched_speakers: list[dict[str, Any]]) -> dict[str, Any] | None:
    guest_profiles = [speaker for speaker in matched_speakers if "guest" in (speaker.get("role") or "").lower()]
    if not guest_profiles:
        return None

    opening_text = " ".join(segment.text for segment in segments[:45]).lower()
    scored_profiles: list[tuple[int, dict[str, Any]]] = []
    for profile in guest_profiles:
        score = 0
        for alias in speaker_aliases(profile):
            score += opening_text.count(alias)
        scored_profiles.append((score, profile))

    scored_profiles.sort(key=lambda item: item[0], reverse=True)
    if scored_profiles and scored_profiles[0][0] > 0:
        return scored_profiles[0][1]
    return guest_profiles[0]


def choose_primary_host(matched_speakers: list[dict[str, Any]]) -> dict[str, Any] | None:
    host_like = [
        speaker
        for speaker in matched_speakers
        if any(token in ((speaker.get("role") or "") + " " + (speaker.get("title") or "")).lower() for token in ["host", "co-host"])
    ]
    if host_like:
        host_like.sort(key=lambda speaker: 0 if "co-host" in (speaker.get("role") or "").lower() else 1)
        return host_like[0]
    return matched_speakers[0] if matched_speakers else None


def infer_primary_speaker(
    text: str,
    matched_speakers: list[dict[str, Any]],
    featured_guest: dict[str, Any] | None,
) -> dict[str, str]:
    lowered = text.lower()
    question_count = text.count("?")
    first_person_count = len(re.findall(r"\b(i|my|me|ive|i've|im|i'm)\b", lowered))

    explicit_matches: list[dict[str, Any]] = []
    for speaker in matched_speakers:
        if any(alias and re.search(rf"\b{re.escape(alias)}\b", lowered) for alias in speaker_aliases(speaker)):
            explicit_matches.append(speaker)

    if len(explicit_matches) == 1:
        speaker = explicit_matches[0]
        return {
            "primary_speaker_name": speaker.get("name", "Unknown"),
            "primary_speaker_role": speaker.get("role", ""),
            "speaker_confidence": "high",
            "speaker_attribution_reason": "explicit name or nickname match inside the selected clip",
        }

    if featured_guest and first_person_count >= 3 and question_count <= 1:
        return {
            "primary_speaker_name": featured_guest.get("name", "Unknown"),
            "primary_speaker_role": featured_guest.get("role", ""),
            "speaker_confidence": "medium",
            "speaker_attribution_reason": "first-person, story-driven answer likely spoken by the featured guest",
        }

    primary_host = choose_primary_host(matched_speakers)
    if primary_host and question_count >= 1 and first_person_count <= 2:
        return {
            "primary_speaker_name": primary_host.get("name", "Unknown"),
            "primary_speaker_role": primary_host.get("role", ""),
            "speaker_confidence": "low",
            "speaker_attribution_reason": "question-led segment likely spoken by a host or interviewer",
        }

    if featured_guest:
        return {
            "primary_speaker_name": featured_guest.get("name", "Unknown"),
            "primary_speaker_role": featured_guest.get("role", ""),
            "speaker_confidence": "low",
            "speaker_attribution_reason": "defaulting to the featured guest because the clip is answer-oriented but unlabeled",
        }

    return {
        "primary_speaker_name": "Unknown",
        "primary_speaker_role": "",
        "speaker_confidence": "low",
        "speaker_attribution_reason": "no strong speaker signal found in the transcript window",
    }


def build_branded_metadata(clip: dict[str, Any], speaker_attribution: dict[str, str]) -> dict[str, str]:
    branding = load_branding_guidance()
    link = branding.get("link", "")
    cta = branding.get("cta", "Learn more at the AI and Tech Institute")
    speaker_name = speaker_attribution.get("primary_speaker_name", "This guest")
    hook = clip.get("hook", "")
    working_title = clip.get("working_title", "Podcast clip")

    caption = f"{working_title}\n\n{hook}\n\n{cta}: {link}".strip()
    pinned_comment = f"What stood out most from this moment with {speaker_name}? {cta}: {link}".strip()
    end_card_text = f"{cta}\n{link}".strip()
    description_cta = f"{cta}: {link}".strip()
    return {
        "instagram_caption": caption,
        "pinned_comment": pinned_comment,
        "end_card_text": end_card_text,
        "description_cta": description_cta,
    }


def assess_clip_candidate_rules(text: str, duration: float) -> dict[str, Any]:
    lowered = text.lower()
    rules = load_clip_candidate_rules()
    available_rules = set(rules)

    unique_viewpoints = 0.0
    if any(phrase in lowered for phrase in ["but", "however", "different approach", "the truth is", "counter", "not many people are aware"]):
        unique_viewpoints += 1.8
    if any(phrase in lowered for phrase in ["common wisdom", "usually", "people think", "we think"]):
        unique_viewpoints += 1.0

    strong_opinions = 0.0
    if any(phrase in lowered for phrase in ["i think", "i believe", "i wanted", "i decided", "the hard part"]):
        strong_opinions += 1.4
    if any(phrase in lowered for phrase in ["absolutely", "definitely", "hilarious", "great", "lucky"]):
        strong_opinions += 0.8

    teachable_moments = 0.0
    if any(phrase in lowered for phrase in ["how", "what happened", "that means", "the key", "first", "then", "steps", "framework"]):
        teachable_moments += 1.8
    if any(phrase in lowered for phrase in ["i realized", "i learned", "it would have me", "pass a very difficult"]):
        teachable_moments += 1.2

    emotional_hooks = 0.0
    if any(phrase in lowered for phrase in ["i suffer from", "hard part", "hilarious", "great", "lucky", "wow"]):
        emotional_hooks += 2.0
    if text.count("?") >= 1 or "!" in text:
        emotional_hooks += 0.8

    concise_storytelling = 0.0
    if 18.0 <= duration <= 45.0:
        concise_storytelling += 1.6
    if any(phrase in lowered for phrase in ["first", "then", "but then", "because", "so"]):
        concise_storytelling += 1.1
    if len(WORD_RE.findall(lowered)) >= 25:
        concise_storytelling += 0.6

    rule_scores = {
        "Unique Viewpoints": round(unique_viewpoints, 2),
        "Strong Personal Opinions": round(strong_opinions, 2),
        "Teachable Moments": round(teachable_moments, 2),
        "Emotional Hooks": round(emotional_hooks, 2),
        "Concise Storytelling": round(concise_storytelling, 2),
    }
    matched_rules = [name for name, score in rule_scores.items() if score >= 1.8 and (not available_rules or name in available_rules)]
    summary = ", ".join(matched_rules) if matched_rules else "No strong viral rule alignment"
    return {
        "viral_rule_scores": rule_scores,
        "viral_rule_matches": matched_rules,
        "viral_rule_summary": summary,
        "viral_rule_total": round(sum(rule_scores.values()), 2),
    }


def parse_timestamp(value: str) -> float:
    hours, minutes, rest = value.replace(",", ".").split(":")
    seconds = float(rest)
    return int(hours) * 3600 + int(minutes) * 60 + seconds


def format_timestamp(value: float) -> str:
    millis = int(round((value - int(value)) * 1000))
    total_seconds = int(value)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_srt_like(content: str) -> list[Segment]:
    lines = content.splitlines()
    segments: list[Segment] = []
    index = 0
    current_start: float | None = None
    current_end: float | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal index, current_start, current_end, buffer
        if current_start is None or current_end is None or not buffer:
            buffer = []
            return
        raw_text = normalize_text(" ".join(buffer))
        speaker = None
        match = SPEAKER_RE.match(raw_text)
        if match:
            speaker = match.group("speaker")
            raw_text = match.group("text")
        segments.append(
            Segment(
                index=index,
                start=current_start,
                end=current_end,
                text=raw_text,
                speaker=speaker,
            )
        )
        index += 1
        current_start = None
        current_end = None
        buffer = []

    for line in lines:
        stripped = line.strip()
        ts_match = TIMESTAMP_RE.search(stripped)
        if ts_match:
            flush()
            current_start = parse_timestamp(ts_match.group("start"))
            current_end = parse_timestamp(ts_match.group("end"))
            continue
        if not stripped:
            flush()
            continue
        if stripped.isdigit() and current_start is None:
            continue
        buffer.append(stripped)

    flush()
    return segments


def parse_plaintext(content: str) -> list[Segment]:
    blocks = [normalize_text(block) for block in re.split(r"\n\s*\n", content) if normalize_text(block)]
    segments: list[Segment] = []
    cursor = 0.0
    for index, block in enumerate(blocks):
        words = max(len(WORD_RE.findall(block)), 1)
        duration = min(max(words / 2.8, 4.0), 22.0)
        segments.append(Segment(index=index, start=cursor, end=cursor + duration, text=block, speaker=None))
        cursor += duration
    return segments


def load_segments(path: Path) -> list[Segment]:
    content = path.read_text(encoding="utf-8")
    if TIMESTAMP_RE.search(content):
        segments = parse_srt_like(content)
    else:
        segments = parse_plaintext(content)
    return [segment for segment in segments if segment.text]


def score_text(text: str) -> dict[str, float]:
    lowered = text.lower()
    words = WORD_RE.findall(lowered)
    word_count = len(words)
    unique_ratio = len(set(words)) / word_count if word_count else 0.0
    question_count = text.count("?")
    question_bonus = 0.6 if question_count == 1 else 0.0
    number_bonus = 1.0 if re.search(r"\b\d+\b", text) else 0.0
    quote_bonus = 0.8 if '"' in text else 0.0
    exclamation_bonus = 0.8 if "!" in text else 0.0

    hook_score = sum(weight for phrase, weight in HOOK_PHRASES.items() if phrase in lowered)
    story_score = sum(weight for phrase, weight in STORY_PHRASES.items() if phrase in lowered)
    payoff_score = sum(weight for phrase, weight in PAYOFF_PHRASES.items() if phrase in lowered)
    penalty_score = sum(weight for phrase, weight in NEGATIVE_PHRASES.items() if phrase in lowered)
    setup_penalty = sum(weight for phrase, weight in SETUP_PHRASES.items() if phrase in lowered)
    filler_count = len(re.findall(r"\b(um|uh|like|you know)\b", lowered))
    filler_penalty = min(filler_count * 0.25, 2.0)
    density_score = min(word_count / 35.0, 2.0) + unique_ratio * 2.0
    first_person_bonus = min(len(re.findall(r"\b(i|my|me)\b", lowered)) * 0.18, 2.4)
    starts_with_connector_penalty = -1.2 if re.match(r"^(and|but|so|because)\b", lowered) else 0.0
    question_penalty = -1.4 if question_count >= 2 else 0.0
    intro_penalty = -1.5 if word_count < 12 else 0.0

    return {
        "hook": hook_score + question_bonus + exclamation_bonus + story_score,
        "payoff": payoff_score + number_bonus + quote_bonus + first_person_bonus,
        "clarity": density_score - filler_penalty,
        "penalty": penalty_score + setup_penalty + starts_with_connector_penalty + question_penalty + intro_penalty - filler_penalty,
    }


def candidate_reason(metrics: dict[str, float], text: str) -> str:
    reasons: list[str] = []
    lowered = text.lower()
    if metrics["hook"] >= 3.0:
        reasons.append("opens with a strong hook")
    if metrics["payoff"] >= 2.0:
        reasons.append("contains a clear payoff or takeaway")
    if any(phrase in lowered for phrase in STORY_PHRASES):
        reasons.append("has personal stakes")
    if re.search(r"\b(first|second|three|steps|framework)\b", lowered):
        reasons.append("contains a structured idea that edits well")
    if not reasons:
        reasons.append("is relatively self-contained and concise")
    return "; ".join(reasons)


def build_candidates(
    segments: list[Segment],
    min_duration: float,
    max_duration: float,
    matched_speakers: list[dict[str, Any]],
    featured_guest: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for start_index in range(len(segments)):
        text_parts: list[str] = []
        speakers: set[str] = set()
        for end_index in range(start_index, min(start_index + 8, len(segments))):
            segment = segments[end_index]
            text_parts.append(segment.text)
            if segment.speaker:
                speakers.add(segment.speaker)
            duration = segment.end - segments[start_index].start
            if duration < min_duration:
                continue
            if duration > max_duration:
                break

            text = normalize_text(" ".join(text_parts))
            metrics = score_text(text)
            rule_assessment = assess_clip_candidate_rules(text, duration)
            total_score = (
                metrics["hook"] * 2.0
                + metrics["payoff"] * 1.9
                + metrics["clarity"] * 1.3
                + metrics["penalty"]
                + rule_assessment["viral_rule_total"] * 1.2
            )
            excerpt = text[:240].rstrip()
            hook_text = normalize_text(" ".join(part for part in text_parts[:2]))[:140]
            hook_text = re.sub(r"^(and|but|so|because)\s+", "", hook_text, flags=re.IGNORECASE)
            title_seed = normalize_text(text.split(".")[0]).strip('"').strip()
            title_seed = re.sub(r"^(and|but|so|because|um|uh)\s+", "", title_seed, flags=re.IGNORECASE)
            title_seed = re.sub(r"[^A-Za-z0-9 ]+", "", title_seed).strip()
            working_title = title_seed[:70] or "Clip candidate"
            candidate = {
                "start": segments[start_index].start,
                "end": segment.end,
                "duration_seconds": round(duration, 2),
                "start_timestamp": format_timestamp(segments[start_index].start),
                "end_timestamp": format_timestamp(segment.end),
                "score": round(total_score, 2),
                "hook_score": round(metrics["hook"], 2),
                "payoff_score": round(metrics["payoff"], 2),
                "clarity_score": round(metrics["clarity"], 2),
                "speaker_count": len(speakers),
                "working_title": working_title,
                "hook": hook_text,
                "excerpt": excerpt,
                "why_it_works": candidate_reason(metrics, text),
                "caption_suggestion": hook_text[:90],
            }
            attribution = infer_primary_speaker(text, matched_speakers, featured_guest)
            candidate.update(attribution)
            candidate.update(build_branded_metadata(candidate, attribution))
            candidate.update(rule_assessment)
            candidates.append(candidate)
    return candidates


def dedupe_candidates(candidates: list[dict[str, Any]], overlap_threshold: float = 0.65) -> list[dict[str, Any]]:
    chosen: list[dict[str, Any]] = []
    for candidate in sorted(candidates, key=lambda item: item["score"], reverse=True):
        keep = True
        for existing in chosen:
            overlap_start = max(candidate["start"], existing["start"])
            overlap_end = min(candidate["end"], existing["end"])
            overlap = max(0.0, overlap_end - overlap_start)
            shortest = min(candidate["duration_seconds"], existing["duration_seconds"])
            if shortest > 0 and overlap / shortest >= overlap_threshold:
                keep = False
                break
        if keep:
            chosen.append(candidate)
    return chosen


def build_episode_overview(segments: list[Segment], source: Path) -> dict[str, Any]:
    full_text = " ".join(segment.text for segment in segments[:30])
    all_text = " ".join(segment.text for segment in segments).lower()
    words = WORD_RE.findall(full_text.lower())
    stop_words = {
        "the", "a", "and", "to", "of", "it", "is", "we", "i", "you", "in", "that", "for", "on", "this", "with",
        "are", "was", "be", "as", "have", "they", "but", "so", "at", "or", "if", "from", "about",
    }
    freq: dict[str, int] = {}
    for word in words:
        if len(word) < 4 or word in stop_words:
            continue
        freq[word] = freq.get(word, 0) + 1
    top_terms = [term for term, _count in sorted(freq.items(), key=lambda item: (-item[1], item[0]))[:6]]
    speakers = sorted({segment.speaker for segment in segments if segment.speaker})
    known_speakers = load_speaker_profiles()
    matched_speakers: list[dict[str, Any]] = []
    for speaker in known_speakers:
        name = speaker.get("name", "")
        nickname = speaker.get("nickname", "")
        last_name = name.split()[-1].rstrip(",") if name else ""
        patterns = [name.lower(), nickname.lower(), last_name.lower()]
        if any(pattern and pattern in all_text for pattern in patterns):
            matched_speakers.append(speaker)

    display_speakers = speakers or [speaker.get("name", "") for speaker in matched_speakers if speaker.get("name")]
    featured_guest = choose_featured_guest(segments, matched_speakers)
    return {
        "source_file": source.name,
        "estimated_duration_seconds": round(segments[-1].end if segments else 0.0, 2),
        "speaker_names": display_speakers,
        "speaker_profiles": matched_speakers,
        "featured_guest": featured_guest,
        "topic_keywords": top_terms,
    }


def analyze_transcript(path: Path, top_k: int, min_duration: float, max_duration: float) -> dict[str, Any]:
    segments = load_segments(path)
    overview = build_episode_overview(segments, path)
    matched_speakers = overview.get("speaker_profiles") or []
    featured_guest = overview.get("featured_guest")
    candidates = build_candidates(
        segments,
        min_duration=min_duration,
        max_duration=max_duration,
        matched_speakers=matched_speakers,
        featured_guest=featured_guest,
    )
    ranked = dedupe_candidates(candidates)
    return {
        "episode_overview": overview,
        "candidate_count": len(ranked),
        "top_candidates": ranked[:top_k],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a transcript and rank candidate short-form clips.")
    parser.add_argument("transcript", help="Path to transcript text or SRT-like file")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--top-k", type=int, default=5, help="Number of clips to return")
    parser.add_argument("--min-duration", type=float, default=18.0, help="Minimum clip duration in seconds")
    parser.add_argument("--max-duration", type=float, default=60.0, help="Maximum clip duration in seconds")
    args = parser.parse_args()

    result = analyze_transcript(
        Path(args.transcript),
        top_k=args.top_k,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()