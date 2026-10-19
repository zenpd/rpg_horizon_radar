# Delta: `remove-demo-data` vs `main`

**`remove-demo-data` is the authoritative branch. `main` is stale.** This document lists every way the two
branches differ, so the team can retire `main`'s line of work and decide which of its ideas, if any, to
rebuild on `remove-demo-data`.

| | `remove-demo-data` (authoritative) | `main` (stale) |
|---|---|---|
| Head | `d9faa3a` (2026-10-12) | `f601e47` (2026-10-11) |
| Commits since split | 5 | 5 |
| Diff between heads | 176 files, +10,563 / −12,600 | |

Both branches split from `8fb4ac6` ("Reskin the radar shell to match agent-registry's ZenLabs theme",
2026-10-06). Since then they have moved in opposite directions:

- `remove-demo-data` turned the prototype into a live-data product. It removed demo data, roles, gates
  and approvals, and added the agents, live sources and a new radar UI.
- `main` kept building on the demo prototype. It added an Executive Dashboard, a ripple graph and a
  Company Profile, all on top of the demo data, roles and compliance gates that `remove-demo-data`
  removed.

> **Do not merge `main` into `remove-demo-data`.** The migration histories fork at `0003_live_signals`
> (see [Database](#3-database-and-migrations)), and almost every feature on `main` depends on code that
> `remove-demo-data` deleted. Bring anything worth keeping across by hand (see
> [What to port](#11-what-to-port-from-main)).

---

## 1. Commits on each side

**Only on `remove-demo-data`:**

| Commit | Date | Summary |
|---|---|---|
| `80a4877` | 2026-10-07 | Live data radar: agents, M&A signals with theses, competitor overviews, financial market. Removes demo data, roles, gates, approvals and the LangGraph scaffold; migrations 0004–0007. 145 files. |
| `b493534` | 2026-10-08 | Ask Radar chat (migration 0008), Sector Scout, financial health, one daily run, GDELT and DuckDuckGo fallbacks |
| `1ac7ef4` | 2026-10-08 | TODO: common landing page, company-specific tabs, rename Connections |
| `6b6a0d2` | 2026-10-08 | TODO: remove items that are done or no longer apply |
| `d9faa3a` | 2026-10-12 | Executive dashboard with the team's charts; Currents, Marketstack and Jina fallbacks |

**Only on `main`:**

| Commit | Date | Author | Summary |
|---|---|---|---|
| `a9a5235` | 2026-10-09 | rajazen1 | UI Enhancements: restyle to the zen-indigo scheme, sidebar nav, dark theme removed |
| `25d9977` | 2026-10-10 | sai | Executive Dashboard + Deep-dive analysis workspace; ripple-effects table; scheduled digest job |
| `b0469b9` | 2026-10-10 | sai | D3 charts and ripple-effect network graph |
| `8c1505a` | 2026-10-11 | sai | Clickable Executive Dashboard with drill-down drawers |
| `f601e47` | 2026-10-11 | sai | Company Profile tab, SWOT dimension tagging, pre-filled login |

---

## 2. Access model

| | `remove-demo-data` | `main` |
|---|---|---|
| Who sees what | Every signed-in user sees every RPG company and can change everything (DESIGN.md §4) | Roles `compliance_admin` and `corp_strategy_reviewer`; reviewers limited to their `subsidiary_scopes` |
| Sector compliance gates | Removed (`subsidiaries.compliance_gate` dropped) | Each subsidiary has a gate; only CEAT is open in the seed |
| Watchlist approval | Removed. Discovered companies are watched at once (`watched_since`) | Proposed companies wait for a `compliance_admin` to approve them |
| Logins | No default logins. The first user comes from `FIRST_USER_EMAIL` / `FIRST_USER_PASSWORD` (`FIRST_USER_PASSWORD_KV_URI` when deployed), and only when nobody can sign in | Three demo logins (`@rpg-demo.local` / `ChangeMe123!`) seeded on first boot |
| Login page | Empty form | **Pre-fills the `compliance_admin` email and password** (`app/ui/src/pages/Login.tsx:15-16`) |
| Server-side checks | `require_role()`, `services/visibility.py` and the role in the JWT are removed. `radar/access.py` only requires a login and writes an activity entry | `require_role`, scope and gate checks across the routers |
| User admin | Any user can add or remove users, but not themselves (`user_change` activity) | Admin only, with a last-admin guard |
| Admin tabs | Watchlist, Users, Live Sources, Activity | Reviewers, Sector Gates, Watchlist, Live Sources, Audit Log |
| Removed endpoints | `PATCH /subsidiaries/{code}/gate`, `POST /signals/{id}/mark-under-evaluation`, `GET /signals/{id}/escalation-brief` | Still present |

**Security note on `main`:** the pre-filled admin credentials ship in the production JavaScript bundle,
so anyone who opens the login page can sign in as the highest-privilege user. `remove-demo-data`'s
migration `0004_remove_demo_data` disables these demo logins on any database it upgrades.

---

## 3. Database and migrations

The Alembic histories **fork after `0003_live_signals`**. Both branches have a migration `0004` with a
different id, so a database migrated on one branch cannot be opened by the other.

| Revision | `remove-demo-data` | `main` |
|---|---|---|
| `0001`–`0003` | Same on both | Same on both |
| `0004` | `0004_remove_demo_data`: deletes fictional entities and everything derived from them; deletes empty digests, all `swot_briefs` and the `radar_mutable_state` row; disables demo logins; drops `entities.is_fictional`; `origin` default becomes `manual` | `0004_ripple_effects`: new table `subsidiary_dependencies`; new column `escalation_briefs.ripple_effects` |
| `0005` | `0005_remove_approvals`: proposed companies become `watching`; drops `entities.approved_by_id`, renames `approved_at` to `watched_since`, drops `subsidiaries.compliance_gate`, `reviewers.role` and `reviewers.subsidiary_scopes` | — |
| `0006` | `0006_opportunity_findings`: new table `opportunity_findings` (daily opportunities and threats tied to SWOT items, with `status` new/kept/dismissed) | — |
| `0007` | `0007_entity_role`: `entities.role` (`competitor` or `target`) | — |
| `0008` | `0008_chats`: new tables `chat_threads` and `chat_messages` (Ask Radar) | — |
| Head | **`0008_chats`** | **`0004_ripple_effects`** |

**Seed data:**

| `remove-demo-data` | `main` |
|---|---|
| The six RPG subsidiaries and the first user, nothing else | The six subsidiaries plus: <ul><li>seven fictional entities (e.g. "Meridian Treadworks Pvt Ltd")</li><li>three demo logins</li><li>mock signals</li><li>13 hand-written supplier/vendor dependencies (e.g. CEAT → "Malabar Rubber"), with no source</li><li>three fake historical digests dated 24, 17 and 9 days back</li></ul> |

**Deleted on `remove-demo-data`:**
- the mock connectors `mock_news`, `mock_filings`, `mock_patents` and `mock_hiring`
- the static demo data in `app/radar/data/*.json` (companies, reference, settings, swot, targets)
- `radar/market.py`, `radar/reference.py`, `radar/llm_chat.py` and `radar/swot_agent.py`
- `/demo/reset`

`main` still has all of these and adds `radar/data/swot_dimensions.json`.

---

## 4. Agents and LLM use

Scoring stays rule-based on both branches. The difference is in the LLM agents around it.

**On `remove-demo-data`** (all in `app/agents/`):

| Module | What it does |
|---|---|
| `swot_analyst.py` | Writes each RPG company's SWOT and TOWS moves, every item citing its sources; checked by rules with up to 3 drafts. Replaces `radar/swot_agent.py`. |
| `acquisition_thesis.py` | For each M&A signal, writes a cited thesis covering: <ul><li>background and connections</li><li>the target's SWOT and the post-acquisition SWOT</li><li>fit</li><li>the ripple effect on the other five RPG companies</li><li>partial vs full acquisition</li><li>open questions</li></ul> |
| `competitor_profile.py` | Competitor overview: summary, SWOT, ahead/behind/head-to-head, intensity, what to watch |
| `opportunity_analyst.py` | Daily: reads the last 2 days of news and reports up to 6 opportunities or threats tied to SWOT items |
| `sector_scout.py` | Daily: reads 7 days of industry news, picks up to 8 small targets, sizes them and watches them |
| `target_discovery.py` | Weekly: up to 5 grounded targets per company; dismisses any over half the RPG company's size |
| `watchlist_discovery.py` | Finds up to 5 grounded competitors per company, watched at once (was `services/discovery.py`) |
| `ask_agent.py` | Ask Radar chat: answers from radar evidence first, then the web, with citation checks; threads are saved |
| `llm_routes.py` | Groq → NVIDIA → Azure route chain; `thesis_routes()` puts `AZURE_THESIS_DEPLOYMENT` first (was `shared/llm_chat.py`) |
| `llm_azure.py` | One-shot gpt-4.1-mini calls (moved from `radar/`) |

**Removed on `remove-demo-data`, still on `main`:**
- The template's LangGraph scaffold: `agents/graph.py`, `guardrails.py`, `human_in_loop.py`, `state.py`, `nodes/*`, `subgraphs/` and `tools/example_tool.py`.
- `config/prompts/*.yaml`, `shared/llm.py` and `shared/prompt_loader.py`.
- `api/routers/example.py` and `workflows/example_workflow.py`.
- The LangChain dependencies: `langgraph`, `langchain`, `langchain-openai`, `langchain-community` and `openinference-instrumentation-langchain`.

**Only on `main`:** two rule-based helpers, with no LLM:
- `services/ripple.py`: keyword-matches signals against the hand-written dependency rows
- `services/company_profile.py`: listing status, market reaction, integration stance, deal structure,
  regulatory note

---

## 5. Data sources

| Source | `remove-demo-data` | `main` |
|---|---|---|
| Mock connectors | Removed | Present, used by the demo seed |
| News | GNews, then **Currents** once GNews refuses for the day; **GDELT** (no key); NewsData | GNews, NewsData |
| Web search | Tavily, then **Jina** (web pages only), then **DuckDuckGo** (`ddgs`); in `services/web_search.py` | Tavily |
| Share prices | Alpha Vantage, then **Marketstack** when Alpha Vantage is used up; **KeptPrices** raises the share-price slump signal from stored prices | Alpha Vantage |
| Financials | Fincrux: keeps financials and emits `balance_sheet_stress`; `market_data.health()` computes debt/equity, interest cover, FCF, ROCE and Altman Z | Fincrux |
| Company facts | `company_research.py` (public facts on the six RPG companies); `company_size.py` (market cap and revenue in ₹ crore) | — |
| Finnhub | Key in config, not used (its free plan has no Indian coverage) | — |

---

## 6. Scheduling

| `remove-demo-data` | `main` |
|---|---|
| One daily run at `INGEST_DAILY_AT` (17:00), in this order: <ol><li>ingest and prices</li><li>opportunities</li><li>scout</li><li>discovery and targets, every `DISCOVERY_EVERY_DAYS`</li><li>SWOT for all six, every `SWOT_EVERY_DAYS`</li><li>sizes, theses and overviews</li></ol> | Daily ingest; weekly discovery; SWOT rebuild after ingest when `AUTO_SWOT` is set; **new scheduled `digest` job every `DIGEST_EVERY_DAYS` (7)** |
| Safe with several API replicas: a lease (`services/lease.py`) lets only one replica run the scheduler and each job kind | Single replica only |
| A restart runs nothing unless today's run is overdue | The digest job runs on the first tick after a fresh start |
| Ingests every subsidiary (`run_ingest_all`) | Ingests only subsidiaries with an open gate |
| No scheduled digest; digests come from `POST /digests/generate` | Digests include only subsidiaries with an open gate and a live cluster scoring ≥ 65 |

---

## 7. API

**Radar API (`/api/v1/radar`):**

| | Routes |
|---|---|
| **Only on `remove-demo-data`** | <ul><li>dashboard and settings: `/overview`; `/swot-settings`, `PUT /swot-settings/{company}`</li><li>findings: `/opportunities`, `PATCH /opportunities/{id}`, `POST /opportunities/{company}/run`, `/opportunity-jobs/{id}`</li><li>signals and theses: `/signals`; `/cases/{id}`, `POST /cases/{id}/status`, `GET`/`POST /cases/{id}/thesis`, `/thesis-jobs/{id}`</li><li>scout and targets: `POST /scout`, `/scout-jobs/{id}`; `/candidates`, `POST /candidates/discover`, `/target-jobs/{id}`</li><li>competitors: `GET`/`POST /competitors/{entity_id}/overview`, `/profile-jobs/{id}`</li><li>market: `POST /market/refresh`, `/market-jobs/{id}`</li><li>chats: `GET`/`POST /chats`, `GET`/`DELETE /chats/{id}`, `POST /chats/{id}/messages`</li></ul> |
| **Only on `main`** | <ul><li>demo prototype pages: `/deep-dives`, `/deep-dives/{job_id}`, `/book`, `/cases/{id}/overview`, `/cases/{id}/decision`, `/follow-ups`, `/cases/{id}/plan/{index}`, `/cases/{id}/simulate-week`, `/cases/{id}/outcome`, `/competitors/follow`</li><li>`/demo/reset`</li><li>**`/digest-swot`**, added by `main`'s new commits</li></ul> |

**Other routers:**

| Route | `remove-demo-data` | `main` |
|---|---|---|
| `GET /signals/{id}/company-profile` | — | Added by `main`'s new commits |
| `POST /signals/{id}/mark-under-evaluation` | Removed | Present |
| `GET /signals/{id}/escalation-brief` | Removed | Present |
| `PATCH /subsidiaries/{code}/gate` | Removed | Present |
| Scope filtering in `signals`, `entities`, `digests` | Removed | Present |

---

## 8. UI

### Navigation

| `remove-demo-data` | `main` |
|---|---|
| **Overview:** Executive dashboard (landing page) | Executive Dashboard (`/dashboard`, landing page after login) |
| **Radar:** M&A Signals (tabs: Signals, Archive, Candidates), Competitor Analysis, Ask Radar, Shortlisted signals, Radar settings (Acquisition theses, SWOT parameters, Watch rules, Watched companies) | Deep-dive workspace `/analyze/:company` with 12 tabs reusing the old pages: SWOT, Deep-dive book, Follow-up, Competitors, Market, Rival deals, Ask Radar, Theses, Watch rules, Watched companies, Signal board, Ripple effect (plus a Company Profile tab) |
| **Self reflection:** Self analysis, Weekly digest, The financial market | — |
| **Workspace:** Digest archive, Users and watchlist | Admin |
| Top bar; light and dark themes | Left sidebar with icons; **dark theme removed**; header shows the role and "Live and demo data" |

**Pages:**
- **Only on `remove-demo-data`:** Overview, Signals, Competitors, Ask, Shortlist, Self, Digest and
  Finance.
- **Only on `main`:** the old prototype pages `Home`, `Book`, `Explore`, `DeepDive` and `FollowUp`; the
  pages `Dashboard` (signal board), `ExecutiveDashboard` and `AnalysisWorkspace`; and the components
  `EscalationBrief` and `SubsidiaryFilterChip`.

### Executive dashboard

Both branches have one, built from the same chart components (`WeeklyTrendChart`, `SeverityDonut`,
`SwotRadarChart`, `RippleGraph`, `DetailDrawer`). They show different data.

| | `remove-demo-data` (`radar/pages/Overview.tsx`, `/api/v1/radar/overview`) | `main` (`pages/ExecutiveDashboard.tsx`, `/api/v1/radar/digest-swot`) |
|---|---|---|
| Which subsidiaries | **All six, always.** Tested by `test_executive_dashboard_covers_every_subsidiary`. | **Only those in the selected weekly digest.** In practice that means **CEAT only**: digests include only subsidiaries with an open compliance gate, and only CEAT's gate is open. Other subsidiaries appear only in the three fake seeded digests. |
| KPIs | 5: open M&A signals, shortlisted, new targets (7 days), public signals (7 days), daily findings (7 days) | 4, from the selected digest |
| Charts | <ul><li>Signal volume by week</li><li>Open signals by score band (≥70 / 40–69 / <40)</li><li>8-week stacked bars by subsidiary, with a table view</li></ul> | <ul><li>Weekly trend</li><li>Severity donut (bands at 50 / 75)</li></ul> |
| Per-subsidiary card | <ul><li>SWOT radar and S/W/O/T counts</li><li>share price and 30-day change</li><li>M&A signals, shortlisted, new targets, competitors watched</li><li>top signal, latest finding</li><li>Deep dive and Finances buttons</li></ul> | Mini SWOT with a "Deep dive to analyze" button |
| SWOT tags | Every item carries a `factor` set by the SWOT agent (`swot_settings.FACTORS`) | "SWOT lens" filter (Technology, Business, Brand, Marketing, Sales) from `swot_dimensions.json`, keyed to the demo SWOT's item ids; agent-built SWOTs fall back to "business" for every item |
| Ripple network | From each signal's acquisition thesis (LLM): effect on each other RPG company with reasoning and a link to the thesis | From hand-written supplier/vendor rows, by keyword matching, attached to escalation briefs |
| Drill-downs | Drawer for every KPI, bar, week and score band; SWOT jumps to Self analysis | Drawer for every KPI, bar and slice, **and for each SWOT quadrant or axis, showing its items with reasoning and sources** |
| Week picker | — | Year / month / week picker over digests |
| News | M&A news, 25 items, each tagged with its RPG company | — |

---

## 9. Configuration and infrastructure

**`app/.env.example`:**
- **Only on `remove-demo-data`:** `FIRST_USER_EMAIL`, `FIRST_USER_NAME`, `FIRST_USER_PASSWORD`,
  `AZURE_THESIS_DEPLOYMENT`, `SWOT_EVERY_DAYS=7`, and commented-out `GDELT_ENABLED` and
  `DDG_FALLBACK`. ⚠ `CURRENTS_API_KEY`, `MARKETSTACK_API_KEY`, `JINA_API_KEY` and `FINNHUB_API_KEY` are
  read in `shared/config.py` but are **missing from `.env.example`**, `infra/aca-setup.sh` and the
  pipeline.
- **Only on `main`:** `AUTO_SWOT`; `DIGEST_EVERY_DAYS` (a setting in `shared/config.py`, default 7).

**`app/requirements.txt`:**
- **Only on `remove-demo-data`:** `ddgs>=9.0`.
- **Only on `main`:** the LangGraph/LangChain packages listed in §4.

**`app/ui/package.json`:** both branches added `d3` ^7.9.0 and `@types/d3` ^7.4.3.

**`infra/aca-setup.sh` and `azure-pipelines-be.yml`:**
- **Only on `remove-demo-data`:** `SWOT_EVERY_DAYS=7`, `FIRST_USER_EMAIL` and
  `FIRST_USER_PASSWORD_KV_URI`; also `OPPORTUNITY_DAILY_AT`, which is no longer used.
- **Only on `main`:** `AUTO_SWOT`.

---

## 10. Tests

| `remove-demo-data` | `main` |
|---|---|
| Logs in with the first user and a second user (`tests/helpers.py`); no demo logins | Logs in as `compliance.admin@rpg-demo.local` |
| `test_radar.py`: 45 tests (theses, sizes, targets, scout, competitor overview, financial market, opportunity analyst, daily run, chat privacy, executive dashboard) | `test_radar.py`: 23 tests (gates and scopes, deep-dive book, follow-up, demo SWOT) |
| `test_live_signals.py`: 20 tests (company research, users, balance sheet, GDELT, DuckDuckGo, Currents, Marketstack, Jina, price slump) | `test_live_signals.py`: 8 tests (including approval, gate and admin-only checks) |
| `test_llm_routes.py` (8 tests), `test_replicas.py` (4 tests: leases, scheduler tick, jobs across replicas) | `test_company_profile.py`, `test_digest_swot.py`, `test_escalation_ripple.py`, `test_ripple.py`, `test_scheduler.py` |

---

## 11. What to port from `main`

Nearly everything on `main` is already covered on `remove-demo-data` or depends on what it removed.

| `main` feature | Verdict | Why |
|---|---|---|
| Pre-filled admin login | **Do not port** | Ships admin credentials in the JS bundle; `remove-demo-data` has no demo logins |
| Digest-scoped dashboard with only "gate-open" subsidiaries | **Do not port** | Gates are gone; `remove-demo-data`'s dashboard shows all six |
| Hand-written dependency rows and rule-based ripple (`0004_ripple_effects`, `services/ripple.py`) | **Do not port** | Invented, unsourced data; the ripple on `remove-demo-data` comes from each cited acquisition thesis |
| Escalation brief and "Mark under active evaluation" | **Do not port** | Removed on purpose; replaced by the acquisition thesis |
| `swot_dimensions.json` lens | **Do not port as is** | Keyed to demo SWOT ids; does nothing on agent-built SWOTs |
| Company Profile (`/signals/{id}/company-profile`) | **Do not port as is** | Depends on deleted `escalation_brief.py`, `visibility.py` and `radar/data`; overlaps the thesis and competitor overview. Includes rule-based stock-reaction predictions. |
| `a9a5235` restyle and sidebar | **Optional, redo by hand** | Would delete `remove-demo-data`'s dark theme; touches pages that no longer exist |
| SWOT quadrant drill-down (items with reasoning and sources in a drawer) | **Worth porting** | Feed it from the agent SWOT on `remove-demo-data` |
| Factor filter on the dashboard SWOT cards | **Worth porting** | Use the real `factor` field, not `swot_dimensions.json` |
| Week picker over digests | **Maybe** | Needs a regular digest source on `remove-demo-data` first |

Any port must be written against `remove-demo-data`'s code. `main`'s commits cannot be cherry-picked:
they touch deleted files, and `0004_ripple_effects` would create a second Alembic head.

---

## 12. Known issues on `main`

These are reasons not to build on it further:

1. **Pre-filled admin credentials** on the login page (see §2).
2. **The dashboard shows only CEAT.** On a fresh start, the scheduled digest becomes the newest digest,
   and it can only include CEAT, the one subsidiary with an open gate.
3. **`/digest-swot` ignores reviewer scope.** It has no company parameter, so a reviewer scoped to one
   subsidiary receives every subsidiary's SWOT in the digest. Found by reading the code, not tested.
4. **Unsourced "facts"** in the ripple dependency seed, against the project's no-invented-data rule
   (DESIGN.md §15).
5. **Smaller issues:**
   - Two digests on the same day share a chart label, so their bars overlap.
   - "Signals in this digest" counts a cluster routed to two subsidiaries twice.
   - The Ripple and Company Profile tabs make one request per signal.

---

## 13. Housekeeping on `remove-demo-data`

These came up while comparing the branches. They are not differences from `main`, but they should be
fixed on the authoritative branch:

**Config and deployment:**
- Add `CURRENTS_API_KEY`, `MARKETSTACK_API_KEY`, `JINA_API_KEY` (and `FINNHUB_API_KEY`, if kept) to
  `.env.example`, `infra/aca-setup.sh` and the pipeline.
- Remove `OPPORTUNITY_DAILY_AT` from config, `aca-setup.sh` and the pipeline, since it is no longer
  used.

**Docs that no longer match the code:**
- DESIGN.md §4 and §9 still describe "Mark Under Active Evaluation", which has no endpoint now.
- The directory tree in §10 omits the agents and migrations 0007/0008.
- §15 says Ask Radar calls Azure directly, but it uses `thesis_routes()`.
- §16 doesn't describe the dashboard's donut, trend chart, SWOT radar or ripple graph.

**From TODO.md:**
- Run migrations 0004–0008 on PostgreSQL; they have only been tested on SQLite.
