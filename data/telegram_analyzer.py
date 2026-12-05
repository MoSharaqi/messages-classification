#!/usr/bin/env python3
"""
Telegram Arabic channel export analyzer.

Uses only the Python standard library. It creates:
  - analysis_report.json: aggregate statistics and preliminary findings
  - messages_analysis.csv: one row per message with extracted indicators
  - reply_relationships.csv: reply edges and whether the target exists
  - review_candidates.csv: messages that deserve manual/context review

Expected message fields (as seen in the supplied sample):
message_id, sender, date, text, reply_to_message_id, message_type, links, media

Run:
    python telegram_analyzer.py path/to/export.json --out analysis_output

The script is deliberately heuristic. It does not decide religious rulings or
final topics; its subject/material labels are suggestions for human review.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


URL_RE = re.compile(r"https?://[^\s<>\]})\"']+", re.IGNORECASE)
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
TOKEN_RE = re.compile(r"[\u0621-\u064A\u0660-\u0669]{2,}")

# Small, editable starter vocabulary. Expand after examining the full corpus.
ARABIC_STOPWORDS = {
    "في", "من", "على", "إلى", "الى", "عن", "أن", "إن", "ان", "هو", "هي",
    "هذا", "هذه", "ذلك", "تلك", "ثم", "قد", "ما", "لا", "لم", "لن", "كان",
    "كانت", "يكون", "كل", "مع", "بين", "عند", "بعد", "قبل", "كما", "لكن",
    "وهو", "وهي", "وأن", "فإن", "إذا", "إذ", "أو", "بل", "حتى", "أي",
    "التي", "الذي", "الذين", "اللذين", "منهم", "عليهم", "إليهم", "به",
    "بها", "له", "لها", "وقد", "فقد", "إنه", "أنه", "قال", "يقول",
    "تعالى", "الله", "سبحانه", "رحمه", "رحمهالله", "رضي", "عنه", "ﷺ",
}

SUBJECT_KEYWORDS = {
    "القرآن والتفسير": ["القرآن", "سورة", "آية", "آيات", "تفسير", "التدبر"],
    "الحديث وعلومه": ["حديث", "الحديث", "السنة", "السُّنة", "أثر", "آثار", "رواية", "إسناد"],
    "العقيدة والإيمان": ["التوحيد", "الإيمان", "العقيدة", "الله", "الرب", "القدر"],
    "الفقه والعبادات": ["فقه", "صلاة", "صيام", "زكاة", "حج", "عبادة", "طهارة"],
    "السلوك والتزكية": ["القلب", "الإخلاص", "التوبة", "الصبر", "الخشوع", "التقوى", "الأخلاق"],
    "طلب العلم": ["العلم", "طالب", "العلوم", "التعلم", "التعليم", "الدراسة", "التأصيل"],
    "الدعوة والمنهج": ["الدعوة", "الداعي", "الدعاة", "النصيحة", "المنهج", "الدعاة"],
    "السيرة والتاريخ": ["السيرة", "النبي", "الصحابة", "الصحابي", "غزوة", "التاريخ"],
}

MATERIAL_KEYWORDS = {
    "تذكير/موعظة": ["تذكير", "موعظة", "تذكرة", "اللهم", "اتقوا", "اعلم"],
    "نصيحة/توجيه": ["نصيحة", "انصح", "ينبغي", "احذر", "لا تدخل", "عليك أن"],
    "برنامج/فهرس علمي": ["برنامج", "فهرس", "مخيم", "المجلس", "المواد العلمية", "جدول"],
    "ذكر كتاب/قراءة كتاب": ["كتاب", "قراءة كتاب", "دراسة كتاب", "المجلد", "صفحة", "صحيح البخاري"],
    "إعلان/موعد": ["موعدنا", "سيكون البث", "يبدأ", "غدا", "مساء", "بعد دقائق"],
}


def load_messages(path: str | Path) -> list[dict[str, Any]]:
    """Load either a JSON list or a Telegram-style object containing messages."""
    with Path(path).open("r", encoding="utf-8-sig") as f:
        data = json.load(f)

    if isinstance(data, list):
        messages = data
    elif isinstance(data, dict):
        messages = data.get("messages")
        if messages is None:
            # Some exports wrap the actual list under a data key.
            nested = data.get("data")
            messages = nested.get("messages") if isinstance(nested, dict) else nested
    else:
        messages = None

    if not isinstance(messages, list):
        raise ValueError("JSON must be a list of messages or an object containing a 'messages' list.")

    return [m for m in messages if isinstance(m, dict)]


def as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def clean_text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def extract_urls(message: dict[str, Any]) -> list[str]:
    """Combine explicit links and URLs embedded in message text."""
    found = []
    for link in as_list(message.get("links")):
        if isinstance(link, dict):
            url = link.get("url")
            if isinstance(url, str) and url not in ("", "#"):
                found.append(url.strip())
    found.extend(URL_RE.findall(clean_text(message.get("text"))))
    # Preserve order while removing duplicates.
    return list(dict.fromkeys(found))


def url_kind(url: str) -> str:
    u = url.lower()
    if "youtube.com" in u or "youtu.be" in u:
        return "YouTube"
    if "t.me/" in u or "telegram.me/" in u:
        return "Telegram"
    return "Other"


def media_types(message: dict[str, Any]) -> list[str]:
    result = []
    for item in as_list(message.get("media")):
        if isinstance(item, dict):
            result.append(str(item.get("type") or "unknown"))
        else:
            result.append("unknown")
    return result


def tokenize_arabic(text: str) -> list[str]:
    # Remove Arabic diacritics and tatweel before tokenization.
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    return [t for t in TOKEN_RE.findall(text) if t not in ARABIC_STOPWORDS]


def keyword_matches(text: str, vocabulary: dict[str, list[str]]) -> list[str]:
    normalized = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    return [
        label for label, words in vocabulary.items()
        if any(word in normalized for word in words)
    ]


def classify_material_heuristically(message: dict[str, Any], urls: list[str]) -> list[str]:
    text = clean_text(message.get("text"))
    labels = keyword_matches(text, MATERIAL_KEYWORDS)

    if any(url_kind(u) == "YouTube" for u in urls):
        labels.append("رابط YouTube")
    if not text and as_list(message.get("media")):
        labels.append("وسيط بلا نص")
    if text and not labels and len(text) > 500:
        labels.append("نص مطوّل")
    if text and not labels:
        labels.append("محتوى نصي")
    if not labels:
        labels.append("غير محدد")

    return list(dict.fromkeys(labels))


def classify_subjects_heuristically(text: str) -> list[str]:
    if not text:
        return []
    return keyword_matches(text, SUBJECT_KEYWORDS)


def build_message_rows(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for m in messages:
        text = clean_text(m.get("text"))
        urls = extract_urls(m)
        media = as_list(m.get("media"))
        rows.append({
            "message_id": m.get("message_id"),
            "date": m.get("date"),
            "sender": m.get("sender"),
            "message_type": m.get("message_type"),
            "has_text": bool(text),
            "text_length": len(text),
            "reply_to_message_id": m.get("reply_to_message_id"),
            "link_count": len(urls),
            "urls": urls,
            "url_kinds": sorted(set(url_kind(u) for u in urls)),
            "media_count": len(media),
            "media_types": media_types(m),
            "material_suggestions": classify_material_heuristically(m, urls),
            "subject_suggestions": classify_subjects_heuristically(text),
            "text": text,
        })
    return rows


def count_values(values: Iterable[str]) -> dict[str, int]:
    return dict(Counter(values).most_common())


def find_repeated_themes(messages: list[dict[str, Any]], top_n: int = 40) -> dict[str, Any]:
    """Return frequent Arabic terms and message-level term frequencies."""
    token_counts = Counter()
    message_counts = Counter()
    for m in messages:
        terms = set(tokenize_arabic(clean_text(m.get("text"))))
        token_counts.update(tokenize_arabic(clean_text(m.get("text"))))
        message_counts.update(terms)

    return {
        "frequent_terms": [
            {"term": term, "occurrences": count, "messages": message_counts[term]}
            for term, count in token_counts.most_common(top_n)
        ],
        "note": "Keyword frequencies are exploratory only; they do not establish a topic taxonomy.",
    }


def analyze_replies(messages: list[dict[str, Any]]) -> dict[str, Any]:
    ids = {str(m.get("message_id")) for m in messages if m.get("message_id") is not None}
    edges = []
    replied_to_counts = Counter()
    missing_targets = []
    for m in messages:
        target = m.get("reply_to_message_id")
        if target is None:
            continue
        target_s = str(target)
        source = m.get("message_id")
        exists = target_s in ids
        edges.append({
            "message_id": source,
            "reply_to_message_id": target,
            "target_in_export": exists,
        })
        replied_to_counts[target_s] += 1
        if not exists:
            missing_targets.append({"message_id": source, "missing_target_id": target})

    return {
        "reply_count": len(edges),
        "messages_replied_to": len(replied_to_counts),
        "reply_targets_missing_from_export": len(missing_targets),
        "most_replied_to_message_ids": [
            {"message_id": mid, "reply_count": n}
            for mid, n in replied_to_counts.most_common(20)
        ],
        "edges": edges,
        "missing_targets": missing_targets,
    }


def identify_review_candidates(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flag cases that may need a human to inspect media or surrounding context."""
    ids = {str(m.get("message_id")) for m in messages if m.get("message_id") is not None}
    candidates = []
    for m in messages:
        text = clean_text(m.get("text"))
        reasons = []
        if not text:
            reasons.append("no_text")
        if m.get("reply_to_message_id") is not None:
            reasons.append("is_reply_context_may_be_needed")
        if len(text) < 35 and (as_list(m.get("links")) or as_list(m.get("media"))):
            reasons.append("short_text_with_link_or_media")
        target = m.get("reply_to_message_id")
        if target is not None and str(target) not in ids:
            reasons.append("reply_target_not_in_this_export")
        if reasons:
            candidates.append({
                "message_id": m.get("message_id"),
                "date": m.get("date"),
                "reply_to_message_id": target,
                "reasons": reasons,
                "text_preview": text[:300],
            })
    return candidates


def detect_book_candidates(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    patterns = [
        "كتاب", "الكتاب", "مؤلف", "المجلد", "شرح", "قراءة كتاب",
        "دراسة كتاب", "صحيح البخاري", "تفسير الطبري",
    ]
    results = []
    for m in messages:
        text = clean_text(m.get("text"))
        matched = [p for p in patterns if p in text]
        if matched:
            results.append({
                "message_id": m.get("message_id"),
                "date": m.get("date"),
                "matched_terms": matched,
                "text_preview": text[:500],
            })
    return results


def detect_youtube_candidates(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    for m in messages:
        urls = [u for u in extract_urls(m) if url_kind(u) == "YouTube"]
        if urls:
            results.append({
                "message_id": m.get("message_id"),
                "date": m.get("date"),
                "urls": urls,
                "text": clean_text(m.get("text")),
            })
    return results


def build_report(messages: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows = build_message_rows(messages)
    replies = analyze_replies(messages)

    all_urls = [u for m in messages for u in extract_urls(m)]
    all_media_types = [t for m in messages for t in media_types(m)]
    material_counts = Counter(
        label for row in rows for label in row["material_suggestions"]
    )
    subject_counts = Counter(
        label for row in rows for label in row["subject_suggestions"]
    )

    report = {
        "scope": {
            "message_count": len(messages),
            "note": "This report describes only the supplied file. If it is a sample, do not treat these totals as full-channel totals.",
        },
        "message_statistics": {
            "with_text": sum(bool(clean_text(m.get("text"))) for m in messages),
            "without_text": sum(not bool(clean_text(m.get("text"))) for m in messages),
            "total_text_characters": sum(len(clean_text(m.get("text"))) for m in messages),
            "average_text_characters": round(
                sum(len(clean_text(m.get("text"))) for m in messages) / len(messages), 2
            ) if messages else 0,
        },
        "links": {
            "total_extracted_urls_including_duplicates_across_messages": len(all_urls),
            "unique_urls": len(set(all_urls)),
            "by_kind": count_values(url_kind(u) for u in all_urls),
        },
        "media": {
            "total_media_items": len(all_media_types),
            "by_type": count_values(all_media_types),
            "messages_with_media": sum(bool(as_list(m.get("media"))) for m in messages),
        },
        "reply_relationships": {k: v for k, v in replies.items() if k not in {"edges", "missing_targets"}},
        "preliminary_material_types": dict(material_counts.most_common()),
        "preliminary_religious_subjects": dict(subject_counts.most_common()),
        "repeated_themes": find_repeated_themes(messages),
        "messages_requiring_context_or_review": identify_review_candidates(messages),
        "potential_book_recommendations_or_mentions": detect_book_candidates(messages),
        "potential_youtube_recommendations_or_links": detect_youtube_candidates(messages),
        "methodology_warnings": [
            "Material types and subjects are keyword-based suggestions, not final classifications.",
            "A book mention is not necessarily a book recommendation.",
            "A YouTube URL is not necessarily a recommendation; inspect its message context.",
            "Messages with missing text may contain useful media; inspect the referenced files.",
            "Reply targets outside this file may exist in the complete Telegram export.",
        ],
    }
    return report, rows


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            output = dict(row)
            for key, value in output.items():
                if isinstance(value, (list, dict)):
                    output[key] = json.dumps(value, ensure_ascii=False)
            writer.writerow(output)


def analyze_file(input_path: str | Path, output_dir: str | Path = "analysis_output") -> dict[str, Any]:
    """Main reusable function: analyze one export and write all report files."""
    messages = load_messages(input_path)
    report, rows = build_report(messages)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    (out / "analysis_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_csv(
        out / "messages_analysis.csv",
        rows,
        ["message_id", "date", "sender", "message_type", "has_text", "text_length",
         "reply_to_message_id", "link_count", "urls", "url_kinds", "media_count",
         "media_types", "material_suggestions", "subject_suggestions", "text"],
    )
    write_csv(
        out / "reply_relationships.csv",
        analyze_replies(messages)["edges"],
        ["message_id", "reply_to_message_id", "target_in_export"],
    )
    write_csv(
        out / "review_candidates.csv",
        report["messages_requiring_context_or_review"],
        ["message_id", "date", "reply_to_message_id", "reasons", "text_preview"],
    )
    write_csv(
        out / "book_candidates.csv",
        report["potential_book_recommendations_or_mentions"],
        ["message_id", "date", "matched_terms", "text_preview"],
    )
    write_csv(
        out / "youtube_candidates.csv",
        report["potential_youtube_recommendations_or_links"],
        ["message_id", "date", "urls", "text"],
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze an Arabic Telegram JSON export.")
    parser.add_argument(
        "input", nargs="?",
        default="/Users/mo7ammedsharaki/programming/HUSSIEN/data/messages2.json",
        help="Path to Telegram JSON export",
    )
    parser.add_argument("--out", default="analysis_output", help="Output directory")
    args = parser.parse_args()

    report = analyze_file(args.input, args.out)
    stats = report["message_statistics"]
    print(f"Analyzed {report['scope']['message_count']} messages.")
    print(f"With text: {stats['with_text']} | Without text: {stats['without_text']}")
    print(f"Report files saved in: {Path(args.out).resolve()}")


if __name__ == "__main__":
    main()
