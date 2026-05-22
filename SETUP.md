# RSS Weekly Reporter — Setup Guide

A fully automated weekly intelligence briefing tool that reads RSS feeds, categorises articles, generates an AI executive summary, and emails a polished HTML report — no coding required after setup.

---

## What You Get

- **Beautiful HTML report** saved locally every time you run it
- **AI executive summary** written by Claude for busy executives
- **4 categories**: Market Intelligence, Finance, Regulatory, Environmental News
- **Email delivery** to any list of recipients
- **Scheduler** — set it and forget it (runs every Monday at 7am, or any day/time you choose)

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.10 or newer | [Download](https://python.org) |
| pip | bundled with Python | — |
| Anthropic API key | — | For AI summaries ([get one free](https://console.anthropic.com/)) |
| Gmail App Password *(optional)* | — | Only needed for email delivery |

---

## Step-by-Step Installation

### 1. Download the project

Place all files in a folder, e.g. `~/rss-reporter/`.  
Your folder structure should look like:

```
rss-reporter/
├── main.py
├── feed_reader.py
├── summarizer.py
├── report_builder.py
├── emailer.py
├── requirements.txt
├── .env.example
├── config/
│   └── config.yaml
├── templates/
│   └── report.html.jinja2
└── output/          ← reports are saved here
```

### 2. Install Python packages

Open a terminal, navigate to the folder, and run:

```bash
pip install -r requirements.txt
```

### 3. Set up your API keys

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Open `.env` in any text editor and fill in:

```env
ANTHROPIC_API_KEY=sk-ant-...          # paste your key here
EMAIL_PASSWORD=xxxx xxxx xxxx xxxx    # Gmail App Password (optional)
```

> **Never share your `.env` file.** It contains secret keys.

### 4. Customise your feeds and settings

Open `config/config.yaml` in any text editor.  
It is heavily commented — every option has a plain-English explanation.

**Key things to change:**

```yaml
report:
  company_name: "Acme Corp"     # ← your company name

email:
  use_email: true               # ← set to true to send emails
  sender_address: "you@gmail.com"
  recipients:
    - "boss@company.com"
    - "colleague@company.com"
```

To add a new RSS feed:

```yaml
feeds:
  market_intelligence:
    - name: "Reuters Business"
      url: "https://feeds.reuters.com/reuters/businessNews"
    - name: "My New Source"          # ← add like this
      url: "https://example.com/rss"
```

---

## Running the Reporter

### Run once (generate a report right now)

```bash
python main.py
```

The report HTML is saved to `output/report_YYYY-MM-DD.html`.  
Open it in any browser to preview.

### Run on a schedule

Set `enabled: true` in `config.yaml` under `scheduler`, then:

```bash
python main.py --schedule
```

Leave this terminal session running (or set up a system service — see below).  
The reporter will fire automatically every week.

### Use a custom config file

```bash
python main.py --config /path/to/my-config.yaml
```

---

## Gmail App Password Setup

If you use Gmail to send emails, you must create an **App Password** (Google blocks regular passwords for SMTP):

1. Go to your Google Account → **Security**
2. Under "How you sign in to Google", click **2-Step Verification** (enable it if not already)
3. At the bottom of that page, click **App passwords**
4. Choose "Mail" and your device, then click **Generate**
5. Copy the 16-character password into your `.env` file as `EMAIL_PASSWORD`

---

## Running Automatically in the Background

### macOS / Linux — using cron

Instead of running `--schedule`, you can use cron to launch the script weekly:

```bash
crontab -e
```

Add this line to run every Monday at 7:00am:

```
0 7 * * 1 cd /path/to/rss-reporter && python main.py >> reporter.log 2>&1
```

### Windows — Task Scheduler

1. Open **Task Scheduler** → Create Basic Task
2. Set trigger: **Weekly**, Monday, 7:00 AM
3. Action: **Start a program**
   - Program: `python`
   - Arguments: `main.py`
   - Start in: `C:\path\to\rss-reporter`

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again |
| No articles in report | Check feed URLs are valid; some sites block automated requests |
| AI summary missing | Check `ANTHROPIC_API_KEY` in `.env` |
| Email not sending | Check `EMAIL_PASSWORD` in `.env`; ensure `use_email: true` in config |
| Gmail auth error | Use an App Password, not your regular Gmail password |
| Report looks empty | Increase `article_age_days` in config (try 14) |

Logs are saved to `reporter.log` in the project folder.

---

## Adding or Removing Feed Categories

The four categories are built-in. To change which feeds appear in each:

1. Open `config/config.yaml`
2. Add feeds under `market_intelligence`, `finance`, `regulatory`, or `environmental_news`
3. Remove any feeds you don't want (delete the `- name:` / `url:` pair)

To find an RSS feed URL for a website, search `"site name" RSS feed` — most major news sites publish one.

---

## Project Files Reference

| File | What it does |
|---|---|
| `main.py` | Entry point — run this |
| `config/config.yaml` | **Edit this** to configure everything |
| `.env` | Secret keys (API key, email password) |
| `feed_reader.py` | Downloads and parses RSS feeds |
| `summarizer.py` | Calls Claude AI for the executive summary |
| `report_builder.py` | Renders the HTML report |
| `emailer.py` | Sends email via SMTP |
| `templates/report.html.jinja2` | HTML template (advanced users only) |
| `output/` | Generated reports are saved here |
| `reporter.log` | Run log for debugging |
