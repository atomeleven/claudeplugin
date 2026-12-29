---
name: atom11-alerts
description: "A morning alert page for your Amazon Ads account, with buttons to fix what it finds. Ask to set up daily or weekly alerts, or to be told when something goes wrong in the account, and name the account. Setup is click-through: choose the whole account or parts of it (budget and spend, campaign performance, products and delivery: out-of-budget campaigns, spend and sales moves, total sales and TACOS, campaigns over target, wasted search terms, placements, stock, Buy Box, price and rating, automation rules), then your target and limits with suggested values, then Slack and email. It runs the first page, then asks daily or weekly and gives you a ready prompt to schedule it. Every morning it reads yesterday's data and updates one page: how the account did, what is working well, what is new, what is still open, what cleared, and what happened to fixes you made. Each fix has a Take action button; nothing changes until you click Yes. Snooze hides an alert. Not live: data is about a day behind. Not for DSP."
---

# Atom11 Alerts

One page per account, updated every morning: what needs attention, why, and a
button to fix it. Three kinds of run:

| Run | When | What happens |
|---|---|---|
| **Setup** | The user asks for alerts and no profile exists | Clickable questions (topics, goal, limits, Slack channel, email), save the profile, do the first run, ask daily or weekly, hand over the schedule prompt |
| **Morning run** | A scheduled prompt carrying a profile, or "run my alerts" | No questions. Read, build, publish to the same page, send the message |
| **Follow-up in chat** | "fix 2", "why is this flagged", "change my limits" | Answer from the page's data; changes go through the approved action workflow |

## Rules that win over everything else

1. **The result is one published HTML Artifact page** built by
   `scripts/build_alert_page.py`. Never a Claude Doc, a chat-only answer, Word,
   PDF, Markdown or a hand-written page: those cannot run the buttons. If the
   Artifact tool is missing, build the file, hand it over, and say the buttons
   and the alert memory need claude.ai's Artifact publishing.
2. **Read first, write after.** Every number, name, date and claim comes from
   a tool result in this run, or from a skill script run on saved answers.
   Never estimate, never reuse a number from an earlier run, never say "about".
3. **No "none" without the whole population.** "No campaign ran out of budget"
   needs proof that every page was read (`rows == total_count`). Otherwise
   write "not checked". The builder refuses unproven absence sentences.
4. **Atom11 data is about a day behind.** This is a morning report on
   yesterday, never a live alert. Say "ran out of budget at 3 pm yesterday",
   never "is out of budget now". Do not promise same-hour alerts.
5. **Nothing is assumed.** The goal metric, target and every limit come from
   the profile the user approved. `scripts/alerts_profile.py` refuses a profile
   with a missing target or limit. Platform facts (Amazon caps, Atom11
   large-change lines) are facts, not settings.
6. **Claude never changes the account while building.** No `propose_actions`,
   `confirm_actions` or `cancel_actions` call in a setup or morning run. The
   buttons are the human's own controls: a click asks for one preview, Yes
   applies exactly that preview.
7. **An alert without a real fix still gets shown, with a plain label in
   place of the button**: Do this yourself, Needs a few steps, For your
   information, or Fix not ready (`manual_kind` in `alert-page.md`). The page
   never says "No button". Never invent a fix to fill a button. Never recommend a change that a rule already
   makes or that was changed in the last days: the page shows "Covered by
   automation rule" or "Wait until <date>" in place of the button.
8. **Fewer, better alerts.** Show at most `max_alerts`, biggest money first. A
   quiet day is a short "All clear" page, not padded findings.
9. Visible text never carries scope, entity reference, trace or interaction
   identifiers. Use names.

## Setup run

Read [references/setup-and-schedule.md](references/setup-and-schedule.md) first.
Setup is clickable: every choice is a question with options the user clicks
(the session's question tool; its "Other" box is where they type their own
value). `scripts/alerts_profile.py --questions <step>` prints each step's
questions ready to ask. Never ask the user to type back a list.

1. **Account** → which one, if more than one.
2. **Topics** → one question, pick any: Whole account (Recommended), Budget
   and spend, Campaign performance, Products and delivery, or type something
   specific in the tool's own box.
3. **Goal** → ACOS or ROAS, the target (Settings target first), campaign
   targets yes or no, and "Use suggested limits" or "Set each one". Read the
   account's settings and last 7 days first, so the options are this
   account's numbers (`suggestions.json`).
4. **Limits** → with "Use suggested", ask only the ones that have no
   suggestion; with "Set each one", every limit of the chosen topics. Nothing
   is filled in that the user did not click, type or accept.
5. **Slack channel, then email** → channel name or ID, and one to three
   email addresses: "Enter your channel ID" / "Enter your email ID" (then
   ask for the value in chat), or "No" / "Add it later".
   Connectors are not checked here; each run checks them and, when one is
   missing, says in the chat what to connect.
6. **First run** → check the profile and build the first page now.
7. **Schedule** → Daily, Daily + weekly view, Weekly or Not now; then only
   what that choice needs (Daily: the time, never a day).
   Then hand over the schedule prompt built from
   [assets/scheduled-task-prompt.md](assets/scheduled-task-prompt.md) and say
   where to paste it, with the exact scheduler settings to choose above it
   (the scheduler is the only clock; the prompt carries no run time).

When the session has no question tool, fall back to the numbered card
(`alerts_profile.py --card`).

## Morning run

Find the skill folder once:
`SKILL_DIR=$(dirname "$(dirname "$(find /mnt/skills -path '*atom11-alerts/scripts/build_alert_page.py' | head -1)")")`,
then read [references/alert-catalog.md](references/alert-catalog.md),
[references/alert-page.md](references/alert-page.md) and
[references/atom11-mcp-contract.md](references/atom11-mcp-contract.md).
Work in `/home/claude/alerts/`.

1. **Profile.** Save the profile to `profile.json` and run
   `alerts_profile.py --profile profile.json --output checked.json`. If it
   fails in a scheduled run, deliver its message and stop.
2. **Account.** `get_my_data_scopes`; take the scope whose display name and
   marketplace equal the profile's exactly. No exact match → stop and name the
   account that was expected. Never pick a near match.
3. **Dates.** Today and yesterday in the account timezone. A daily run
   covers data through yesterday; a weekly run covers the 7 days ending
   yesterday. Write every range used into `periods` with real dates; alerts
   and the Slack message name dates, never only "yesterday". Windows are fixed
   by the catalog (yesterday, last 7 days, last 14 days, same weekdays of the
   last 4 weeks). Read `freshness[].complete_through` on the first dated
   answer: if yesterday is not complete, keep going with `allow_partial`,
   mark the affected topics "data still loading" and do not raise move or drop
   alerts from a partial day. When an answer carries `recent_data_note`,
   follow "Yesterday is still filling in" in the catalog.
4. **Memory.** If the page link is known and this session has the page
   database tool (named `ArtifactData`, `db_get` / `db_list` / `db_write`, or
   the Artifact tool's `read_db`, depending on the app): get
   document `state/alerts` → `state.json`, list collection `snoozes` →
   `snoozes.json`. First run with a database → write `{}` to `state.json`. No
   database tool → no `--state` (the page then says it has no history).
5. **Reads.** For each switched-on topic, run the reads in the catalog. Reads
   only. Ask only for the columns a check uses and filter in the query, not after it
   (smaller answers, fewer tokens). Save every answer unchanged with its
   `columns` and page info: `query_data` rows are arrays in `columns` order. A failed read marks
   that topic "not checked" with the plain reason and adds its id to
   `not_checked_topics`, so its open alerts are not counted as cleared; the
   run continues. A weekly run uses the weekly windows in the catalog.
6. **Alerts.** Apply the profile's limits exactly as the catalog says. Write
   `alerts.json` (shape in `alert-page.md`): first the two always-on
   sections, "How the account did" and "Working well", then "What was
   checked", then one section per topic that was
   checked, its table, and a `changes` block with that topic's alerts right
   under the table. A topic with no alert keeps its section with one line
   saying what was checked and that nothing crossed the limit.
7. **Fix data.** For alerts with a fix Atom11 can apply:
   `get_action_capabilities` once, `get_action_schema` per family →
   `schemas.json`. Build each payload exactly to its schema.
8. **Rules and recent changes (required).** Do the reads in "Automation and
   recent-change reads" of `alert-page.md`, then run, in this order:
   - `python3 "$SKILL_DIR/scripts/alerts_state.py" --alerts alerts.json --today <today> [--state state.json] [--snoozes snoozes.json] --fixes fixes.json --snooze-days <n> --wait-days <n> --max-alerts <n> --output alerts.json --state-out new_state.json`
   - `python3 "$SKILL_DIR/scripts/check_rule_coverage.py" --report alerts.json --rules rules.json --campaign-rules campaign_rules.json --portfolios portfolios.json --history history_manual.json history_rules.json --wait-days <n> --today <today>`
   Never write `alert.key`, `alert.status`, `rule_check` or `recent_change` by
   hand.
9. **Build.**
   `python3 "$SKILL_DIR/scripts/build_alert_page.py" --input alerts.json --schemas schemas.json --output /mnt/user-data/outputs/<account-slug>-alerts.html --server "<Atom11 connector display name>"`.
   "Not built" → fix `alerts.json` and run again. Never hand-edit the HTML.
   Keep the same file name every day (letters, digits and `-` only).
10. **Publish to the same page.** First run: publish a new Artifact. Later
    runs: update the page at the profile's `page_url`, so the link never
    changes. Declare exactly these capabilities (see `alert-page.md`): `mcp`
    with the five Atom11 tools, `db`, `user`.
11. **Save the memory.** Write `new_state.json` to document `state/alerts`.
    Delete snooze records whose date has passed. Skip when there is no
    database tool.
12. **Send the message** to the profile's Slack channel and email addresses, using the
    exact format in `setup-and-schedule.md`. A missing connector is reported
    in the recap; it never stops the run.
13. **Recap in chat**, at most ~10 short lines: the page link, counts (new,
    still open, cleared, snoozed), the top three alerts in one line each, any
    topic not checked and why, and where the message was sent.

## The fix follow-up ("you changed this 3 days ago")

Every morning the page carries a **Fixes made recently** section, built by
`alerts_state.py --fixes`. It lists bid, budget and status changes of the last
14 days on the things alerts are about, made by a person or by a rule, and
judges each one only when it is old enough:

- younger than `wait_days` → "Too early to judge: 3 of 7 days. Look again
  from <date>." No verdict, no new recommendation on the same setting.
- old enough → the same metric for the equal number of days before and after
  the change, both read from Atom11: "Improved", "About the same" or "Got
  worse. Worth another look."

Never say a change "caused" a result. The verdict words come from the script.

## Follow-up in chat

- **"Fix 2" / "apply the budget one".** The button on the page is the fast
  way. If the user wants it done from chat, follow
  [references/approved-actions.md](references/approved-actions.md): full
  server preview, every warning, ended turn, a new human reply approving
  exactly that proposal.
- **"Change my limits" / "add a topic" / "stop the Slack message".** Edit the
  profile, check it, show what changed, and give the updated schedule prompt.
  The page and its memory stay the same.
- **"Why is this flagged?"** Answer from the saved reads of that run, or
  re-read. Do not guess.
- **Undo after the page was closed.** The page shows the applied change's
  code; prepare an `undo` proposal with it through the approved action
  workflow.

## Completion check

Before delivering a setup or a morning run, confirm:

- The profile passed `alerts_profile.py`; the goal target and every limit came
  from the user or a suggestion the user accepted, and the page's scope
  section shows the values used.
- The result is a published Artifact page built by `build_alert_page.py`, at
  the same link as before when a link existed.
- Every switched-on topic has a section: its alerts, or "nothing crossed the
  limit" with proof of a full read, or "not checked" with the reason.
- `alerts_state.py` and `check_rule_coverage.py` both ran; no key, status,
  `rule_check` or `recent_change` was written by hand.
- Alerts covered by a rule or changed inside `wait_days` show that instead of
  a button; dayparted bids and budgets use the right family.
- No `propose_actions`, `confirm_actions` or `cancel_actions` call was made.
- A partial yesterday is labelled; no move or drop alert came from it.
- The new state was saved, or the user was told the page has no memory.
- The message went only to the destinations in the profile, in the agreed
  format, or the recap says why it did not go.
- Setup only: every choice came from a clicked option or the user's own
  typed value; the schedule (daily, weekly or not now) was the user's pick;
  the schedule prompt was handed over with the checked profile and the page
  link in it, and the user was told the schedule needs the
  Atom11 connector to stay connected.
