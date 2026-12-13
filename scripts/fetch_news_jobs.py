"""Fetch English-only official government news and job notices.

Verified official sources only (.gov.in / .nic.in):
- News: PIB English Press Releases RSS
- Jobs (Central): UPSC Active Examinations
- Jobs (UP): UPPSC Notifications, UPSSSC Live Advertisements

Usage:
    python scripts/fetch_news_jobs.py
"""
from __future__ import annotations

import html
import logging
import re
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from sqlalchemy import delete, select

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal  # noqa: E402
from app.models.news_jobs import JobItem, NewsItem  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logger = logging.getLogger("fetch_news_jobs")

REQUEST_TIMEOUT = 15
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

PIB_ENGLISH_RSS_URL = "https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3&reg=3"
UPSC_ACTIVE_EXAMS_URL = "https://www.upsc.gov.in/active-examinations/"
UPPSC_NOTIFICATIONS_URL = "https://uppsc.up.nic.in/CandidatePages/Notifications.aspx"
UPSSSC_NOTIFICATIONS_URL = "https://upsssc.gov.in/AllNotifications.aspx"
UPSSSC_LIVE_ADVT_API = "https://upsssc.gov.in/Default.aspx/GetLiveAdvertisements"

IST_OFFSET = timezone(timedelta(hours=5, minutes=30))

NEWS_CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Farmers",
        (
            "farmer",
            "farmers",
            "kisan",
            "agriculture",
            "agricultural",
            "crop",
            "kharif",
            "rabi",
            "irrigation",
            "msp",
            "fertilizer",
            "fertiliser",
            "horticulture",
            "dairy",
            "fisheries",
            "animal husbandry",
        ),
    ),
    (
        "Health",
        (
            "health",
            "medical",
            "hospital",
            "ayushman",
            "pmjay",
            "doctor",
            "vaccine",
            "vaccination",
            "disease",
            "aiims",
            "nutrition",
            "maternal",
            "pharma",
            "medicine",
            "clinic",
            "tuberculosis",
        ),
    ),
    (
        "Housing",
        (
            "housing",
            "awas",
            "pmay",
            "shelter",
            "slum",
            "affordable house",
            "pucca house",
            "ujjwala",
            "lpg",
        ),
    ),
    (
        "Pension",
        (
            "pension",
            "atal pension",
            "old age",
            "senior citizen",
            "epfo",
            "provident fund",
            "retiree",
            "superannuation",
        ),
    ),
    (
        "Education",
        (
            "education",
            "school",
            "university",
            "scholarship",
            "student",
            "students",
            "ugc",
            "ncert",
            "aicte",
            "iit",
            "fellowship",
            "literacy",
            "skill india",
            "exam",
        ),
    ),
    (
        "Employment",
        (
            "employment",
            "job",
            "jobs",
            "recruitment",
            "rozgar",
            "mgnrega",
            "wage",
            "labour",
            "labor",
            "worker",
            "svanidhi",
            "msme",
            "startup",
            "apprenticeship",
            "vacancy",
            "livelihood",
            "self-employment",
        ),
    ),
]

JOB_CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Police",
        (
            "police",
            "cisf",
            "crpf",
            "bsf",
            "ssb",
            "itbp",
            "constable",
            "sub-inspector",
            "sub inspector",
            "defence",
            "cds",
            "nda",
            "naval",
            "army",
            "air force",
            "jail warder",
            "fireman",
        ),
    ),
    (
        "Teaching",
        (
            "teacher",
            "teaching",
            "lecturer",
            "professor",
            "assistant professor",
            "tgt",
            "pgt",
            "prt",
            "tet",
            "ctet",
            "uptet",
            "principal",
            "faculty",
        ),
    ),
    (
        "Technical",
        (
            "engineer",
            "engineering",
            "technical",
            "technician",
            "junior engineer",
            "assistant engineer",
            "programmer",
            "computer",
            "scientific",
            "geo-scientist",
            "scientist",
            "medical officer",
            "pharmacist",
            "nurse",
            "draftsman",
            "surveyor",
        ),
    ),
    (
        "Clerk",
        (
            "clerk",
            "clerical",
            "stenographer",
            "stenographers",
            "typist",
            "junior assistant",
            "lekhpal",
            "vdo",
            "data entry",
            "ldce",
            "section officer",
            "section officers",
            "assistant",
        ),
    ),
]


def is_english_text(text: str | None) -> bool:
    """Return True only if text is primarily English ASCII without Indic/non-Latin scripts."""
    if not text or not text.strip():
        return False
    # Reject Devanagari and other Indic Unicode blocks
    if re.search(r"[\u0900-\u0DFF]", text):
        return False
    ascii_letters = len(re.findall(r"[A-Za-z]", text))
    return ascii_letters >= 3


def clean_text(raw: str | None) -> str:
    """Unescape HTML entities, strip HTML tags, and normalize whitespace."""
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def classify_news(title: str, summary: str | None = None) -> str:
    haystack = f"{title} {summary or ''}".lower()
    for category, keywords in NEWS_CATEGORY_RULES:
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", haystack):
                return category
    return "Other"


def classify_job(title: str) -> str:
    haystack = title.lower()
    for category, keywords in JOB_CATEGORY_RULES:
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", haystack):
                return category
    return "Other"


def parse_date_flexible(raw: str | None) -> date | None:
    """Parse common Indian government date strings into a date object."""
    if not raw:
        return None
    cleaned = re.sub(r",.*$", "", raw.strip())
    cleaned = re.sub(r"\s+", " ", cleaned)
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def parse_pib_posted_on(html_text: str) -> tuple[datetime | None, str | None]:
    """Extract Posted On datetime and first summary paragraph from PIB press release HTML."""
    body_text = re.sub(r"<script[^>]*>.*?</script>", " ", html_text, flags=re.S | re.I)
    body_text = re.sub(r"<style[^>]*>.*?</style>", " ", body_text, flags=re.S | re.I)
    body_text = re.sub(r"<[^>]+>", "\n", body_text)
    lines = [clean_text(line) for line in body_text.splitlines()]
    lines = [line for line in lines if line]

    published_at: datetime | None = None
    summary: str | None = None

    for idx, line in enumerate(lines):
        if "Posted On:" in line:
            date_candidate = line.replace("Posted On:", "").strip()
            if not date_candidate and idx + 1 < len(lines):
                date_candidate = lines[idx + 1]
            # Example: "13 DEC 2026 12:07PM by PIB Delhi"
            m = re.search(r"(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})(?:\s+(\d{1,2}:\d{2}\s*[AP]M))?", date_candidate, re.I)
            if m:
                date_part = m.group(1)
                time_part = (m.group(2) or "").replace(" ", "").upper()
                try:
                    if time_part:
                        dt = datetime.strptime(f"{date_part} {time_part}", "%d %b %Y %I:%M%p")
                    else:
                        dt = datetime.strptime(date_part, "%d %b %Y")
                    published_at = dt.replace(tzinfo=IST_OFFSET).astimezone(UTC)
                except ValueError:
                    pass

            # Look ahead for first substantive English paragraph
            for candidate in lines[idx + 1 : idx + 10]:
                if (
                    len(candidate) >= 40
                    and "by PIB" not in candidate
                    and not candidate.startswith("****")
                    and not candidate.startswith("(Release ID:")
                    and not candidate.startswith("Visitor Counter")
                    and is_english_text(candidate)
                ):
                    summary = candidate[:360]
                    if len(candidate) > 360:
                        summary = summary.rsplit(" ", 1)[0] + "..."
                    break
            break

    return published_at, summary


def fetch_pib_news(session: requests.Session) -> list[dict[str, Any]]:
    """Fetch English PIB press releases from verified RSS + release pages."""
    resp = session.get(PIB_ENGLISH_RSS_URL, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    root = ET.fromstring(resp.content)
    rss_items = root.findall(".//item")
    cutoff = datetime.now(UTC) - timedelta(days=60)
    results: list[dict[str, Any]] = []

    for it in rss_items:
        raw_title = clean_text(it.findtext("title"))
        raw_link = (it.findtext("link") or "").strip()
        if not raw_title or not raw_link:
            continue
        if not is_english_text(raw_title):
            continue

        # Pin English query parameters so clicking Official Source opens English page
        parsed = urlparse(raw_link)
        qs = parse_qs(parsed.query)
        prid = qs.get("PRID", [None])[0]
        if prid:
            canonical_url = f"https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID={prid}&reg=3&lang=1"
        else:
            canonical_url = raw_link.replace("http://", "https://")

        published_at: datetime | None = None
        pub_date_str = (it.findtext("pubDate") or "").strip()
        if pub_date_str:
            try:
                published_at = parsedate_to_datetime(pub_date_str)
                if published_at.tzinfo is None:
                    published_at = published_at.replace(tzinfo=UTC)
            except Exception:
                published_at = None

        summary: str | None = None
        try:
            pr_resp = session.get(canonical_url, timeout=REQUEST_TIMEOUT)
            if pr_resp.status_code == 200:
                pr_dt, pr_summary = parse_pib_posted_on(pr_resp.text)
                if pr_dt is not None:
                    published_at = pr_dt
                if pr_summary is not None:
                    summary = pr_summary
        except Exception as exc:
            logger.warning("PIB detail fetch skipped for PRID=%s: %s", prid, exc)

        if not summary:
            rss_desc = clean_text(it.findtext("description"))
            if rss_desc and is_english_text(rss_desc):
                summary = rss_desc[:360]

        if published_at is not None and published_at < cutoff:
            continue

        results.append(
            {
                "title": raw_title,
                "summary": summary,
                "source_name": "Press Information Bureau (PIB)",
                "source_url": canonical_url,
                "published_at": published_at,
                "category": classify_news(raw_title, summary),
            }
        )

    return results


def fetch_upsc_jobs(session: requests.Session) -> list[dict[str, Any]]:
    """Fetch active UPSC examination notices from official SSR pages."""
    resp = session.get(UPSC_ACTIVE_EXAMS_URL, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    slugs = sorted(set(re.findall(r'href="(/active-examinations/[a-z0-9-]+/?)"', resp.text)))
    results: list[dict[str, Any]] = []

    for slug in slugs:
        exam_url = urljoin("https://www.upsc.gov.in", slug)
        try:
            er = session.get(exam_url, timeout=REQUEST_TIMEOUT)
            if er.status_code != 200:
                continue
        except Exception as exc:
            logger.warning("UPSC detail fetch failed (%s): %s", exam_url, exc)
            continue

        title_match = re.search(r"<h[12][^>]*>(.*?)</h[12]>", er.text, re.I | re.S)
        title = clean_text(title_match.group(1)) if title_match else ""
        if not is_english_text(title):
            continue

        ex_txt = re.sub(r"<script[^>]*>.*?</script>", " ", er.text, flags=re.S | re.I)
        ex_txt = re.sub(r"<style[^>]*>.*?</style>", " ", ex_txt, flags=re.S | re.I)
        ex_txt = re.sub(r"<[^>]+>", "\n", ex_txt)
        lines = [clean_text(line) for line in ex_txt.splitlines()]
        lines = [line for line in lines if line]

        notif_raw = next(
            (lines[i + 1] for i, line in enumerate(lines) if line == "Date of Notification" and i + 1 < len(lines)),
            None,
        )
        last_raw = next(
            (
                lines[i + 1]
                for i, line in enumerate(lines)
                if "Last date for submission" in line and i + 1 < len(lines)
            ),
            None,
        )

        apply_match = re.search(
            r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>\s*Apply Online', er.text, re.I | re.S
        )
        apply_url = apply_match.group(1).strip() if apply_match else "https://upsconline.nic.in"
        if not (apply_url.startswith("https://") and (".gov.in" in apply_url or ".nic.in" in apply_url)):
            apply_url = "https://upsconline.nic.in"

        results.append(
            {
                "title": title,
                "organisation": "Union Public Service Commission (UPSC)",
                "source_url": exam_url,
                "apply_url": apply_url,
                "last_date": parse_date_flexible(last_raw),
                "posted_at": parse_date_flexible(notif_raw),
                "jurisdiction": "central",
                "category": classify_job(title),
            }
        )

    return results


def fetch_uppsc_jobs(session: requests.Session) -> list[dict[str, Any]]:
    """Fetch UPPSC recruitment notifications from CandidatePages/Notifications.aspx."""
    resp = session.get(UPPSC_NOTIFICATIONS_URL, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", resp.text, re.I | re.S)
    results: list[dict[str, Any]] = []

    for row in rows:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.I | re.S)
        if len(cells) < 6:
            continue

        exam_name = clean_text(cells[1])
        if not is_english_text(exam_name):
            continue

        advt_info = clean_text(cells[3])
        start_raw = clean_text(cells[4])
        last_raw = clean_text(cells[5])

        advt_date_match = re.search(r"(\d{2}/\d{2}/\d{4})", advt_info)
        posted_at = parse_date_flexible(advt_date_match.group(1) if advt_date_match else start_raw)
        last_date = parse_date_flexible(last_raw)

        advt_code = advt_info.split(",")[0].strip() if "," in advt_info else ""
        title = f"{exam_name} ({advt_code})" if advt_code else exam_name

        advt_link_match = re.search(
            r'href=["\']([^"\']*View_Advertisement\.aspx[^"\']*)["\']', row, re.I
        )
        if advt_link_match:
            source_url = urljoin(UPPSC_NOTIFICATIONS_URL, html.unescape(advt_link_match.group(1)))
        else:
            source_url = UPPSC_NOTIFICATIONS_URL

        results.append(
            {
                "title": title,
                "organisation": "Uttar Pradesh Public Service Commission (UPPSC)",
                "source_url": source_url,
                "apply_url": UPPSC_NOTIFICATIONS_URL,
                "last_date": last_date,
                "posted_at": posted_at,
                "jurisdiction": "UP",
                "category": classify_job(title),
            }
        )

    return results


def fetch_upsssc_jobs(session: requests.Session) -> list[dict[str, Any]]:
    """Fetch UPSSSC live advertisements using AllNotifications + GetLiveAdvertisements."""
    advt_url_map: dict[str, str] = {}
    html_resp = session.get(
        UPSSSC_NOTIFICATIONS_URL,
        headers={"Referer": "https://upsssc.gov.in/"},
        timeout=REQUEST_TIMEOUT,
    )
    if html_resp.status_code == 200 and "AllNotifications" in html_resp.url:
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html_resp.text, re.I | re.S)
        for row in rows:
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.I | re.S)
            if not cells:
                continue
            advt_no = clean_text(cells[0])
            m_link = re.search(
                r'(?:href|onclick)=["\']([^"\']*View_Advertisement\.aspx[^"\']*)["\']',
                row,
                re.I,
            )
            if advt_no and m_link:
                advt_url_map[advt_no] = urljoin("https://upsssc.gov.in/", html.unescape(m_link.group(1)))

    api_resp = session.post(
        UPSSSC_LIVE_ADVT_API,
        json={},
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://upsssc.gov.in/",
        },
        timeout=REQUEST_TIMEOUT,
    )
    api_resp.raise_for_status()
    payload = api_resp.json().get("d", {})
    rows_json = payload.get("data") or []

    results: list[dict[str, Any]] = []
    for item in rows_json:
        title = clean_text(item.get("exam_Name_Other") or item.get("name"))
        if not is_english_text(title):
            continue
        advt_no = clean_text(item.get("advertisement_number"))
        source_url = advt_url_map.get(advt_no, UPSSSC_NOTIFICATIONS_URL)
        results.append(
            {
                "title": title,
                "organisation": "Uttar Pradesh Subordinate Services Selection Commission (UPSSSC)",
                "source_url": source_url,
                "apply_url": UPSSSC_NOTIFICATIONS_URL,
                "last_date": parse_date_flexible(item.get("app_Reg_LastDate")),
                "posted_at": parse_date_flexible(item.get("advertisement_Date")),
                "jurisdiction": "UP",
                "category": classify_job(title),
            }
        )

    return results


def upsert_news(items: list[dict[str, Any]]) -> tuple[int, int]:
    """Upsert news items and prune news older than 60 days."""
    now = datetime.now(UTC)
    cutoff = now - timedelta(days=60)
    stored = 0
    skipped = 0

    with SessionLocal() as db:
        db.execute(delete(NewsItem).where(NewsItem.published_at.is_not(None), NewsItem.published_at < cutoff))

        for item in items:
            pub = item.get("published_at")
            if pub is not None and pub < cutoff:
                skipped += 1
                continue

            existing = db.execute(
                select(NewsItem).where(NewsItem.source_url == item["source_url"])
            ).scalar_one_or_none()
            if existing:
                existing.title = item["title"]
                existing.summary = item["summary"]
                existing.source_name = item["source_name"]
                existing.published_at = pub
                existing.category = item["category"]
                existing.fetched_at = now
            else:
                db.add(
                    NewsItem(
                        title=item["title"],
                        summary=item["summary"],
                        source_name=item["source_name"],
                        source_url=item["source_url"],
                        published_at=pub,
                        category=item["category"],
                        fetched_at=now,
                    )
                )
            stored += 1

        db.commit()

    return stored, skipped


def upsert_jobs(items: list[dict[str, Any]]) -> tuple[int, int]:
    """Upsert active jobs and prune items whose last_date has passed."""
    now = datetime.now(UTC)
    today = date.today()
    stored = 0
    skipped_expired = 0

    with SessionLocal() as db:
        db.execute(delete(JobItem).where(JobItem.last_date.is_not(None), JobItem.last_date < today))

        for item in items:
            last_dt: date | None = item.get("last_date")
            if last_dt is not None and last_dt < today:
                skipped_expired += 1
                continue

            existing = db.execute(
                select(JobItem).where(JobItem.source_url == item["source_url"])
            ).scalar_one_or_none()
            if existing:
                existing.title = item["title"]
                existing.organisation = item["organisation"]
                existing.apply_url = item["apply_url"]
                existing.last_date = last_dt
                existing.posted_at = item["posted_at"]
                existing.jurisdiction = item["jurisdiction"]
                existing.category = item["category"]
                existing.fetched_at = now
            else:
                db.add(
                    JobItem(
                        title=item["title"],
                        organisation=item["organisation"],
                        source_url=item["source_url"],
                        apply_url=item["apply_url"],
                        last_date=last_dt,
                        posted_at=item["posted_at"],
                        jurisdiction=item["jurisdiction"],
                        category=item["category"],
                        fetched_at=now,
                    )
                )
            stored += 1

        db.commit()

    return stored, skipped_expired


def main() -> int:
    session = requests.Session()
    session.headers.update(HEADERS)

    # 1. News: PIB English RSS
    try:
        pib_items = fetch_pib_news(session)
        stored_news, skipped_news = upsert_news(pib_items)
        logger.info("News [PIB English]: fetched=%d stored=%d skipped_old=%d", len(pib_items), stored_news, skipped_news)
    except Exception as exc:
        logger.error("News [PIB English] failed: %s", exc)

    # 2. Jobs: isolate each source so one failure never stops the others
    job_sources = [
        ("UPSC", fetch_upsc_jobs),
        ("UPPSC", fetch_uppsc_jobs),
        ("UPSSSC", fetch_upsssc_jobs),
    ]
    for source_label, fetcher in job_sources:
        try:
            fetched_jobs = fetcher(session)
            stored_jobs, skipped_expired = upsert_jobs(fetched_jobs)
            logger.info(
                "Jobs [%s]: fetched=%d active_stored=%d skipped_expired=%d",
                source_label,
                len(fetched_jobs),
                stored_jobs,
                skipped_expired,
            )
        except Exception as exc:
            logger.error("Jobs [%s] failed: %s", source_label, exc)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
