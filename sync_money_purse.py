#!/usr/bin/env python3
"""
Money Purse Full-Channel Daily Auto-Sync Script
-----------------------------------------------
Polls Money Purse's public YouTube RSS feed (no YouTube API key needed),
fetches transcripts for newly uploaded videos, extracts structured rules
and NSE/BSE stock shifts using the Gemini API, and writes them to
data/pending_proposals.json and data/recent_uploads.json for your website.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import feedparser
from google import genai
from google.genai import types
from youtube_transcript_api import YouTubeTranscriptApi

CHANNEL_ID = "UChBT5TlUeG68PKvJSg6MkqQ"  # Money Purse { మనీ పర్స్ }
RSS_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"

DATA_DIR = Path(__file__).parent / "data"
INGESTED_PATH = DATA_DIR / "ingested_videos.json"
PROPOSALS_PATH = DATA_DIR / "pending_proposals.json"
UPLOADS_PATH = DATA_DIR / "recent_uploads.json"

SYSTEM_PROMPT = """You are the Money Purse Full-Channel AI Knowledge Extractor.
Analyze the provided YouTube video title, description, and transcript from the Telugu finance channel
"Money Purse" (host: Sai Krishna Pathri, CFP).

Return ONLY a valid JSON object with these exact keys:
{
  "phase": "One of: Management & Governance | Financial Statements | Ratios & Red Flags | Valuation & DCF | Multibaggers & Shifts | Daily Money Show & Macro | Mutual Funds & Financial Planning | IPO & Know Your Company | Insurance, Tax & Real Estate | Investor Psychology & Scams",
  "tag": "Short 2-3 word badge, e.g. Daily Money Show, IPO RHP, Insurance, Mutual Funds, Stock Shift",
  "rules": "2-3 concise, actionable English sentences summarizing the core investing rule, red flag, or personal finance takeaway taught in this video.",
  "ruleTarget": "Optional quantitative override if the video explicitly tightens a threshold (one of: none | maxPledge:5 | minRoce:18 | maxDe:0.5 | undervalDiscount:15). Default to 'none'.",
  "stock_mentions": [
    {
      "ticker": "NSE ticker if mentioned (e.g. ITC, TCS, HDFCBANK), else company name",
      "shift_signal": "Brief 1-sentence catalyst, valuation shift, order win, or red flag mentioned"
    }
  ]
}
Never invent financial figures not present in the video text. Keep everything concise and grounded.
"""


def load_json(path: Path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fetch_transcript(video_id: str, max_chars: int = 18000) -> str:
    """Fetches Telugu or English transcript (manual or auto-generated)."""
    try:
        ytt = YouTubeTranscriptApi()
        transcript_list = ytt.list(video_id)
        for langs in (["te", "en"], ["en"], ["te"]):
            try:
                t = transcript_list.find_transcript(langs)
                segments = t.fetch()
                text = " ".join(
                    seg.text if hasattr(seg, "text") else seg.get("text", "")
                    for seg in segments
                )
                return text[:max_chars]
            except Exception:
                continue
        # Fallback: first available transcript
        first = next(iter(transcript_list))
        segments = first.fetch()
        text = " ".join(
            seg.text if hasattr(seg, "text") else seg.get("text", "")
            for seg in segments
        )
        return text[:max_chars]
    except Exception as exc:
        print(f"  [warn] Transcript unavailable for {video_id}: {exc}")
        return ""


def extract_with_gemini(client: genai.Client, title: str, description: str, transcript: str) -> dict:
    user_payload = (
        f"VIDEO TITLE: {title}\n\n"
        f"DESCRIPTION:\n{description[:2000]}\n\n"
        f"TRANSCRIPT EXCERPT:\n{transcript or '(Transcript not available yet; summarize strictly from title and description.)'}"
    )
    resp = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_payload,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    return json.loads(resp.text)


def main():
    parser = argparse.ArgumentParser(description="Daily Money Purse YouTube RSS -> Agent Rule Sync")
    parser.add_argument("--limit", type=int, default=5, help="Max new videos to process per run")
    parser.add_argument("--dry-run", action="store_true", help="Print findings without writing JSON files")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    print(f"Polling Money Purse RSS feed: {RSS_URL}")
    feed = feedparser.parse(RSS_URL)
    if not feed.entries:
        print("No entries returned from RSS feed.")
        return

    ingested = set(load_json(INGESTED_PATH, []))
    proposals = load_json(PROPOSALS_PATH, [])
    recent_uploads = load_json(UPLOADS_PATH, [])

    new_entries = []
    for entry in feed.entries:
        vid = getattr(entry, "yt_videoid", None)
        if not vid and "v=" in entry.link:
            vid = entry.link.split("v=")[-1].split("&")[0]
        if vid and vid not in ingested:
            new_entries.append((vid, entry))

    if not new_entries:
        print("Already up to date. No new Money Purse videos found.")
        return

    print(f"Found {len(new_entries)} new video(s). Processing up to {args.limit}...")
    processed_count = 0

    for vid, entry in new_entries[: args.limit]:
        title = entry.title
        url = entry.link
        published = getattr(entry, "published", datetime.now(timezone.utc).isoformat())
        description = getattr(entry, "summary", "")

        print(f"-> Processing [{vid}] {title}")
        transcript = fetch_transcript(vid)
        extracted = extract_with_gemini(client, title, description, transcript)

        proposal_obj = {
            "id": f"prop_{vid}",
            "videoId": vid,
            "publishedAt": published,
            "title": title,
            "url": url,
            "phase": extracted.get("phase", "Daily Money Show & Macro"),
            "ruleTarget": extracted.get("ruleTarget", "none"),
            "rules": extracted.get("rules", ""),
            "stockMentions": extracted.get("stock_mentions", []),
        }

        upload_obj = {
            "id": f"up_{vid}",
            "tag": extracted.get("tag", "Daily Money Show"),
            "title": title,
            "url": url,
            "publishedAt": published,
            "rule": extracted.get("rules", ""),
        }

        if args.dry_run:
            print(json.dumps(proposal_obj, ensure_ascii=False, indent=2))
        else:
            proposals.insert(0, proposal_obj)
            recent_uploads.insert(0, upload_obj)
            ingested.add(vid)
            processed_count += 1

    if not args.dry_run and processed_count > 0:
        save_json(INGESTED_PATH, sorted(ingested))
        save_json(PROPOSALS_PATH, proposals[:50])
        save_json(UPLOADS_PATH, recent_uploads[:20])
        print(f"Saved {processed_count} new video(s) to data/pending_proposals.json and data/recent_uploads.json.")


if __name__ == "__main__":
    main()
