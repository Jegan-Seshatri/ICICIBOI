# SESHABOI: Business Opportunity Intelligence

A sales, go-to-market and market-intelligence dashboard for bank relationship managers, built around ICICI Bank's publicly listed products, plus a monitor that runs on GitHub's servers every 3 hours, even when your laptop is off.

> **Independent learning prototype.** Built only on public information. Not affiliated with or endorsed by ICICI Bank or any other bank. Anything a user types stays in their own browser.

Nothing is installed on your computer. Everything below happens in a web browser.

## What the monitor does

- Checks 24 public product pages from ICICI, HDFC, Axis, SBI, Kotak and IDFC FIRST, and records exactly what changed, with the old and new text.
- Collects news about new investments, plants and orders in Andhra Pradesh, Telangana, Tamil Nadu, Karnataka, Kerala and Puducherry, and tags each item's state, district, amount, stage and sector.
- Collects headlines about 12 tracked banks and NBFCs: results, rates, launches and branches.
- Reads RBI's own feeds (press releases, notifications and publications), drops routine market operations such as auctions and money-market data, and tags the rest by topic: selling and conduct, deposits, lending, payments, forex, rates and reports. Draft rules open for comment are flagged.
- Reads the report list of ICICI Bank's in-house Economic Research Desk: the daily Morning Market Starter, weekly fixed-income notes, monthly data notes and central-bank reviews, with summaries and PDF links.
- Reports its own health: which sources are failing, when it last ran, and what needs your review.

## What the dashboard does

**Every morning**
- **Today:** the home screen. On first use you pick your role (retail, business banking and MSME, wealth, NRI, or rural and agri) and your states and districts. It opens with **Alerts**: follow-ups due, deals with no agreed next step, deals quiet for longer than you choose (7 days to start), deals stuck in a stage, risk headlines that name one of your customers (matched in your browser), targets behind pace with the daily run rate needed, new expansions in your territory, and fee and page changes. Every number opens the list behind it. Below that: what to do today, your own targets for any period with a pace check, the latest ICICI Economic Research, RBI updates sorted by what matters to your role, competitor moves, and where to look for business.

**The bank and the market**
- **Overview and results pages:** ICICI Bank's last five quarters: earnings, deposits and loans, margins, risk and capital, peers, valuation and strategy.
- **Market insights:** ICICI Bank Economic Research's latest reports first, then what the economy, interest rates, credit demand and funding mean for ICICI Bank. Six insights separate the data from the interpretation, charts show the evidence, and a scenario lab tests funding pressure, net interest income and customer EMIs.
- **Bank & NBFC radar:** July–September 2026 results for eight banks and four NBFCs with sources, growth with and without FCNR(B) deposits, head-to-head comparisons, competitor moves turned into RM and manager actions, and live headlines from the monitor.

**Market radar**
- **GTM strategy:** where to play, how to win and the projects to get there. Fifteen segments (manufacturing, textiles, exporters, construction, real estate, healthcare, IT and GCCs, education, agri, traders, logistics, energy, government, NRI families, salaried families) are ranked from live signals in your states, your pipeline and your own 1–5 ratings, and placed on an attractiveness vs ability-to-win grid. Each segment plan covers target and positioning (STP), the five forces, the customer's value chain mapped to ICICI products, a blue-ocean ERRC grid, channels, the rival to plan against and the Ansoff growth path. GTM projects carry target accounts, a 30-60-90 day plan, funnel results and pipeline velocity. Recommendations are rules that say why.
- **Territory command:** today's priorities ranked from your customers, the radar, competitor moves and the news; a month forecast against your target; coverage by district; and a morning brief to copy. Internal bank figures are listed as needing bank systems, never estimated.
- **Lead desk:** every lead in one place, from the opportunity radar, the news feed and your own contacts. Each gets a score out of 100 built from five parts you can open and read, with duplicate checks and the source link. A pipeline board lets you drag customers from New to Won or Lost, with a weighted pipeline value from your own stage probabilities.
- **Market insights, Bank & NBFC radar, Competitor intelligence:** see below.

**Customers and deals**
- **Customer advisor:** a customer 360 view, problem diagnosis from meeting notes, ICICI solutions, value estimates, and pitches with objection handling. What the customer said is always kept apart from what's only inferred.
- **Deal desk:** for each open deal, the products, expected close, current bank, rival and buying situation (new buy, modified rebuy or straight rebuy); qualification with CHAMP (small business and retail) or MEDDPICC (mid-size and large) with gaps flagged; the buying centre by role and job title only; the agreed next step with a date; and a documents and approvals tracker. Drafts a follow-up email with a consent line. **Win/loss** shows results by competitor, reason, segment and product.
- **Live solution studio:** prepare a meeting, then turn the screen to the customer. Up to seven chapters: their business, an animated picture of how money moves, their value chain with the chosen solutions, a **what-if simulator** (annual sales ÷ 365 × days for receivables, stock and supplier credit; cash released by faster collection; working capital next year at their expected growth; interest at their own borrowing rate only), ICICI solutions, how it would work day to day, and a roadmap with next steps. **Save as PDF** prints a copy to leave behind. It never shows scores, notes or competitor details.
- **Solution architect** and **RM opportunity workbench:** as before.

**Products and selling**
- **ICICI solutions:** 49 products with talk tracks and a **Present to customer** slideshow, plus the **full catalogue of 200 ICICI products and solutions** (personal, NRI, business, corporate ICICI STACK, rural and agri, group companies) described in our own words with links to ICICI's pages, and dated **fact cards** with conflict warnings.
- **Sales playbook:** life-stage segments, trigger events, cross-sell, business field plays, discovery, and a new **Sales methods** tab: the method used at each sales stage, SPIN questions for four customer types, CHAMP and MEDDPICC, buying-centre roles, buy classes, ten tough customer questions with answers, the course frameworks used across SESHABOI, and responsible-selling rules.
- **Product advisor** and **Market knowledge:** as before.

**Results**
- **Results:** the funnel from signals to leads to pipeline, meetings, proposals and wins for the last 30 or 90 days or all time, which lead sources turn into business, each win and where it came from, and a weekly report draft to copy.
- **Sales manager view:** recurring problems, RM performance, stalled follow-ups, lost business and coaching tips, from files the RMs export.

**Help built in**
- A welcome screen on first visit, **Guide me** tours for every page, three-step tips under each page title, and a **Jargon guide**. Banking terms on each page explain themselves when you hover over them.

Customer records stay in each person's browser. They are never uploaded to GitHub.

## What's in this folder

| Path | What it is |
| --- | --- |
| `index.html` | The full dashboard |
| `monitor/run.py` | The monitor that GitHub runs |
| `monitor/extract.py` | Rules that read state, district, amount, stage and sector from news headlines |
| `monitor/sources.json` | The pages and news searches to check. Edit this to add or remove sources |
| `data/` | The results. Starts empty; the monitor fills it (`fi_news.json`: bank and NBFC headlines; `rbi.json`: RBI watch; `research.json`: ICICI Economic Research reports) |
| `.github/workflows/monitor.yml` | The schedule that tells GitHub when to run |

## Setup (about 15 minutes, browser only)

### 1. Create the repository
1. Sign in at github.com (create a free account if needed).
2. Go to **github.com/new** (not "Import repository"). Name it `SESHABOI`, choose **Public**, leave "Add a README" unticked, and click **Create repository**.
   Public is needed for free hosting. Only public information goes in it; your customers and notes stay in your own browser.

### 2. Upload the files
1. On the new repository page, click **uploading an existing file**.
2. Unzip the download, open the `seshaboi` folder, select everything inside it (including the `.github` folder) and drag it onto the page.
3. Click **Commit changes**.
4. Check that a `.github` folder appears in the file list. If it doesn't (some systems hide folders whose names start with a dot), click **Add file → Create new file**, type `.github/workflows/monitor.yml` as the name, paste the contents of that file from the download, and commit.

### 3. Allow the monitor to save its results
**Settings → Actions → General → Workflow permissions → Read and write permissions → Save.**

### 4. Run it the first time
1. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
2. Click **SESHABOI monitor** (called **ICICIBOI monitor** if you set up before the rename) **→ Run workflow**, tick **Check every source now**, then click **Run workflow**.
3. Wait 3 to 5 minutes for the green tick. The `data` folder now contains results.

After this it runs by itself every 3 hours.

### 5. Publish the dashboard
**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: main, folder: / (root) → Save.**

About a minute later the dashboard is live at `https://YOUR-USERNAME.github.io/SESHABOI/` (use the exact address shown under Settings → Pages). Opened from that address, it connects to the monitor automatically.

Using the dashboard file somewhere else, such as on your laptop? Paste this into **Competitor intelligence → Live monitor → Feed address**:
`https://raw.githubusercontent.com/YOUR-USERNAME/SESHABOI/main/data/`

## Updating the dashboard

- **Upload names must match exactly.** If your browser saves a download as `index (1).html` or `run (1).py`, rename it to `index.html` or `run.py` before uploading, or GitHub keeps it as a separate file and the site doesn't change.

- To change or add features, ask for an updated `index.html`, then on GitHub click **Add file → Upload files**, drag in the new file and click **Commit changes**. The site updates in about a minute; press Ctrl+F5 if it still looks old.
- Every earlier version is kept: open the file's **History** to get one back.
- Don't edit `index.html` in GitHub's website editor. It's a single 5 MB file, and a small slip can break the whole dashboard. The README and `monitor/sources.json` are fine to edit there.
- Customer records are saved separately for each web address. Pick one address for real work and use **Customer advisor → Export my customers** as a backup.

## Day-to-day use

- **Each morning:** open **Today**. Update "Achieved so far" on your targets, work through **Do today**, and skim RBI watch and the latest research. **Territory command** has the full queue, month forecast and morning brief to copy.
- **Live monitor:** review change alerts (old text struck through, new text highlighted) and mark them reviewed. When a page behind a product fact changes, **Compare products** flags that fact "re-verify before quoting".
- **Opportunity radar:** under **New from the news feed**, choose **Add to radar** or **Not relevant**. Always open the article and confirm the company, stage and amount first: these are read automatically from headlines.
- **Add a source:** edit `monitor/sources.json` on GitHub (pencil icon), copy an entry, change `id`, `bank`, `name` and `url`, and commit. It's picked up on the next run.

## Keeping the figures current

- **Bank results:** banks publish October–December 2026 results from mid-January 2027. Update the Bank & NBFC radar and Market insights figures then.
- **Market data:** refresh Market insights after each RBI policy decision and monthly inflation release. The next are the December 2026 RBI decision and the November inflation figures on 14 December 2026.

## Things to know

- **Some bank sites block automated visitors.** Those sources show **Failing** in the Live monitor, and after 3 failures in a row they're listed under "needs attention". Check the page yourself, or set `"active": false` for it in `sources.json`.
- **Scheduled runs can start a little late** when GitHub is busy. GitHub also pauses schedules in repositories with no activity for 60 days. If the dashboard says the last run is old, open **Actions** and click **Enable workflow** or **Run workflow**.
- **The news reading uses rules, not AI.** Expect some misses and some noise; every item is marked unverified. An AI extraction step (Claude API) can be added later, but it needs an API key and is billed separately from a Claude subscription.
- **The monitor only reads public pages.** It identifies itself, respects each site's robots.txt, pauses between requests, and never logs in or gets around blocks.
- **Insights and scenarios are not forecasts.** "What it means for ICICI" is interpretation, and the scenario lab shows what follows from your assumptions.
- **Selling responsibly.** Recommendations are ideas to explore, never eligibility, rates or approvals. Record the customer's consent for each product; RBI's Responsible Business Conduct directions on explicit consent, no forced bundling and no dark patterns apply from 1 January 2027.
- **Prototype only.** Don't put ICICI customer data, account details or internal documents in this repository or the dashboard. Real use inside the bank would need approval from IT, information security and compliance.
