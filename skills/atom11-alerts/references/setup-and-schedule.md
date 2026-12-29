# Setup, delivery and scheduling

## 1. The setup conversation

Setup is a short series of **clickable questions**. The user clicks; they never
type a list back. Ask with the session's question tool: AskUserQuestion in
Claude Code and Cowork, the multiple-choice question tool in claude.ai. The
tool adds its own "Other" box, which is where the user types their own value.
Only when the session has no such tool, print the numbered card
(`alerts_profile.py --card`) and take the reply in words.

`alerts_profile.py --questions STEP` prints each step's questions ready to pass
to the tool: rounds of at most 4 questions with 2-4 options, the suggested
option first and marked "(Recommended)". Pass them as they are (drop the
`limit` key, which only tells you which limit an answer fills). Ask one round,
wait for the answer, then the next.

0. **Account.** `get_my_data_scopes`. More than one and none named → ask which,
   as a clickable question when there are 4 or fewer, otherwise in words. DSP
   advertisers are out of scope.
1. **Topics.** `--questions topics`. One question on one screen, pick any:
   **Whole account** (Recommended; every topic), or one or more of three
   packs: **Budget and spend** (ran out of budget, ad spend and sales moves,
   total sales and TACOS, monthly pacing), **Campaign performance** (over
   target, wasted search terms, CPC jumps, winning search terms, placements,
   recommendations), **Products and delivery** (out-of-stock ads, Buy Box,
   price and rating, organic rank, ads not showing, automation rules). The
   account scorecard and "Working well" are on every page whatever is
   picked. Turn the
   clicks into topic ids with `--topics "<clicked labels>"`. Whole account
   wins over any pack clicked with it.
   **Something else (typed):** match the user's words to the topics that
   cover them and switch those on; say in one line which ones. If part of
   what they typed is not something a topic checks, say so plainly and that
   it is not watched; never pretend it is. Nothing picked and nothing typed →
   ask once more.
2. **Suggestions for this account.** Read `ads_profile_setting` (target ACOS or
   TACOS, currency, timezone) and the account's ad spend and ACOS for the last
   7 complete days. Write `suggestions.json` (below).
3. **Goal.** `--questions goal --suggest suggestions.json` (one screen, four
   questions): ACOS or ROAS, the
   target (the Settings target first, the account's own recent ACOS as the
   alternative, Other to type one), and campaign targets yes or no.
4. **Limits.** The goal round ends with "How do you want to set the alert
   limits?".
   - **Use suggested** → write the account-specific suggestions into the
     profile explicitly, set `"rest_as_suggested": true` for the general
     ones, and ask only what has no suggestion:
     `--questions limits --only-missing --suggest suggestions.json --topics <chosen>`
     (today that is the monthly budget, when pacing is on; work out a suggestion for every money limit, placements included, from the account's last 7 days). The final list in
     step 6 shows every value used.
   - **Set each one** → `--questions limits --suggest suggestions.json
     --topics <chosen>`: one question per limit, with the suggestion, a
     stricter and a looser value, and the typing box.
   A limit with no suggestion offers "I'll type it" and "Skip this alert".
   No value is ever filled in that the user did not click, type or accept.
5. **Delivery.** `--questions delivery`: the Slack channel, then email (one to three addresses, optional).
   The first option of each is **"Enter your channel ID"** / **"Enter your
   email ID"**. Show the options exactly as the script prints them, in that
   order. When the user clicks one of these two, ask for the value in one
   plain line in the chat ("Type your Slack channel name or ID." / "Type the
   email address, or up to three separated by commas.") and wait for it;
   never save the option's own words as the channel or the address. A value
   typed straight into the app's free-text box is taken as given.
6. **Check and run.** Build the profile with `"schedule": {"frequency": "none"}`,
   check it (`--profile`), show the final choices in five short lines, then do
   the first morning run straight away, so the user sees a real page.
7. **Schedule.** After the page is shown, two short rounds:
   - `--questions schedule` → one question: Daily, Daily + weekly view,
     Weekly, or Not now.
     **Daily is always the recommended option**: listed first and the only
     one marked "(Recommended)", for every account. Show the options exactly
     as the script prints them, in that order; never mark Weekly or Daily +
     weekly view as recommended, whatever the account looks like.
   - then `--questions schedule --frequency daily | daily_weekly | weekly`
     for the follow-up that choice needs. **Daily → the time only, never a
     day.** Daily + weekly view → the time, and the day the page also shows
     the last-7-days view. Weekly → the day and the time. Not now → nothing.
   Never ask a question from another choice's list. Write the answer into
   the profile (Daily: `weekly_report` false and no `weekly_day`), check it
   again, and hand over the schedule prompt (section 4). "Not now" → say
   they can ask for the schedule any time.

`suggestions.json`:

```json
{"currency_symbol": "$",
 "target": {"value": "25% ACOS", "why": "your Atom11 Settings target"},
 "target_alternatives": [{"value": "28% ACOS", "why": "your account's ACOS over the last 7 days"}],
 "budget_min_spend": {"value": 297.55, "why": "1% of last week's ad spend of $29,754.81"},
 "move_min_spend": {"value": 100, "why": "about a third of an average campaign day"},
 "acos_min_spend": {"value": 297.55, "why": "1% of last week's ad spend"},
 "waste_min_spend": {"value": 40, "why": "close to the cost of one order"},
 "cpc_min_spend": {"value": 297.55, "why": "1% of last week's ad spend"}}
```

Compute every amount from numbers read in this setup; the reasons say how. No
Settings target → offer the account's last-30-day ACOS as the Recommended
option and say that is what it is.

## 2. The profile

```json
{
  "profile_version": 1,
  "account": {"display_name": "Acme Home | US", "marketplace": "US", "timezone": "America/Los_Angeles"},
  "goal": {"metric": "acos", "target": 0.25, "use_campaign_targets": true},
  "topics": {"budget": true, "spend_sales": true, "acos": true, "not_serving": true,
             "wasted_terms": true, "stock": true, "automation": true,
             "winners": false, "keyword_cpc": false, "pacing": false,
             "total_sales": true, "buy_box": true, "price_rating": true,
             "placement": false, "organic_rank": false, "recommendations": false},
  "limits": {"budget_days_out": 2, "budget_before_hour": 20, "budget_min_spend": 12, "budget_raise_pct": 20,
             "move_pct": 30, "move_min_spend": 12,
             "acos_over_pct": 20, "acos_min_spend": 36, "bid_step_pct": 15,
             "waste_clicks": 15, "waste_min_spend": 12, "low_stock_days": 14,
             "max_alerts": 15, "snooze_days": 7, "wait_days": 7},
  "rest_as_suggested": false,
  "delivery": {"slack_channel": "#amazon-ads", "email": ["team@example.com"], "page_url": null},
  "schedule": {"frequency": "daily", "run_time": "08:30", "weekly_report": true, "weekly_day": "Monday"}
}
```

`schedule.frequency` is `none` until the user picks a schedule, then `daily`
or `weekly` (a weekly run covers the whole last 7 days on `weekly_day`; see
"A weekly run" in `alert-catalog.md`).
`delivery.page_url` is filled after the first publish. Edit the profile for
any later change; never keep a second copy of a setting anywhere else.

## 3. Delivery (Slack and email)

Setup does not wait on connectors.

1. Save the channel name or ID the user gave, as given, and the email
   addresses as a list (`delivery.email`, at most three; `null` for none).
   Both are optional and independent: Slack only, email only, both or none.
2. On every run, look in the session's tools for a Slack connector and an
   email connector (Gmail). Connected → send the message (format below) to
   each destination that is set. The destinations the user chose in setup are
   their go-ahead for every run: send without asking again, and never send
   anywhere else, and never add, guess or copy in another address.
   - **Email is sent, not drafted**, with the connector's send tool, as one
     email to all the saved addresses. It goes from the Gmail account that is
     connected, so say once in setup whose mailbox that is ("the email comes
     from your own Gmail").
   - Subject: `Atom11 alerts: <Account> · <Mon Dec 15> · <N> new`. Body: the
     same text as the Slack message, same order, page link last. Plain text.
   - A connector that can only draft → leave the draft, and say in the recap
     that it is waiting in Drafts and why.
   - **No approval in a scheduled run** needs one setting, said once in
     setup when an address was given: in claude.ai → Settings → Connectors →
     Gmail, set the send tool to "Always allow" (and Slack's send-message
     tool the same). On "Ask every time" an unattended run cannot get a yes:
     it waits or finishes without sending, and the recap says so.
3. Not connected → the page still updates. In the chat, say plainly what to
   connect and how: "Slack isn't connected to Claude, so today's message was
   not sent. Open claude.ai → Settings → Connectors, add Slack and sign in;
   the next run will send it." Say it once per run, then carry on.
4. Slack: look the channel up by the name the user typed. Not found → say so
   and ask for the channel ID once.

### The Slack message (exact format)

```
Atom11 alerts: <Account>
Run <Tue Dec 16> · data through <Mon Dec 15>

Last 7 days (<Dec 9> – <Dec 15>) against the 7 days before:
• Ad spend <amount> (<+/-n%>)
• Ad sales <amount> (<+/-n%>)
• ACOS <n>% (target <n>%, was <n>%)
• Total sales <amount> (<+/-n%>)
• TACOS <n>% (was <n>%)
Yesterday (<Mon Dec 15>, still syncing): spend <amount> · ad sales <amount> · ACOS <n>%

<N> new · <N> still open · <N> cleared

Top priority:
1. <Thing>: <what happened, with the real numbers and the dates>
2. <Second alert>
3. <Third alert>
<N> more on the page.

Open the page to fix or snooze: <page link>
```

- **Real numbers, always.** Every figure is the amount in the account
  currency or the ratio itself; a percentage change is added in brackets,
  never given alone. Ad sales, ad spend, ACOS, total sales and TACOS are all
  in the message, from the page's "How the account did" section.
- **Real dates, always.** The run date, the last day of data, the range of
  each period, and a date inside every alert line ("on Sun Dec 14",
  "Dec 9 – Dec 15"). Never only "yesterday" or "last week".
- **Each alert line** names the thing, what happened, the figures behind it
  and its dates: `Garden hose - SP - Exact: out of budget on 4 of 7 days
  (Dec 9 – Dec 15), by 3 pm, at ACOS 21% against a 25% target; $1,260 ad
  sales in those 7 days.` An alert on something changed inside the wait days
  ends with `Changed <Dec 13>; judge from <Dec 20>.`
- The numbered alerts are the page's "Top priority alerts", the same ones in
  the same order: take them from the list `build_alert_page.py` prints ("Top
  priority, for the Slack message"), never a different pick. Fewer than
  three alerts → list what there is.
- `<N> more on the page.` only when there are more alerts than those listed.
- Plain text, no internal identifiers. The page link is always the last line.
- ROAS replaces ACOS for a ROAS goal. No retail data → leave out the total
  sales and TACOS lines and add `Total sales and TACOS: not available for
  this account.` When total sales end a day earlier than ad data, say their
  dates on that line: `Total sales $41,200 (+6%, Dec 8 – Dec 14)`.
- **A weekly run** has no "Yesterday" line; its header reads `Week <Dec 9> –
  <Dec 15>` in place of "data through".
- "All clear" is only for a run when every switched-on topic was checked.
  If a topic could not be read, or earlier alerts could not be re-checked,
  write `No new alerts, but <N> could not be checked today.` and never "All
  clear".
- A run with no alerts: `All clear: nothing crossed your limits.` in place of
  the Top priority block. The numbers block above it stays.
- A topic that could not be checked adds one line just above the page link:
  `Not checked today: <topic> (<plain reason>).`

## 4. Scheduling

A scheduled run is the same skill run from the saved profile with nobody
there to answer. After the first run:

1. Only after the user picked Daily, Daily + weekly view or Weekly in setup
   step 7. Fill [assets/scheduled-task-prompt.md](../assets/scheduled-task-prompt.md)
   with the checked profile (including `delivery.page_url` and
   `schedule.frequency`) and hand the finished prompt to the user in a code
   block.
   - **The scheduler is the only clock.** The prompt never starts a run and
     carries no run time to obey: the task runs when the scheduler fires.
     The user picked the frequency and time once, in setup; the scheduler
     only has to be set to the same thing.
   - So, **just above the code block**, give the exact settings to choose,
     taken from the line `alerts_profile.py --profile` prints ("Choose this
     in the scheduler: Daily, at 08:30 (America/Los_Angeles)"), worded as:
     "In the scheduler choose: **Daily, 08:30**. These are the same choices
     you just made; the scheduler needs them because it is what starts the
     run." Give the time in the user's own time zone too when it differs
     from the account's.
   - When this session has a tool that creates scheduled tasks, offer to
     create the task with those settings, so the user chooses nothing twice.
   - Whatever the user sets in the scheduler wins, with no conflict: any
     time, any day, daily or weekly, even when it differs from setup. A run
     every day gives daily alerts; a run once a week gives weekly alerts
     (see "The run follows the real schedule" in `alert-catalog.md`). Say
     this in one line, so they know they cannot set it wrong.
2. Say where it goes, for the place they use Claude:
   - **Claude scheduled tasks:** "Scheduled" in the left sidebar → "New
     task"; paste the prompt, pick daily (or weekly and the day) and the run
     time, and leave the folder empty. If this session has a tool that
     creates scheduled tasks, offer to create it for them and do it on their
     yes.
   - **Claude Code routines:** a daily cloud routine with the same prompt and
     the Atom11 connector attached.
   - None of these → a daily calendar reminder that pastes the prompt.
3. The time to recommend is the one picked in setup step 7. Atom11 loads yesterday's data
   overnight; a run at or after 8:30 am account time usually sees a complete
   yesterday. A run that finds yesterday still loading says so and holds its
   move alerts.
4. Say what the schedule depends on:
   - on plans where scheduled tasks run in the cloud, the task runs on time
     with the app closed or the computer asleep. A task tied to a folder on
     the computer runs only while that computer is awake with Claude open, so
     leave the folder empty;
   - the Atom11 connector's tools must be allowed for scheduled runs. A tool
     set to "Always ask" can leave the run waiting or make it finish without
     that tool; set the Atom11 read tools to allowed;
   - the Atom11 connector must stay connected: a scheduled run cannot sign
     in, and a connector unused for about a month needs reconnecting;
   - the Slack and Gmail connectors must stay connected too, with their
     send tools set to "Always allow", or the page updates without the
     message.
5. One schedule per account. Several accounts → several profiles, pages and
   schedules, staggered a few minutes apart.

## 5. Rules inside a scheduled run

1. Start with `alerts_profile.py --profile`. If it fails, reply with its
   message and stop.
2. Exact account match or stop (name the account expected).
3. Never ask a question. Never change the profile. Never widen the topics.
4. Never call `propose_actions`, `confirm_actions` or `cancel_actions`.
5. A failed read marks its topic "not checked"; only a scope or connector
   failure stops the run.
6. Update the page at `delivery.page_url`. If it cannot be updated (deleted,
   no access), publish a new page, put the new link first in the recap, and
   say the alert history started again.
7. Send the message only to the profile's destinations, in the format above.
   A destination whose connector is missing gets one line in the recap saying
   what to connect; the run still succeeds.
8. End with the recap from the skill's step 13.

## 6. Troubleshooting

- *Connector says unauthenticated:* the owner reconnects Atom11 in claude.ai
  Settings → Connectors.
- *Account name not found:* the display name in the profile must match the
  connector exactly; a renamed account needs a profile update.
- *"Data still loading" most mornings:* move the run later.
- *Too many alerts:* raise the limits or lower `max_alerts`; snooze the ones
  that are known and accepted.
- *Budget topic "not checked":* the account has no intraday budget data in
  Atom11.
- *Snooze button missing:* the page was published without its database, or
  the viewer has view-only access.
