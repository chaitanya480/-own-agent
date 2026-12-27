# Money Purse Full-Channel AI Agent — Daily Auto-Sync Kit

This kit connects your **Money Purse Full-Channel AI Agent** website (`index.html`) to a free, automated daily pipeline that monitors the **Money Purse** YouTube channel (`UChBT5TlUeG68PKvJSg6MkqQ`), reads new uploads, extracts structured rules & NSE/BSE stock catalysts with Gemini, and pushes them straight into your website's **Pending Rule Proposals** queue.

## Files Included
- `index.html` — Your Money Purse Full-Channel AI Agent website (auto-loads `./data/pending_proposals.json` and `./data/recent_uploads.json` when hosted).
- `sync_money_purse.py` — Python 3 script polling YouTube's public RSS feed (no YouTube API key needed), fetching Telugu/English transcripts, and extracting structured JSON rules via `google-genai`.
- `.github/workflows/daily_money_purse_sync.yml` — GitHub Actions cron workflow running every day at **9:30 PM IST (16:00 UTC)** plus manual 1-click run.
- `requirements.txt` — Python dependencies (`google-genai`, `youtube-transcript-api`, `feedparser`).
- `data/` — JSON state files (`ingested_videos.json`, `pending_proposals.json`, `recent_uploads.json`).

## 5-Minute Free Deployment (GitHub Pages / Vercel / Netlify)
1. **Create a GitHub repository** and upload all files from this folder (keeping `.github/workflows/` and `data/` intact).
2. **Add your Gemini API key:** In GitHub, go to **Settings → Secrets and variables → Actions → New repository secret**, name it `GEMINI_API_KEY`, and paste your key from [Google AI Studio](https://aistudio.google.com/apikey).
3. **Test it immediately:** Open the **Actions** tab in GitHub → select **Daily Money Purse Auto-Sync** → click **Run workflow**.
4. **Host the website for free:** Enable **Settings → Pages → Deploy from branch (`main` / root)** (or import the repo in Vercel/Netlify).
5. **Approve new rules daily:** Whenever GitHub Actions commits a new Money Purse video, your live site automatically displays it in **3. Full Channel & Daily Learner** for 1-click **Approve & Apply**.

## Local Test Command
```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
python sync_money_purse.py --limit 2 --dry-run
```

## Install as an App on Phone & Laptop (PWA)
Once your site is live on GitHub Pages, Vercel, or Netlify:
- **Android (Chrome):** Open your site URL → tap **⋮ (Menu)** → **Add to Home screen / Install app**.
- **iPhone (Safari):** Open your site URL → tap **Share** → **Add to Home Screen**.
- **Laptop (Chrome / Edge):** Open your site URL → click the **Install App** icon in the right side of the address bar.

Daily Money Purse video updates sync automatically to both your phone and laptop from the live site. Use the **Export / Import** buttons in the top bar anytime to copy your custom stocks, rules, and thesis journal between devices.
