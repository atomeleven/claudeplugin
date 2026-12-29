# Alert catalog

What each topic reads, when it raises an alert, and what fix it may offer.
Names of limits are the ones in the profile (`limits.<name>`). Sources were
reviewed against the Atom11 catalog on 2026-12-16; **confirm every dataset
schema and recipe card at run time** (`search_data_catalog`, `get_data_schema`)
and use only columns, grains and filters they list. If a source is not
available for the account, mark the topic "not checked" and say why.

Windows, all in the account timezone, all ending yesterday (Y):

| Name | Days |
|---|---|
| Yesterday | Y |
| Last 7 | Y−6 … Y |
| Previous 7 | Y−13 … Y−7 |
| Last 14 | Y−13 … Y |
| Same weekdays | Y−7, Y−14, Y−21, Y−28 |
| Day before | Y−1 (settled; judged every run) |

**Read enough history for the checks you run.** The reads below give the
start day each check needs; never compare against a day that was not read.

| Check | Days to read |
|---|---|
| Daily account comparison (Y and Y−1 against their same weekdays) | Y−29 … Y (30 days) |
| Daily campaign comparison (Y and Y−1 against the 7 days before each) | Y−8 … Y (9 days) |
| Weekly run, each of the last 7 days against its same weekdays | Y−34 … Y (35 days) |
| Retail, two 7-day periods with traffic up to 2 days late | Y−15 … Y (16 days) |

**Check freshness before trusting a topic.** Every dated answer lists
`freshness[].complete_through` per source. If any source a topic needs is
complete only to a date more than 2 days before Y (for example keyword data
that stopped weeks ago), the topic is "not checked: data is complete only
through <date>". An empty result from old data is never "nothing found". A
fix that needs an old source (a keyword bid, a negative) gets
`manual_kind: "not_ready"`, with that reason.

**Yesterday is still filling in.** A read whose window ends yesterday carries
`recent_data_note`: Amazon keeps adding to that day through today's syncs.
When it is present, put one `info` callout in "What was checked" ("Yesterday's
figures are still syncing from Amazon and can rise.") and:

- a **drop** seen only in yesterday's numbers (spend, sales, orders) is not an
  alert yet; show it in the table as "still syncing". A **rise** can be
  alerted, since the number can only go up.
- **every run also judges the day before yesterday (Y−1)**, which has settled
  by now, with the same rules and limits as yesterday: against its own Same
  weekdays for the account, against the 7 days before it for a campaign. A
  drop on Y−1 is alerted today, dated ("Sales fell 34% on Tuesday Dec 9").
  This is how a drop held back yesterday is never lost. If Y−1 was already
  alerted yesterday as a rise, it is the same alert (same subject), still
  open.
- 7-day and 14-day checks stay as they are; one soft day does not move them
  much. Say "yesterday still syncing" beside a yesterday figure you quote.

**A source that stopped is not stale.** When an answer lists a source under
`inactive_sources` (an ad type the account no longer runs), that type has "no
recent activity": the topic is checked for the other ad types and the section
says which type shows nothing recent. Use "not checked" only for a source
still listed in `freshness` with an old `complete_through`.

**Keep reads small.** Totals come from `"summarize": true`, not from paging.
Long history (a year of months for seasonality, the same week last year
through `previous_range`) is read by week or month, never by day. See
`atom11-mcp-contract.md`.

Every alert carries `alert.topic` (the topic id below), `alert.subject` (the
stable reference named below) and `alert.severity`.

## Something changed recently: wait, do not judge

A bid, budget, status or rule that was changed inside `wait_days` has not had
time to show its effect. Read the change history every run (`alert-page.md`,
"Automation and recent-change reads") and, for each alert:

- **With a button** → `check_rule_coverage.py` replaces the button with "Wait
  until <date>". Nothing to do by hand.
- **Without a button** (a move, a rule that looks stuck, a placement, a
  campaign over target with no clear driver) → add `recently_changed` with
  the date, who changed it and what changed. The card says "Changed recently.
  Wait until <date>".
- **Never call a recent change a failure.** No "still over target" or "the
  rule is not working" inside the wait days: say what was changed, on which
  date, and the date it can be judged. The verdict belongs to "Fixes made
  recently", which says "Too early to judge" until then.
- An automation rule created or edited inside `wait_days` is never alerted as
  stuck; it goes in the rules table as "changed on <date>, judge from <date>".

## Severity (how alerts are ranked)

Work out the **money at stake** for each alert, from data read in this run,
and compare it with the account's Last 7 ad spend:

- **high**: 5% or more of Last 7 ad spend; or ads running on a product with
  zero stock; or a switched-on campaign in the top 10 by Last 7 spend that is
  not showing ads.
- **medium**: 1% to under 5%.
- **low**: under 1%.

Money at stake per topic: budget = the campaign's Last 7 ad sales ÷ 7 × the
share of the day it was out of budget; spend_sales = the size of the move;
acos = Last 7 spend above what the target allows; wasted_terms = the term's
Last 14 spend; stock = Last 7 spend on the affected ads; keyword_cpc = extra
cost (CPC rise × Last 7 clicks); pacing = the gap against pace; total_sales =
the size of the move in total sales; buy_box and price_rating = the product's
Last 7 ad spend; placement = that placement's Last 7 spend above what the
target allows; organic_rank and recommendations have no money figure (leave
`alert.amount` out; severity `low`, or `medium` when the product is in the
top 10 by Last 7 ad spend). Write the
computed amount and what it is in the alert's `why` ("$310 of last week's
spend was above target"), never a rounded guess.

## How the account did (always on)

Not a selectable topic and never an alert. It is the first section of the
page, every day: the numbers an advertiser opens the ad console to see.

- **Read 1** `ads_dashboard_period_comparison`, account totals, Last 7 against
  Previous 7: ad spend, ad sales, ACOS, ROAS, orders, clicks, impressions,
  CTR, CPC, conversion rate. One read gives both periods and the change.
- **Read 2** `ads_campaign` account total for Yesterday (same measures, with
  `"summarize": true` when a grain is used). Yesterday is still syncing: label
  it so, and never colour a yesterday drop as bad.
- **Read 3** `ads_campaign` grouped by ad type (Sponsored Products, Brands,
  Display) for Last 7: spend, sales, ACOS.
- **Read 4** when the scope has retail data: `retail_sales` by day for
  Y−15 … Y (total sales, units). Total sales usually end a day earlier than
  ad data, so the total sales and TACOS tiles cover the latest 7 complete
  retail days and say their dates in the note; TACOS divides the ad spend of
  exactly those days by their total sales. See "Retail data runs a day
  later" under `total_sales`.
- **Show** one `tiles` block (Ad spend, Ad sales, ACOS or ROAS against the
  goal target, Orders, Total sales, TACOS), each tile with its change against
  the 7 days before in the note; then a table "Yesterday / Last 7 days /
  7 days before / Change" for every measure; then a small table by ad type.
- **One plain sentence** above the tiles says how the week went against the
  goal ("Last 7 days: ACOS 22% against a 25% target, ad sales up 8%.").
- When the profile has a weekly view, this section replaces the tiles of "The
  weekly section"; do not show the same totals twice.

## Working well (always on)

Not a selectable topic and never an alert. The second section of the page: a
morning page that lists only problems hides what to protect.

- **Read** from answers already fetched for other topics where possible:
  `ads_campaign` Last 7 against Previous 7 by campaign (the comparison
  dataset), `ads_campaign_state` for targets.
- **Best campaigns**: up to 5 campaigns that are inside their target for
  Last 7 (own target when `use_campaign_targets`, else the goal target), had
  at least 5 orders, and whose ad sales did not fall against Previous 7;
  ranked by Last 7 ad sales. Table: campaign, ad sales, ACOS, target, change.
- **Best search terms and products**: top 5 search terms (`top_search_terms`)
  and top 5 advertised products by Last 7 ad sales that are inside target.
- **Room to grow**: when a best campaign also ran out of budget (budget
  topic), say so here in one line and point to its budget alert, which
  carries the button. No buttons in this section.
- Nothing qualifies → one line: "No campaign was inside target with at least
  5 orders in the last 7 days." with its evidence block. Never pad the list.

## budget — Campaigns that ran out of budget

- **Needs** the `hourly_budget_usage` capability on the scope. Without it:
  not checked.
- **Read 1** `ads_campaign` by campaign for Last 7 (spend, sales, ACOS), kept
  to campaigns with at least `budget_min_spend` spend, and
  `ads_campaign_state` for them (budget, target ACOS, portfolio).
- **Read 2** `ads_hourly_budget_usage` for those campaigns, grain campaign +
  day + hour, Last 7: `budget_usage_pct`, `daily_budget`. Page through all of
  it; if that is too much, take the campaigns in spend order and say how many
  were read.
- **Budgets that change through the day (dayparting).** Atom11 counts usage
  of 95% or more as out of budget, against whatever budget is live that hour.
  A budget rule that drops a campaign to a tiny night budget makes every night
  look "out of budget". So, per campaign and day: take the **highest**
  `daily_budget` of that day as the day's real budget, and count the day only
  when usage reached 95% in an hour where that highest budget was live, before
  `budget_before_hour`. Never use the 7-day `days_exhausted` figure on its
  own.
- **Budgets that rise during the day** (a rule that raises budgets when a
  campaign runs out, with a reset at night) are the opposite case: the budget
  at 95% is the one that was live then, and the rule raised it afterwards. To
  keep the read small, read only the hours at 95% or more before
  `budget_before_hour` (filter `budget_usage_pct gte 95`), count each day once
  at its first such hour, and show the budget live at that hour. Say in the
  section that a rule raises these budgets.
- **Alert when** the campaign ran out that way on at least `budget_days_out`
  of the Last 7 days.
- **Say** "Ran out of budget on 4 of the last 7 days, yesterday at 3 pm."
  When the budget changes through the day, add "on its daytime budget of $X".
- **Fix** only when the campaign's Last 7 ACOS is inside its target (its own
  target when `use_campaign_targets` and it has one, else the goal target):
  a budget raise of `budget_raise_pct`, with the family the rule check allows
  (`campaign_budget_change`, or `dayparting_default_budget` under an OVERRIDE
  budget rule). Over target → no budget button; say "It runs out of budget
  while over target, so more budget would buy more of the same. Fix its cost
  first", and point to the acos alert for the same campaign if there is one.
- **Subject** the campaign reference.

## spend_sales — Sudden jumps or drops

- **Read** `ads_campaign` at account total by day for Y−29 … Y (30 days; a
  weekly run reads Y−34 … Y, 35 days): spend, sales, orders, clicks. Where a longer view helps (a sale week, a
  seasonal account), also read the same 7 days last year with
  `previous_range` on the comparison dataset and show it beside the tiles;
  it is context, not an alert. Then `ads_campaign` by campaign and day for Y−8 … Y (9 days): Yesterday
  against Y−7 … Y−1, and the day before against Y−8 … Y−2.
- **Enough history first.** The account comparison needs all four Same
  weekdays of the day being judged (for the day before: Y−8, Y−15, Y−22,
  Y−29) to have at least `move_min_spend` ad spend each. If not (a new or
  restarted account), write "not judged: not enough history", show Yesterday
  beside the most recent same weekday, and raise no account alert.
- **Alert when**, at account level, Yesterday's spend or sales differs from
  the average of the Same weekdays by at least `move_pct`. At campaign level,
  when Yesterday differs from that campaign's daily average of Y−7 … Y−1 by at
  least `move_pct` **and** it spent at least `move_min_spend` yesterday (or on
  an average day, for a drop), and the campaign had spend on at least 5 of
  those 7 days.
- **When the account itself moved**, the campaigns behind it go in a table
  under the account alert (yesterday, their daily average, the move), not as
  separate alerts: a sale weekend moves every big campaign at once, and twelve
  copies of the same news hide the alerts that need action. Raise a campaign
  alert only when the account did not move, or the campaign moved the other way.
- **Never** raise this from a partial Yesterday. Sales for Yesterday are still
  settling (attribution); say so beside any sales drop.
- **Cause.** For an account-level move, run `entity_drop_rca` when the catalog
  offers it and report where the move happened. That is where, not why.
- **Fix** none of its own. `manual_kind: "info"`: "This explains a move. Any
  fix is listed under its own topic." Then let the other topics carry fixes.
- **Subject** `account` for the account alert; the campaign reference
  otherwise. One alert per campaign: put spend and sales in the same card.

## acos — Campaigns over their target

- **Read** `ads_campaign` Last 7 by campaign (spend, sales, ACOS) and
  `ads_campaign_state` (`target_acos_value`). For ROAS goals compare ROAS the
  other way round.
- **Alert when** Last 7 ACOS is above the target by at least `acos_over_pct`
  (relative: target 25%, limit 20% → above 30%) and Last 7 spend is at least
  `acos_min_spend`. A campaign with spend and zero sales qualifies.
- **Sponsored Brands campaigns** may be targeted by themes or product
  targets, not keywords; read what the campaign has.
- **Fix** read the campaign's keywords or targets for Last 7
  (`keyword_bid_efficiency` recipe, or `ads_keyword` filtered to the
  campaign). Offer **one** bid decrease of `bid_step_pct` on the keyword or
  target with the most spend above target: `keyword_bid_change` or
  `product_target_bid_change`. Show the next few in the table, without
  buttons. No clear driver → `manual_kind: "not_ready"`, say what was looked at.
- **Subject** the campaign reference.

## not_serving — Switched-on campaigns that are not showing ads

- **Read** `ads_campaign_state` (status, `serving_state`) for campaigns with
  Last 7 spend of at least `move_min_spend`, or every enabled campaign when
  the list is short. `campaign_not_serving` and `ads_eligibility_campaign`
  are a second opinion: if they disagree with the campaign state, say so and
  raise nothing from the disagreement.
- **Alert when** an enabled campaign's serving state is not a serving one.
  Give Amazon's state in plain words (payment problem, not eligible, ended).
- **Out of budget is not this topic.** It belongs to the budget topic, and
  under a budget dayparting rule a campaign reads "Out Of Budget" every night
  by design. Do not raise it here.
- **Fix** usually none in Atom11 → `manual_kind: "yourself"`, naming where to
  fix it.
- **Product ads too.** Read `ads_eligibility_product` filtered to ads that
  are switched on and not serving, grouped by product; Amazon's reason in
  plain words (listing suppressed, not eligible, missing image, not
  buyable). One alert per product that had ad spend in the 28 days before;
  the rest in a table. `manual_kind: "yourself"`: "Fix the listing in Seller
  Central." Subject the ASIN.
- **Subject** the campaign reference.

## wasted_terms — Search terms that spend with no orders

- **Read** `wasted_spend` recipe for Last 14, with `min_clicks` =
  `waste_clicks`, `click_operator: gte`, and `search_term_scope: SP_SB` when
  the account spends on Sponsored Brands (the recipe covers Sponsored
  Products only unless told). Then keep rows with at least `waste_min_spend`.
- **Freshness matters most here.** The recipe lists a `complete_through` per
  search-term source. A source that is weeks old makes this topic "not
  checked" for that ad type; never report its empty result as "none".
- **Alert when** a term has at least `waste_clicks` clicks, zero orders and at
  least `waste_min_spend` spend in Last 14.
- **Fix** a negative for that term in that campaign or ad group, with the
  family the catalog lists for the campaign's ad type
  (`negative_search_term_add`, `negative_keyword_add`). Put the term in
  `action.rule_match.text`.
- **Caution in `details.risk`:** a negative also blocks future orders from
  that term; this run saw none in 14 days.
- **Subject** the term text + the campaign reference.

## stock — Ads on out-of-stock or low-stock products

- **Read** `campaign_out_of_stock_products` (current; it can be long, so
  group it by product), then `ads_advertised_product` by product for Last 7
  for those products, then `ad_group_low_stock_products` and
  `restock_priority` with `low_stock_days`.
- **One alert per product**, never one per campaign: an account can have
  hundreds of campaign and product pairs. The card says how many campaigns
  advertise it.
- **Alert when** a product with zero sellable stock, or fewer than
  `low_stock_days` days left, has switched-on ads **and** those ads spent
  money in Last 7. Products with no ad spend stay in the table only.
- **Severity** by the product's Last 7 ad spend, like every other topic. Not
  automatically high.
- **Say what was seen.** If an "out of stock" product still had ad sales in
  Last 7, say so and ask the reader to confirm the stock in Seller Central:
  the stock figure may have just changed, or be late. Say how many stock rows
  the recipe left out as too old.
- **Fix** out of stock → `product_ad_state_change` pausing that product's ads
  (Sponsored Products and Sponsored Display only), when the ad references
  were read from `ads_advertised_product_state` and fit the family's item
  limit. Otherwise `manual_kind: "not_ready"`, and say why. Low stock →
  `manual_kind: "yourself"`: "Reorder this product in Seller Central."
- **Subject** the ASIN.

## automation — What your rules did, and rules that failed

- **Read** `automation_rule` (every rule, with status and kind) and
  `automation_activity` for Yesterday grouped by rule and action kind, hourly
  dayparting excluded by rule reference (see `alert-page.md`).
- **Always show** a table: rule, what it changed, how many changes yesterday.
- **Alert when** a rule's changes were reverted, a run failed, or a rule
  switched on for campaigns made no change at all in Last 14 while those
  campaigns spent (it may be stuck). Keep the wording cautious: "worth a
  look", never "the rule is broken".
- **Fix** none from the page. `manual_kind: "steps"`: "Rules are changed on
  the Rules page in Atom11, or ask Claude in chat to prepare the change."
- **Subject** the rule reference.

## winners — Search terms worth adding as keywords

- **Read** `harvest_candidates` for Last 14 with `targeted_terms: exclude`.
- **Alert when** a term has at least `winner_orders` orders and its ACOS is
  inside the target.
- **Fix** `search_term_to_keyword` (or `search_term_to_target` for an ASIN),
  with the bid the recipe suggests or the term's CPC. Atom11 cannot undo this
  family; the preview says so.
- **Subject** the term text + the campaign reference. Severity is `low`
  unless the term's Last 14 sales reach the medium line.

## keyword_cpc — Keywords whose cost per click jumped

- **Read** `ads_keyword` by keyword (keyword reference, keyword text, match
  type, campaign) for Last 7: spend, clicks, CPC, sales, ACOS, current bid;
  kept to keywords with at least `cpc_min_spend` spend, most spend first.
  Then the same read for Previous 7, filtered to those keyword references.
  Two reads, joined on the keyword reference. Do not use the keyword-text
  comparison dataset here: it has no clicks, no CPC and no keyword reference.
- **Alert when** CPC rose by at least `cpc_jump_pct` and Last 7 spend is at
  least `cpc_min_spend`. A keyword with fewer than 10 clicks in either week
  is not judged (its CPC is noise); it stays in the table only.
- **Fix** only when the keyword is also over target for Last 7: a
  `keyword_bid_change` decrease of `bid_step_pct` (use the acos topic's limit;
  when that topic is off, no button). When the acos topic already offers a
  bid change on the same keyword today, this alert gets no button:
  `manual_kind: "info"`, pointing to that alert. One fix per keyword per day;
  `alerts_state.py` refuses two buttons for the same change.
- **Subject** the keyword reference.

## pacing — Month-to-date spend against the monthly budget

- **Read** `ads_campaign` account total from the 1st of the month through Y.
- **Alert when** spend differs from `monthly_budget × days elapsed ÷ days in
  the month` by at least `pacing_pct`. Say ahead or behind, the amount, and
  the day the budget would run out at this pace.
- **Fix** none. `manual_kind: "info"`: "A pacing alert. Budgets are a
  decision for the whole account."
- **Subject** `account`.

## total_sales — Total sales, TACOS and store traffic

- **Needs** retail data on the scope. Without it: not checked.
- **Read** `retail_sales` by day for Y−15 … Y (16 days, so two full 7-day
  periods remain when traffic is two days late): total sales, units, and for a
  seller account sessions, page views and conversion (these need the filter
  `channel = seller`). Also read `ads_campaign` ad spend by day for the same
  Y−15 … Y, so every ratio uses the same days on both sides.
- **Retail data runs a day later.** Total sales are usually complete only to
  the day before Y, and sessions, conversion and Buy Box a day later still (a
  day can show sales with zero sessions). Take `complete_through` from the
  answer; for traffic measures use the last day that has sessions. Compare
  the latest 7 complete days with the 7 before them, and write the dates in
  the section. A zero that is a late day is never a drop.
- **Same days on both sides of every ratio.** TACOS for a period is ad spend
  summed over exactly the retail days of that period, divided by total sales
  for those days; never Last 7 ad spend over a retail week that ends a day
  earlier. Conversion uses orders and sessions from the same days (the
  traffic days, which can end a day before the sales days). If the two
  periods cannot be lined up, show the numbers and write "not compared".
- **Alert when** total sales, sessions or conversion differs from the 7 days
  before by at least `total_move_pct`; or TACOS rose by at least
  `tacos_rise_pct` (relative).
- **Say what kind of move it is.** Sessions down with conversion steady →
  fewer shoppers reached the listings (rank, Buy Box, stock, less ad
  traffic). Sessions steady with conversion down → the listing sold worse
  (price, rating, stock, a competitor's deal). Ad sales up with total sales
  flat → ads are taking orders that came anyway. These are readings of the
  numbers, written as "points to", never as the proven cause.
- **Which products.** `asin_daily` (or `retail_sales` by product for both
  periods): the 5 products with the biggest move, in a table.
- **Fix** none. `manual_kind: "info"`, pointing to the topic that carries a
  fix when one applies (stock, Buy Box, price and rating).
- **Subject** `account`. One alert: sales, traffic and TACOS in the same card.

## buy_box — Advertised products losing the Buy Box

- **Needs** a seller account with retail data. Vendor account → not checked,
  with that reason.
- **Read** `retail_sales` by product for the latest 7 days that have
  sessions, filter `channel = seller`, `seller_buy_box_percentage` below
  `buy_box_min_pct` and sessions at least `buy_box_min_sessions`, most
  sessions first. Then `ads_advertised_product` Last 7 for those products.
- **Alert when** such a product also had ad spend in Last 7: ads pay for
  clicks on a page where another seller can take the order.
- **Say** the share, the product, its ad spend, and how many campaigns
  advertise it. The share is the plain average of the daily values.
- **Fix** `manual_kind: "yourself"`: "Check price, stock and other sellers on
  this listing in Seller Central." A share under half of the limit with ad
  spend → also offer `product_ad_state_change` pausing that product's ads, on
  the same conditions as the stock topic; otherwise no button.
- **Subject** the ASIN.

## price_rating — Price, rating and deal changes

- **Needs** products tracked in Atom11's Digital Shelf. `digital_shelf_product`
  covers tracked products only: an empty answer means "not checked: no
  products are tracked in Digital Shelf", never "no changes".
- **Read** `digital_shelf_product` by product and day for Y−7 … Y: price, star
  rating, review count, availability, deal. Use the latest observed day per
  product against its earliest day in the window (measures without the day
  grain are window maximums, so always group by day).
- **Alert when** the price moved by at least `price_change_pct`; or the
  rating fell below `rating_min`, or fell at all while under it; or a deal
  ended; or availability changed to not available. Only for products with ad
  spend in Last 7; the rest go in the table.
- **Competitors.** When the product has configured competitors in the same
  answer, add their price beside it in the table. No alert from a competitor
  alone.
- **Fix** `manual_kind: "yourself"` (pricing, reviews and listings are outside
  Atom11). A price rise on a campaign that also went over target → say the
  two may be linked and point to that acos alert.
- **Subject** the ASIN.

## placement — Placements over target

- **Read** `ads_placement` by campaign and placement for Last 7 (spend, sales,
  ACOS, clicks, orders), kept to rows with at least `placement_min_spend`,
  and the account split by placement for the table. Sponsored Products and
  Sponsored Brands only.
- **Alert when** one placement of a campaign is over the campaign's target by
  at least `placement_over_pct` (relative) while the campaign's other
  placements are inside target. All placements over target is the acos
  topic's alert, not this one.
- **Fix** when `get_action_capabilities` lists a placement adjustment family
  without a `blocked_reason` and the campaign's current adjustment was read:
  one decrease of `bid_step_pct` percentage points on that placement (never
  below 0). Otherwise `manual_kind: "steps"`: "Lower this placement's
  adjustment in the campaign's bidding settings, or ask Claude in chat."
- **Subject** the campaign reference + the placement.

## organic_rank — Tracked keywords where your rank fell

- **Needs** keywords tracked in Digital Shelf. None → "not checked: no
  keywords are tracked", never "no drops".
- **Read** `digital_shelf_search_rank` for Y−7 … Y, rows for your own
  products only, where `is_current` is true: latest organic position and its
  7-day baseline.
- **Alert when** the latest organic position is worse than the baseline by at
  least `rank_drop_positions`, or the product fell off the first page for
  that keyword. One alert per product; its keywords go in the card's table.
- **Say** the old and new position and whether a sponsored position still
  covers the keyword.
- **Fix** `manual_kind: "info"`: "Organic rank follows sales. Check stock,
  price and Buy Box for this product, and whether its ads on this keyword
  are still running."
- **Subject** the ASIN.

## recommendations — New recommendations

- **Read** `current_recommendations` (or `recommendation_feed`) for Yesterday,
  grouped by topic: number of cards and how many campaigns, keywords or
  products each covers.
- **Always show** a table: recommendation, how many, what it is about.
- **Alert** only for a recommendation that no other switched-on topic already
  raised today for the same thing (compare subjects), so the page never says
  the same thing twice. Suggested bids are shown as a count, not as alerts.
- **Fix** `manual_kind: "steps"`: "Review these on the Recommendations page in
  Atom11, or ask Claude in chat to prepare the change." No buttons from this
  topic: a recommendation is Amazon's or Atom11's suggestion, not a check
  against this profile's limits.
- **Subject** the recommendation topic.

## Late or missing data (always on)

Not a selectable topic. From the freshness of every read:

- Yesterday not complete for a source → a `warn` callout at the top of the
  page naming what is still loading, and the affected topics say so.
- A source that failed → "not checked", with the plain reason, and the
  topic's id goes in `not_checked_topics` of `alerts.json`. Alerts of that
  topic that were open before then stay open and are listed under "Could not
  be checked today"; they are never counted as cleared.
- Nothing is an alert card here; it is the page telling the truth about itself.

## A weekly run (`schedule.frequency` is `weekly`)

A weekly run must not miss what happened earlier in the week. The page says
"Last 7 days" where a daily page says "Yesterday", and these checks change;
every other check already reads the last 7 or 14 days and stays as written.

| Topic | Daily run | Weekly run |
|---|---|---|
| `spend_sales` | Yesterday (and Y−1) against the same weekdays | Each of the last 7 days against its own same weekdays, one alert for the account listing the days that moved; plus Last 7 against Previous 7 by campaign |
| `budget` | Last 7 days, "yesterday at 3 pm" | Last 7 days; say the days and the usual hour, not "yesterday" |
| `automation` | Yesterday's rule activity | Rule activity for Last 7 |
| `recommendations` | Yesterday's cards | Cards from Last 7 |
| `not_serving`, `stock`, `buy_box` | Current state | Current state, and say it is today's state, not the week's |
| How the account did | Yesterday + Last 7 | Last 7 against Previous 7 only, with a day-by-day table |

The fix follow-up and the "wait" check work the same in both. A weekly page
does not add "The weekly section" below; it is already that view.

## The run follows the real schedule

The scheduler decides when a run happens, and it may not match what was
picked in setup (set up as daily, scheduled weekly on another day, or the
other way round; a missed day; a computer that was off). That is never a
conflict: **the run gives the alerts that fit how it is really running.**
Read `last_run` from the saved history first:

| Last run | This run is | Windows |
|---|---|---|
| Yesterday | a daily run | the daily column above, whatever the profile says |
| 2 or more days ago | a catch-up run | the weekly column above, whatever the profile says, so every day since the last run is judged |
| No history (first run) | what `schedule.frequency` says | daily or weekly as written |

- A catch-up run says what it covers in one line at the top of the page and
  in the Slack message: "This run covers <Dec 9> – <Dec 15>."
- Never stop, warn or ask because the scheduler and the profile differ, and
  never tell the user they chose wrong. Any day and any time are fine.
- `schedule.run_time`, `schedule.frequency` and `weekly_day` are notes of
  what the user picked. A run never waits for them or checks the clock
  against them. `weekly_day` only decides the day the "Daily + weekly view"
  section is added.

## The weekly section

On the profile's `weekly_day` (when `weekly_report` is true) add one more
section, **Last 7 days**, before the alert sections: `wow_campaign_movers`
as a table (the totals are already in "How the account did"). No alerts and no buttons come
from this section. For a full weekly report, the `atom11-report` skill is the
right tool; say so once in the recap.
