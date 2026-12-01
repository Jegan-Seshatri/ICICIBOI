# SIBOI: South India Business Opportunity Intelligence

Your ICICI Bank dashboard plus a monitor that runs on GitHub's servers every 3 hours, even when your laptop is off. It:

- checks 24 public product pages from ICICI, HDFC, Axis, SBI, Kotak and IDFC FIRST, and records exactly what changed, with old and new text
- collects news about new investments, plants and orders in Andhra Pradesh, Telangana, Tamil Nadu, Karnataka and Kerala (plus Puducherry), and tags state, district, amount, stage and sector
- reports its own health: which sources are failing, when it last ran, and what needs your review

Nothing is installed on your computer. Everything below happens in a web browser.

## What the dashboard does

- **Territory command:** today's priorities ranked from your customers, the radar, competitor moves and the news feed; a month forecast against your target using your own stage probabilities; coverage by district; and a morning brief you can copy. Internal figures (deposits, advances, branch results) are listed as needing bank systems, never estimated.
- **Solution architect:** describe a business and, optionally, its financials. It maps the operating cycle, calculates liquidity, leverage, debt-service and working-capital ratios, and builds one phased ICICI plan across Business Banking, Wholesale, Private Banking and Wealth & Trade, with evidence for each need, approvals required, credit-team questions, early-warning signs and value estimates from your own assumptions. Plans save to the customer.
- **Bank & NBFC radar:** July–September 2026 results for eight banks and four NBFCs with sources, headline versus underlying growth (excluding FCNR(B)), head-to-head comparisons, eight competitor moves translated into RM and manager actions, RBI credit data, and live headlines about these institutions from the monitor.
- **Market knowledge:** which business segments buy which products, why and when; buying triggers linked to the radar; the southern states with live counts; what makes customers switch; and verified market facts with sources.
- **Sales playbook:** life-stage segments with what to say and what to avoid, trigger events, a cross-sell engine, business field plays (purpose-account pilot, trigger-event openers, forex spread review, rate versus turnaround) and the 20-minute discovery meeting.
- **Customer advisor (for RMs):** a customer 360 view, problem diagnosis from meeting notes, ICICI solutions with how they work, conditions and source links, a value estimate, and pitches in five formats with objection handling. Every page keeps what the customer said separate from what's only inferred.
- **Sales manager view:** recurring problems across customers, problems by industry, solutions being proposed, RM performance, stalled follow-ups, lost business and competitors involved, and coaching tips. RMs export their customers as a file; the manager imports the files.
- **Competitor intelligence:** published products from six banks, BankMatch, a value calculator and the live monitor.
- **RM opportunity workbench:** the opportunity radar across five states, with automatic news leads, plus meeting prep and performance tracking (leads are tracked in the Customer advisor).

Customer records stay in each person's browser. They are never uploaded to GitHub.

## What's in this folder

| Path | What it is |
| --- | --- |
| `index.html` | The full dashboard |
| `monitor/run.py` | The monitor that GitHub runs |
| `monitor/extract.py` | Rules that read state, district, amount, stage and sector from news headlines |
| `monitor/sources.json` | The list of pages and news searches to check. Edit this to add or remove sources |
| `data/` | The results. Starts empty; the monitor fills it (`fi_news.json` holds headlines about tracked banks and NBFCs) |
| `.github/workflows/monitor.yml` | The schedule that tells GitHub when to run |

## Setup (about 15 minutes, browser only)

### 1. Create the repository
1. Sign in at github.com (create a free account if needed).
2. Go to github.com/new. Name it `siboi`, choose **Public**, and click **Create repository**.
   Public is needed for free hosting. Only public information goes in it; your pipeline and notes stay in your own browser.

### 2. Upload the files
1. On the new repository page, click **uploading an existing file**.
2. Unzip the download, open the `siboi` folder, select everything inside it (including the `.github` folder) and drag it onto the page.
3. Click **Commit changes**.
4. Check that a `.github` folder appears in the file list. If it doesn't (some systems hide folders whose names start with a dot):
   click **Add file → Create new file**, type `.github/workflows/monitor.yml` as the name, paste the contents of that file from the download, and commit.

### 3. Allow the monitor to save its results
**Settings → Actions → General → Workflow permissions → Read and write permissions → Save.**

### 4. Run it the first time
1. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
2. Click **SIBOI monitor → Run workflow**, tick **Check every source now**, then **Run workflow**.
3. Wait 3 to 5 minutes for the green tick. The `data` folder now contains results.

After this it runs by itself every 3 hours.

### 5. Publish the dashboard
**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: main, folder: / (root) → Save.**

About a minute later the dashboard is live at `https://YOUR-USERNAME.github.io/siboi/`. Opened from that address, it connects to the monitor automatically: see **Competitor intelligence → Live monitor**, and new leads appear at the top of **RM opportunity workbench → Opportunity radar**.

Using the dashboard file somewhere else (your laptop, Netlify)? Paste this into **Live monitor → Feed address**:
`https://raw.githubusercontent.com/YOUR-USERNAME/siboi/main/data/`

## Day-to-day use

- **Live monitor**: review change alerts (old text struck through, new text highlighted) and mark them reviewed. When a page behind a product fact changes, **Compare products** flags that fact "re-verify before quoting".
- **Opportunity radar**: under **New from the news feed**, choose **Add to radar** or **Not relevant**. Always open the article and confirm the company, stage and amount first: these are read automatically from headlines.
- **Add a source**: edit `monitor/sources.json` on GitHub (pencil icon), copy a line, change `id`, `bank`, `name` and `url`, commit. It's picked up on the next run.

## Things to know

- **Some bank sites block automated visitors.** Those sources show **Failing** in the Live monitor. After 3 failures in a row they're listed under "needs attention". Check the page yourself, or set `"active": false` for it in `sources.json`.
- **Scheduled runs can start a little late** when GitHub is busy. GitHub also pauses schedules in repositories with no activity for 60 days. If the dashboard says the last run is old, open **Actions** and click **Enable workflow** or **Run workflow**.
- **The news reading uses rules, not AI.** Expect some misses and some noise; every item is marked unverified. An AI extraction step (Claude API) can be added later, but it needs an API key and is billed separately from a Claude subscription.
- **The monitor only reads public pages.** It identifies itself, respects each site's robots.txt, pauses between requests, and never logs in or gets around blocks.
- **Prototype only.** Don't put ICICI customer data, account details or internal documents in this repository or the dashboard. Real use inside the bank would need approval from IT, information security and compliance.
