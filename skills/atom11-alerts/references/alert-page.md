# Alert page guide

How a morning run becomes one HTML page: the document Claude writes, the
checks the scripts add, how it is published, and what the page stores.

## 1. The alerts document (`alerts.json`)

```json
{
  "account": {"display_name": "<exact display_name from get_my_data_scopes>",
              "marketplace": "US", "currency": "USD", "scope_type": "ads_profile"},
  "window": {"start": "2026-11-02", "end": "2026-11-29", "latest_complete_date": "2026-11-29"},
  "prepared": "2026-11-30",
  "periods": [
    {"label": "Yesterday", "start": "2026-11-29", "end": "2026-11-29", "note": "Jumps and drops; still syncing"},
    {"label": "Day before", "start": "2026-11-28", "end": "2026-11-28", "note": "Jumps and drops, settled"},
    {"label": "Last 7 days", "start": "2026-11-23", "end": "2026-11-29", "note": "Budget, over target, stock"},
    {"label": "7 days before", "start": "2026-11-16", "end": "2026-11-22", "note": "Comparison"},
    {"label": "Last 14 days", "start": "2026-11-16", "end": "2026-11-29", "note": "Search terms"}],
  "summary": ["Up to five short lines: the decisions for today, biggest first."],
  "sections": [
    {"title": "What was checked", "sources": ["ads_profile_setting (complete, 1 of 1 rows)"], "blocks": [
      {"type": "bullets", "items": ["Goal: ACOS, target 25%. Campaign targets used where set.",
                                    "Topics on: budget, spend and sales, over target, stock, wasted search terms."]},
      {"type": "table", "columns": ["Limit", "Value"], "rows": [["Ran out of budget on at least", "2 of 7 days"]]}]},
    {"title": "Campaigns that ran out of budget",
     "sources": ["ads_hourly_budget_usage, Nov 23 – Nov 29 2026 (complete, 41 of 41 rows)"], "blocks": [
      {"type": "table", "columns": ["Campaign", "Days out", "Earliest", "ACOS", "Target"], "align": ["l", "r", "r", "r", "r"],
       "rows": [["Garden hose - SP - Exact", "4 of 7", "3 pm", "21%", "25%"]]},
      {"type": "changes", "title": "Alerts", "ids": ["A1"]}]}
  ],
  "categories": ["Budget", "Spend and sales", "Total sales", "Over target", "Placements", "Not showing ads", "Search terms", "Stock", "Buy Box", "Price and rating", "Organic rank", "Automation", "Recommendations"],
  "changes": [
    {"id": "A1", "category": "Budget", "decision": "Raise budget",
     "alert": {"topic": "budget", "subject": "<campaign_ref>", "severity": "high"},
     "entity": "Garden hose - SP - Exact", "tags": ["Sponsored Products"],
     "current": "$40.00", "proposed": "$48.00", "change_note": "+$8.00 · +20%",
     "why": "Ran out of budget on 4 of the last 7 days, yesterday at 3 pm, while inside its 25% target (ACOS 21%).",
     "details": {"evidence_window": "...", "expected_benefit": "...", "risk": "...", "rollback": "..."},
     "action": {"family_id": "campaign_budget_change", "ad_type": "SP",
                "rule_match": {"campaign_ref": "<campaign_ref>", "portfolio_ref": "<portfolio_ref>"},
                "payload": {"items": [{"entity_id": "<campaign_ref>", "budget": 48.0}]},
                "report_before": {"<campaign_ref>": "40.00"}}},
    {"id": "A2", "category": "Stock", "decision": "Reorder",
     "alert": {"topic": "stock", "subject": "<campaign_ref>|B0EXAMPLE1", "severity": "medium"},
     "entity": "50 ft hose (B0EXAMPLE1)", "why": "9 days of stock left; ads still running in 2 campaigns.",
     "manual_kind": "yourself", "manual_reason": "Reorder this product in Seller Central."}
  ]
}
```

Rules:

- `account.display_name` and `marketplace` match `get_my_data_scopes` exactly.
  The page finds the account by them at click time. Never write a `scope_id`.
- **Every alert is one entry in `changes`**, with or without a fix.
  With a fix Atom11 can apply → `action`. Without → `manual_kind` and
  `manual_reason` (next list).
- **`manual_kind` picks the label shown in place of the button.** The page
  never says "No button". Choose the one that is true:

  | `manual_kind` | Label on the card | Use it when | `manual_reason` says |
  |---|---|---|---|
  | `yourself` | Do this yourself | The work is outside Atom11: stock, listing, pricing, creative, payment, Seller Central | where to do it and what to do |
  | `steps` | Needs a few steps | Atom11 can do it, but not in one click: a rule edit, a new campaign, an irreversible change, several things that must move together | the steps in order, and "ask Claude in chat to prepare it" |
  | `info` | For your information | The alert explains what happened and there is nothing to change | what to keep an eye on |
  | `not_ready` | Fix not ready | A fix exists in Atom11 but could not be worked out today: data was late, the driver was unclear, the references were not read | exactly what was missing |

  Never use `yourself` for something Atom11 can do, and never use `info` to
  hide a fix that was not worked out.
- `alert.amount` is the money at stake worked out for `severity` (a plain
  number). Inside each severity the biggest amount comes first, so the
  `max_alerts` cut drops the smallest alerts. Leave it out only when the topic
  has no money figure.
- `alert.subject` is the stable reference of the thing the alert is about.
  It is how tomorrow's run knows it is the same alert. It never reaches the
  page: `alerts_state.py` turns it into a short key.
- One alert per thing per topic. Two findings on the same campaign in the
  same topic go in one card.
- Put each topic's alerts in a `changes` block right under that topic's
  table. Each id goes in one block only.
- **Every section needs `sources`**: dataset, dates, and whether the read was
  complete (`"…(complete, 41 of 41 rows)"`). The builder refuses a section
  without them.
- **Absence sentences need proof**: a block saying nothing was found carries
  `"evidence": {"source", "rows_read", "total_count", "population"}` with
  `rows_read == total_count`, or it says "not checked".
- **`periods` is required**: every date range this run judged alerts on,
  with real dates and what each is used for. The builder shows them as
  "Dates this page covers" and refuses a page without them. `window.end` is
  the last day read (yesterday in the account timezone); one period must end
  on it. A weekly run lists the week and the week before; add the retail
  period when its dates differ from the ad dates.
- **Dates in every alert.** `why` names the dates it is about, never only
  "yesterday" or "last week": "on Sun Nov 29", "Nov 23 – Nov 29". Table
  column headers carry dates too ("Nov 23 – Nov 29", not "Last 7 days"
  alone).
- **Short points, simple words.** Write `why`, `manual_reason` and every
  note as short sentences, one fact in each, at most about 15 words. The
  builder shows two or more sentences as a bullet list, one sentence per
  point, so never join facts with "and", "while", ";" or a dash to make one
  long sentence. Order: what happened → the numbers and dates → why it
  matters → what to do. Use everyday words ("ran out of budget", "costs more
  per click"), no jargon, no internal names. Example: "Ran out of budget on 4
  of the last 7 days (Dec 9 – Dec 15). It stopped at about 3 pm each day.
  ACOS is 21%, inside the 25% target. A higher budget should bring more
  sales at the same cost."
- **Numbers, not only percentages.** `why` gives the real figures behind a
  move: "$1,840 against a usual $2,790 (−34%)", "ACOS 36% against a 25%
  target on $420 spend". A percentage on its own is not enough to act on.
- **`recently_changed`** on an alert that has no button, when the thing it is
  about (a campaign, a keyword, an automation rule) was changed inside the
  wait days: `{"date": "2026-11-27", "by": "you" | "the automation rule
  “<name>”", "what": "budget $40 → $48"}`. The card then says "Changed
  recently. Wait until <date>…" and the alert gives up its place in Top
  priority to alerts that can be acted on. Alerts with a button get this
  from `check_rule_coverage.py`; never write it for them.
- **Top priority alerts** is added by the builder at the top of the page:
  the three alerts with the most at stake (severity, then money), each with
  its reason and a link to its full card. The cards themselves stay in their
  topic sections. Something changed in the last days is waiting, so it is
  listed only when there are not enough other alerts. Nothing to write for
  it; `build_alert_page.py` prints the final list, and the Slack message
  lists exactly those.
- Section order every day: **How the account did** (tiles and the
  yesterday / last 7 days table), **Working well**, **What was checked** (the
  goal, the target, the topics on, and a table of every limit used), then one
  section per switched-on topic. The first two are always on; see
  `alert-catalog.md`.
- Block types: `changes`, `paragraph`, `bullets`, `table`, `callout` (tone
  info/warn/bad/ok), `tiles`. All text is plain.
- `"not_checked_topics": ["wasted_terms"]` lists the topic ids whose reads
  failed or whose data was too old today. Write it every run (empty when all
  were checked). `alerts_state.py` keeps those topics' earlier alerts open
  and lists them as "Could not be checked today" in place of "Cleared". A
  topic in this list has no alerts in `changes`.
- A fix whose rule check or recent-change check came back "unknown" gets no
  button: the page shows "Fix not ready" with the reason. Nothing to write
  for this; the builder does it from `rule_check` and `recent_change`.
- A budget fix whose portfolio budget check came back "unknown" is held the
  same way.
- A day with no alerts has `"changes": []`. The page then says "All clear"
  and still shows what was checked.

## 2. Fix data for each alert

1. `get_action_capabilities` once; use only families without a
   `blocked_reason`. When the call itself is refused (the account is paused,
   the connection is read-only, or it is not a Sponsored Ads account), build
   the page with **no** buttons: every fix becomes `manual_kind:
   "not_ready"` with Atom11's own reason in plain words ("This account is
   paused, so changes cannot be made from this page. Contact Atom11 to resume
   it."). Say it once in the summary and once in the Slack message, above the
   page link. The alerts themselves still run: reads work on a paused
   account.
2. `get_action_schema` for each family used; save keyed by `family_id` as
   `schemas.json`.
3. Build `payload` exactly to `payload_schema`, from the references the reads
   returned. Do not round or clamp a value to fit a bound: change the
   recommendation, or drop the button and say why.
4. `report_before` maps each entity reference to the value this run saw. The
   page compares it with Atom11's value at click time.
5. One entity per alert.

Families that never get a button here (use `manual_kind: "steps"` when Atom11
can do it from chat, `"yourself"` when it is outside Atom11): `undo`,
`campaign_create`, every rule set-up family (create, clone, edit, delete, run
now, refresh, dayparting rule create / schedule edit / campaigns / defaults
sync), any family with `irreversible: true`, and anything outside Atom11
(stock, listing, creative, pricing, DSP). Rule-level pause/remove buttons are
not offered on the alerts page.

## 3. Automation and recent-change reads

Do these after the alerts are known, before the scripts. Reads only. Save
each answer unchanged with its `columns` and page info.

- `automation_rule`: columns `rule_ref, rule, rule_kind, rule_subkind, status,
  deleted, active_start_date, active_end_date, conflict_kind`, grain
  `["rule_ref"]`, page_size 500 → `rules.json`.
- `automation_campaign_rule`: columns `campaign, campaign_ref, rule, rule_ref,
  rule_kind, rule_label, changed_field, rule_status`, grain `["campaign_ref",
  "rule_ref"]`, filters `rule_status eq ENABLED` and `campaign_ref in [every
  campaign the fixes touch]`, every page → `campaign_rules.json`.
- Budget fixes only: `ads_portfolio_setting`, columns `portfolio,
  portfolio_ref, budget_amount, budget_policy, within_budget`, grain
  `["portfolio_ref"]` → `portfolios.json`.
- `automation_activity`, grain `["event_ref"]`, the last `wait_days` through
  today, `allow_partial: true`, filter `campaign_ref in [...]`, every page:
  1. manual: `action_source eq manual`; columns `event_ref,
     event_timestamp_utc, date_day, action_source, action_kind, campaign_ref,
     object, object_ref, previous_value, new_value, run_status` →
     `history_manual.json`;
  2. rules: `action_source eq rule` and `rule_ref not_in [every dayparting
     rule_ref from rules.json]`; same columns plus `rule, rule_ref, rule_kind,
     reverted`, without `run_status` → `history_rules.json`. Exclude
     dayparting by `rule_ref`; a `rule_kind` filter is ignored and returns
     hourly rows by the hundred thousand.
- Give every fix `action.rule_match`: `campaign_ref`, plus `target_ref` for
  keyword or target fixes, `text` for negatives and keyword adds,
  `portfolio_ref` for budget fixes.
- **Dayparting.** A bid or budget fix on a campaign in a live dayparting rule:
  ADAPTIVE → the normal family, with the value wanted at 1x. OVERRIDE → the
  base-value family (`dayparting_default_keyword_bid`,
  `dayparting_default_target_bid`, `dayparting_default_budget`). The script
  refuses the wrong one.

`check_rule_coverage.py` then writes, per fix: **Covered by automation rule**
(a live rule already manages that setting: no button), a **Dayparting** note
(button kept), **Portfolio budget used up** (no button), or **Wait until
<date>** (changed in the last `wait_days` by a person or a rule: no button).
In the alert's `why`, say the alert is real but on hold, and why. Do not
recommend the change anyway.

## 4. The fixes file (`fixes.json`)

For the "Fixes made recently" section. Read `automation_activity` for the
last 14 days on the campaigns today's alerts are about (manual and rule
changes, dayparting excluded as above). For each change old enough to judge
(`wait_days` or more), read the same metric for the equal number of days
before and after it, on that campaign, keyword or target.

```json
{"sources": ["automation_activity, Nov 16 – Nov 29 2026 (complete, 12 of 12 rows)"],
 "fixes": [
  {"entity": "garden hose 50 ft (keyword)", "what": "Bid $1.85 → $1.48", "by": "You",
   "changed_on": "2026-11-27"},
  {"entity": "Planter - SP - Auto", "what": "Daily budget $30 → $36", "by": "Rule “Raise winners”",
   "changed_on": "2026-11-18", "metric": "ACOS", "lower_is_better": true,
   "metric_before": 0.31, "metric_after": 0.24, "before_text": "31%", "after_text": "24%"}]}
```

- Leave `metric_before` / `metric_after` out for changes younger than
  `wait_days`; the script writes "Too early to judge" and the date to look
  again. Never fill them from a guess.
- `by`: "You" for a manual change, the rule name for a rule.
- No changes in 14 days → `"fixes": []` and an `empty_text` backed by a full
  read.

## 5. Memory: what the page stores

The page keeps a small database. Atom11 stays the source of truth for every
number; the database holds only what Atom11 cannot know.

| Record | Written by | Holds |
|---|---|---|
| `state/alerts` (one document) | Claude, at the end of each run | For each open alert: its key, the day it was first seen, its name and topic. Plus the last run date. |
| `snoozes/<key>` (one per snooze) | The page, when someone clicks Snooze | The date the snooze ends, the alert's name and topic. |
| `baselines/<name>` (optional) | Claude, when a check needs long history | Small totals from a long read, with the date computed and the last day covered. |

`alerts_state.py` uses them to mark each alert **New today** or **Open N
days**, to list alerts that **cleared**, and to move snoozed alerts to the
Snoozed list. Its `--state-out` file is what gets saved back.

- Read as much history as a check needs: a year for seasonality, the month
  for pacing, four weeks for the same weekdays. There is no fixed window.
- A long read that does not change day to day (monthly totals for the last
  12 months, last year's same week) may be kept as a small summary in the
  collection `baselines` (one document per summary: `{"computed_on", "through",
  "rows": [...]}`), refreshed when its month ends or when a check needs a newer
  one. Totals only, never row-by-row history; Atom11 stays the source of
  truth and a single quick query can always be re-run instead.
- No page link yet (first run) → write `{}` to `state.json` so alerts start
  as new. No database tool in the session → leave `--state` out; the page
  says it has no history.
- The state for one account never serves another. The script refuses it.

## 6. Build and publish

```bash
python3 "$SKILL_DIR/scripts/build_alert_page.py" --input alerts.json --schemas schemas.json \
    --output /mnt/user-data/outputs/<account-slug>-alerts.html --server "<Atom11 connector display name>"
```

`--mode preview_only` builds a page whose buttons preview and cancel but
cannot apply; use it only when the user asks. `--demo` is for sample pages.

Publish as an HTML Artifact with exactly these capabilities (the server name
is the Atom11 connector's display name in this session, the same text passed
to `--server`):

```json
{"mcp": {"servers": [{"server": "Atom11 MCP", "tools": [
   "get_my_data_scopes", "get_action_capabilities",
   "propose_actions", "confirm_actions", "cancel_actions"]}]},
 "db": {}, "user": {}}
```

- **First run:** publish a new Artifact; put its link in the profile as
  `delivery.page_url`.
- **Later runs:** update that same Artifact, so the link in Slack and
  bookmarks never changes, and the database stays with it.
- If the surface cannot declare `db`, publish with `mcp` only and say the page
  has no memory. If it cannot declare `mcp` either, publish the plain page and
  say the buttons are switched off.

## 7. What the page does

- **Take action**: finds the account by name, asks Atom11 for a preview of
  that one fix, shows current value, new value and every warning (warnings
  need a tick), and applies only on Yes. Undo is offered while the page stays
  open; after that the page shows a code to give Claude in chat.
- **Snooze**: saves one snooze record. Nothing changes in Atom11 or on
  Amazon. Clicking again removes it. People with view-only access to the
  page cannot snooze.
- The page never confirms without a click, never batches, never retries a
  write, and pauses every button when an outcome is unknown.
