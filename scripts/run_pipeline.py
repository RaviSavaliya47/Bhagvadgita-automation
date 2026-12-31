#!/usr/bin/env python3
"""
End-to-End Bhagavad Gita Shorts Automation Pipeline:
  1. Picks the next sequential shloka from data/state.json (1.1 -> 18.78)
  2. Generates the high-retention 1080x1920 Short MP4
  3. Builds SEO-optimized YouTube Shorts title, description & tags
  4. Uploads to YouTube via Data API v3 (unless --dry-run)
  5. Advances state.json & logs the uploaded video ID
"""

import argparse
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from generate_short import build_video, get_shloka, load_dataset, load_state, save_state
from seo_metadata import PRIORITY_ORDERS_PAIRS, build_metadata
from youtube_uploader import upload_short

ROOT_DIR = Path(__file__).resolve().parent.parent
UPLOAD_LOG = ROOT_DIR / "data" / "upload_log.json"


def append_log(entry: dict) -> None:
    logs = []
    if UPLOAD_LOG.exists():
        logs = json.loads(UPLOAD_LOG.read_text(encoding="utf-8"))
    logs.append(entry)
    UPLOAD_LOG.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")


def extract_thumbnail(video_path: Path) -> Path:
    """Extract a high-quality JPEG thumbnail frame from the generated Short."""
    thumb_path = video_path.with_suffix(".jpg")
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", "2.5", "-i", str(video_path),
            "-vframes", "1", "-q:v", "2", str(thumb_path),
        ],
        check=True,
        capture_output=True,
    )
    return thumb_path


def next_peak_ist_iso() -> str:
    """Return the next 08:00 IST or 20:00 IST slot (>= 15 min from now) as UTC ISO8601."""
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    candidates = []
    for day_off in (0, 1, 2):
        d = (now_ist + timedelta(days=day_off)).date()
        for hr, mn in ((8, 0), (20, 0)):
            dt = datetime(d.year, d.month, d.day, hr, mn, tzinfo=ist)
            if dt >= now_ist + timedelta(minutes=15):
                candidates.append(dt)
    return min(candidates).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pick_next_shloka(order_override: int | None) -> dict:
    """Pick priority curated shloka first if uncompleted, else sequential state.json order."""
    if order_override is not None:
        return get_shloka(order=order_override)
    state = load_state()
    completed = set(state.get("completed_orders", []))
    dataset = load_dataset()
    by_cv = {(item["chapter"], item["verse"]): item for item in dataset}
    for ch, vs in PRIORITY_ORDERS_PAIRS:
        item = by_cv.get((ch, vs))
        if item and item["order"] not in completed:
            return item
    return get_shloka()


def main():
    parser = argparse.ArgumentParser(description="Run sequential Bhagavad Gita Short generation & upload.")
    parser.add_argument("--order", type=int, default=None, help="Override sequential order (1..701)")
    parser.add_argument("--privacy", type=str, default="public", choices=["public", "unlisted", "private"])
    parser.add_argument("--voice", type=str, default="hi-IN-MadhurNeural")
    parser.add_argument("--schedule-peak", action="store_true", help="Schedule publishAt for next 7:30 AM / 7:30 PM IST")
    parser.add_argument("--dry-run", action="store_true", help="Generate video & SEO metadata without uploading")
    args = parser.parse_args()

    shloka = pick_next_shloka(args.order)
    print(f"Processing [{shloka['order']}/701] Chapter {shloka['chapter']}, Verse {shloka['verse']}...")

    video_path = build_video(shloka, voice=args.voice)
    thumb_path = video_path.with_suffix(".jpg")
    if not thumb_path.exists():
        thumb_path = extract_thumbnail(video_path)
    metadata = build_metadata(shloka)
    publish_at = next_peak_ist_iso() if args.schedule_peak else None

    print(f"Video ready: {video_path}")
    print(f"9:16 Thumbnail ready: {thumb_path}")
    print(f"SEO Title [Variant {metadata['ab_variant']}]: {metadata['title']}")
    if publish_at:
        print(f"Scheduled publishAt (UTC): {publish_at}")

    if args.dry_run:
        print("\n[DRY RUN] Skipping YouTube upload and state advance.")
        print("Description preview:\n" + metadata["description"])
        return

    video_id = upload_short(
        video_path,
        metadata,
        privacy_status=args.privacy,
        thumb_path=thumb_path,
        chapter=shloka["chapter"],
        publish_at=publish_at,
        engagement_comment="जय श्री कृष्ण 🙏 इस श्लोक से आपने आज क्या सीखा? कमेंट में जरूर लिखें!",
    )

    state = load_state()
    completed = state.get("completed_orders", [])
    if shloka["order"] not in completed:
        completed.append(shloka["order"])
    state["completed_orders"] = completed
    if shloka["order"] == state.get("next_order", 1):
        state["next_order"] = shloka["order"] + 1
    save_state(state)

    append_log({
        "order": shloka["order"],
        "chapter": shloka["chapter"],
        "verse": shloka["verse"],
        "video_id": video_id,
        "url": f"https://youtube.com/shorts/{video_id}",
        "title": metadata["title"],
        "ab_variant": metadata["ab_variant"],
        "scheduled_publish_at": publish_at,
        "uploaded_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(f"Pipeline complete! Next sequential order: {state['next_order']}")


if __name__ == "__main__":
    main()
