# Official News & Jobs Sources Verification Report

**Verified on:** 2026-12-13  
**Policy:** Official `.gov.in` / `.nic.in` sources only, English-only items, polite User-Agent with 15s timeout, no paid APIs or LLMs.

---

## 1. News Source

| Source | URL Tested | Reachable | RSS Available | Parseable | `robots.txt` | Status | Notes |
|---|---|---|---|---|---|---|---|
| **PIB Press Releases (English)** | `https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3` | Redirects (302) | Yes | No (redirects to Hindi `Lang=2&reg=48`) | Custom 404 HTML page (200, no `Disallow`) | **Redirect issue** | Without `&reg=3` and standard browser User-Agent, Akamai/PIB returns 403 or redirects to Hindi (`Lang=2`). |
| **PIB Press Releases (English, pinned region)** | `https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3&reg=3` | Yes (200) | Yes (RSS 2.0 XML) | Yes (20 English items) | Custom 404 HTML page (200, no `Disallow`) | **USED** | Verified from `ViewRss.aspx?reg=3&lang=1`. Returns valid English titles & `PressReleaseIframePage.aspx?PRID=...` links. Fetching individual PR pages with `&reg=3&lang=1` provides exact `Posted On` timestamp and first-paragraph summary. |

---

## 2. Jobs Sources

| Source | URL Tested | Reachable | RSS Available | Notice Page Parseable | `robots.txt` | Status | Notes |
|---|---|---|---|---|---|---|---|
| **UPPSC** (`uppsc.up.nic.in`) | `https://uppsc.up.nic.in/CandidatePages/Notifications.aspx` | Yes (200) | No | Yes (HTML `<table>`) | HTTP 404 (no restrictions) | **USED (UP)** | Clean server-rendered HTML table with Examination Name, Advt. Number & Date, Start Date, Last Date, and `OuterPages/View_Advertisement.aspx?ID=...&flag=E` link. |
| **UPSC** (`upsc.gov.in`) | `https://www.upsc.gov.in/active-examinations/` | Yes (200, std UA) | Yes (`/rss-feed/`) | Yes (Next.js SSR HTML) | HTTP 200 404 page (no `Disallow`) | **USED (Central)** | `/rss-feed/` only contains generic titles (`Union Public Service Commission`) with PDF links; `/active-examinations/` and each linked exam detail page return clean SSR HTML with exam title, Notification Date, Last Date for submission, and `https://upsconline.nic.in` apply URL. Requires standard `Mozilla/5.0` User-Agent (non-browser bot UAs receive Akamai 403). |
| **UPSSSC** (`upsssc.gov.in`) | `https://upsssc.gov.in/AllNotifications.aspx` & `Default.aspx/GetLiveAdvertisements` | Yes (200, w/ `Referer`) | No | Yes (HTML table + JSON) | HTTP 404 (no restrictions) | **USED (UP)** | `AllNotifications.aspx` requires `Referer: https://upsssc.gov.in/` (otherwise redirects to `Default.aspx`), and `Default.aspx/GetLiveAdvertisements` returns live advertisement JSON with full English titles, dates, and `OuterPages/View_Advertisement.aspx?ID=...&flag=E` links. Items whose `last_date` has passed are hidden from `/api/jobs`. |
| **SSC** (`ssc.gov.in`) | `https://ssc.gov.in/` | Yes (200) | No | No (Angular SPA) | HTTP 404 (no restrictions) | **SKIPPED** | Client-rendered Angular SPA (`<app-root>`) with zero SSR notice content. Its internal notice API (`/api/general-website/portal/notice-boards`) rejects direct requests with HTTP `203 Invalid attributes in request`. Skipped per rules. |

---

## 3. Hourly Automation (Windows Task Scheduler)

Run this one-line command in an elevated Command Prompt / PowerShell to schedule hourly refreshes of `scripts/fetch_news_jobs.py`:

```bat
schtasks /Create /SC HOURLY /MO 1 /TN "YojanaSaathi_FetchNewsJobs" /TR "\"C:\Users\SAKSHAM\AppData\Local\Programs\Python\Python311\python.exe\" \"D:\yojana saathi\scripts\fetch_news_jobs.py\"" /F
```
