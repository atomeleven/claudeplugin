# Scheduled task prompt (template)

Paste everything below the line into the scheduled task's prompt box, with the
checked profile in place of the placeholder. Above it, tell the user the exact
scheduler settings to choose (the line `alerts_profile.py --profile` prints):
the scheduler is what starts the run, the prompt carries no run time. Keep the wording: it is what
makes an unattended run follow the skill's scheduled-run rules. Check the
profile with `scripts/alerts_profile.py --profile` before saving.

---

Run my Atom11 morning alerts using the atom11-alerts skill in scheduled mode. The scheduler decides when this runs: run now, on whatever day and time this is. The schedule fields in the profile are notes only; never stop or warn because they differ from when this ran. This run is unattended: ask no questions, change nothing in the account, and follow the scheduled-run rules in the skill's references/setup-and-schedule.md. If the atom11-alerts skill or the Atom11 connector is not available, reply with one line saying which one is missing and stop.

Steps:
1. Save the profile JSON below to a file named profile.json and run the skill's scripts/alerts_profile.py with --profile profile.json. If it reports a problem, reply with that message and stop.
2. Call get_my_data_scopes and select the account whose display name and marketplace exactly equal the profile's. If there is no exact match, reply naming the expected account and stop.
3. Read the page's saved history (document state/alerts and collection snoozes of the page at delivery.page_url), then run the two always-on reads (How the account did, Working well) and the reads for every switched-on topic for the windows ending yesterday in the account timezone (follow the catalog's "The run follows the real schedule": last_run was yesterday → daily windows; last_run is 2 or more days old → the weekly windows, so every day since then is covered; no history → schedule.frequency. For weekly windows, use the weekly windows in the catalog's "A weekly run" table so nothing earlier in the week is missed). Read as much history as a check needs; long, slow-changing totals may come from the page's baselines collection. Use only read tools, keep reads small (totals with summarize, only the columns needed), and when an answer carries recent_data_note treat yesterday as still syncing. Never call propose_actions, confirm_actions or cancel_actions.
4. Build the alerts with the profile's limits, list every topic that could not be read in not_checked_topics (its earlier alerts stay open, never "cleared"), run scripts/alerts_state.py and scripts/check_rule_coverage.py, then scripts/build_alert_page.py. Fix the document if the build is refused; never edit the page by hand.
5. Update the page at delivery.page_url (same link), with the mcp, db and user capabilities the skill lists, then save the new history to state/alerts.
6. Send the Slack message, in the skill's exact format (real amounts for ad spend, ad sales, ACOS, total sales and TACOS, and real dates for every period and alert), only to delivery.slack_channel when it is set and the Slack connector is available, listing the page's top priority alerts in the same order and ending with the page link. Then send the same text by email, with the email connector's send tool (not a draft), as one email only to the addresses in delivery.email when any are set, subject "Atom11 alerts: <Account> · <date> · <N> new". These destinations were approved in setup: send without asking, and never to anyone else. If Slack or email is not available or its send tool is not allowed, say in the reply what to connect or allow (claude.ai Settings → Connectors) and carry on; the page update still counts as a successful run.
7. Reply with: the page link, how many alerts are new, still open, cleared and snoozed, the top three alerts in one line each, any topic that could not be checked and why, and where the message was sent. Never show scope, trace, dataset or interaction identifiers.

Profile:

<PASTE THE CHECKED PROFILE JSON HERE, INCLUDING delivery.page_url>
