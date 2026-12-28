# गीता सार हिंदी (`@GitaSaarHindi`) — Bhagavad Gita YouTube Shorts Automation

Automated pipeline that generates and uploads high-retention 9:16 YouTube Shorts for **all 701 shlokas of the Shrimad Bhagavad Gita** in continuous sequential order (`1.1` → `18.78`).

## High-Retention & Growth Features
1. **2-Second Visual Hook:** Opening saffron/gold hook pill (`अनमोल गीता उपदेश — पूरा ज़रूर सुनें`) prevents early swipes.
2. **Continuous Motion:** Smooth Ken Burns zoom (`1.00 → 1.08`) on chapter-matched devotional artwork (`assets/scenes/`) + animated golden progress bar.
3. **Multi-Beat Hindi Captions:** Hindi meanings are split into synced visual beats with tight pacing (`0.35s` transition) for **>80% retention** and seamless looping.
4. **Algorithmic SEO:** Auto-generates high-CTR Hindi Shorts titles, full shloka + meaning descriptions, and devotional tags (`scripts/seo_metadata.py`).
5. **Peak IST Scheduling:** GitHub Actions runs twice daily at **7:00 AM IST** and **7:00 PM IST**.

## Quick Setup (Google Cloud + YouTube Data API v3)

1. **Enable API in Google Cloud Console:**
   - Open your Google Cloud Project → **APIs & Services → Library** → Enable **YouTube Data API v3**.
   - Configure **OAuth consent screen** (External, add your YouTube channel Google account as a Test User).
   - Go to **Credentials → Create Credentials → OAuth client ID → Desktop app**, download JSON, and save as `client_secrets.json` in the repo root.

2. **Generate OAuth Refresh Token (one-time):**
   ```bash
   pip install -r requirements.txt
   python3 scripts/auth_setup.py
   ```
   Copy the printed `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN`.

3. **Add GitHub Repository Secrets:**
   - Go to **Settings → Secrets and variables → Actions** and add:
     - `YOUTUBE_CLIENT_ID`
     - `YOUTUBE_CLIENT_SECRET`
     - `YOUTUBE_REFRESH_TOKEN`

4. **Test Locally (Dry Run):**
   ```bash
   python3 scripts/run_pipeline.py --dry-run
   ```
