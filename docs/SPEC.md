# Wicked Sorted — Final spec (MA pilot)

This tab is the single source of truth for building Wicked Sorted. Where it differs from the original design tab, this tab wins. Export this tab as Markdown into the repo for implementation.

## 1. Product summary

Wicked Sorted is a phone app for Massachusetts residents. You photograph an item, or a whole pile, or type an item's name, and the app tells you what to do with it, based on Massachusetts and local town rules.

**Order of answers:** Donate first, then Recycle (curbside) or Special drop-off, then Trash only when allowed. Selling is only ever a quiet secondary option for usable items that local groups would also take: a small "Want to sell it instead?" link below the donate and recycle steps, never highlighted and never worded as a push to sell. The app never suggests a price.

**Pilot towns:** Boston, Somerville, Cambridge and Milton (curbside pickup), and Weston (transfer station with annual permit and pay-as-you-throw bags). Other Massachusetts towns get the statewide answer with a note that local details aren't covered yet. Outside Massachusetts the app shows "Not available here yet". Other New England states come later, each as its own state rules pack.

**Non-goals for the pilot:** posting listings to marketplaces, payments, pickup scheduling, user accounts, home inventory, ads.

## 2. Working rules for implementation

- **Change only what was asked.** When building, change only what Sanket asked for. Any other change, including any design decision, new dependency, extra refactor or behavior change, is proposed to Sanket and approved first.
- **Scope freeze.** Until the pilot ends, new ideas go to Future ideas, unless Sanket decides otherwise.
- **Small, modular code.** No file over 500 lines; short, simple functions; one file per agent, skill and screen. Enforced by linters.
- **Nothing personal in the public repo.** No keys, passwords, personal details or household photos are ever committed.

## 3. User experience

**Screens:** First launch · Town picker · Scan (camera, gallery, or type an item) · Confirm items · Results · Item detail · Settings · About our data.

**Core flow**

1. **First launch.** A short screen explains why the app asks for camera and location access, then asks. If the user declines, the app still works: gallery photos and manual town choice.
2. **Pick your town.** From location or typed; saved on the phone.
3. **Scan.** Photograph one item or a pile; the camera outlines each item it finds. Or type an item ("Can I recycle Styrofoam?"); typed items skip the Vision agent.
4. **Confirm items.** A list of what was found. The user can rename, remove, add a missed item, and tap quick condition chips (Works / Worn / Broken; Clean / Greasy for food packaging). Chips change the answer.
5. **Results.** One card per item: verdict, a one-line reason, the next step, and when the information was last updated.
6. **Not sure?** If confidence is low or agents disagree, the card asks one question ("Does it still work?") and updates.

**What each card shows**

- **Donate:** 2–3 nearby organizations that accept the item, with distance, donation hours ("Donations 9 am–3 pm"), Open now / Closes at 3 pm / Closed today, phone and website links, and a Directions button.
- **Recycle:** which bin, how to prepare it, curbside or drop-off, and the next pickup day.
- **Special drop-off:** where to take e-waste, batteries, paint and similar items, with hours, fees and Directions.
- **Trash:** only when allowed, with the town's bag or sticker rule.
- **Bulky items:** how to book the town's bulk pickup and the cost (e.g., Boston's pickup request, Milton's $35 large-item sticker).
- **Safety tips** on hazardous items (e.g., tape lithium battery ends).
- **Sell (secondary):** search links that show what the item sold for (eBay sold listings) and where to list it (Facebook Marketplace, Craigslist Boston), and a short listing written by Claude to copy, with [brackets] for details like brand or size. No price estimate; the user sets their own.
- **Was this right?** Thumbs up or down on every card, plus a fuller "Report a wrong answer" option.
- **This place is closed or wrong:** a one-tap report on every location.
- **Directions** opens Google Maps (app if installed, otherwise browser) using a standard link, at no API cost.

**Settings:** town; language (follows the phone by default, manual English / Spanish / Portuguese switch); Pickup reminders on/off (off by default) with reminder time (default 7 pm the evening before); next pickup; delete scan history; About our data.

**About our data** (from Settings and an info icon on every card) explains refresh timing: pickup schedules every Saturday and Sunday; recycling rules, drop-off sites, town details, donation lists and hours on the 1st of each month; trash bans quarterly. It says a mid-month town change may show the old rule until the 1st, and to check the town's website for anything urgent.

**Pickup reminders.** Scheduled on the phone itself from the town's pickup schedule; no device ID goes to our servers. Each town's holiday rule and the year's holidays are in the rules pack, so the phone schedules shifted dates months ahead even if the app is never opened. Opening the app refreshes and reschedules.

**Pickup days from the address.** Pickup days in the pilot towns differ by street, so Settings asks for the street address ("Find my pickup days"). POST /v1/pickup/lookup sends only the street part, once, to the town's own schedule service (ReCollect, which runs Somerville's Waste Wizard, Boston's Trash Day app, Cambridge's collection reminders and Recycle Right Milton; each overlay's `pickup_calendar.schedule_area` names the town's area there). The address is in the request body, never a URL, and is never logged or saved, on our servers or the phone. The answer is the usual pickup weekdays (a weekday with a pickup in at least half of the next six weeks; Boston homes can have two), the next three pickups, and a webcal link to the town's live schedule for that home, which follows holiday and weather delays but has no reminders. Only the weekdays are saved, on the phone. As the person types (from four letters, 300 ms after the last key), POST /v1/pickup/suggest offers up to five matching addresses from the same schedule, so every suggestion is one the town knows; it isn't Google, so typing goes nowhere else, and nothing is logged. Limits: 10 lookups and 200 suggestion requests per phone a day (60 and 1,000 per network). If the town's schedule doesn't know the address, the person picks the day themselves.

On the web pilot, reminders are a calendar file: in Settings the person finds or picks their pickup weekday (saved on the phone only) and taps "Add pickups to my calendar". GET /v1/pickup.ics?town=…&day=… returns the next 52 pickups as all-day events, each with a reminder at 7 p.m. the night before; only the town and weekday are sent, and nothing is stored. Holidays are the Massachusetts legal holidays worked out by rule (a Sunday holiday is observed Monday), plus any extra days a town lists in its overlay's `pickup_calendar` block (Somerville adds the day after Thanksgiving). A holiday moves that day's pickup and the rest of the week's one day later; Friday's moves to Saturday. Boston's holiday delays differ by neighborhood, so Boston gets the city's live schedule and its own calendar link instead of our file. Weston has no curbside pickup. Every town's block also links its official schedule tool, which covers weather delays and exact addresses. Native notifications replace the calendar file in the phone apps.

**Limits shown to users.** 10 photo scans and 30 typed searches per phone per day. At the limit: "You've used today's 10 scans — more tomorrow."

**No signal.** The app shows the last saved results and "You're offline"; new scans wait for the connection. On the web, a small service worker (app/public/sw.js) keeps the app's own files so it opens with no signal; API answers are never cached there, and the last results are kept in localStorage until the person deletes them in Settings.

**Accessibility.** Screen-reader labels on every button, card and image (VoiceOver and TalkBack); text scales with the phone's setting; every verdict shows a word, never color alone.

**Languages.** English, Spanish and Portuguese. Rules are stored once in English. Card text is translated by a small Claude model the first time a sentence is seen and saved under a fingerprint of the exact English text, so a changed rule is translated fresh and a stale translation is never shown; saved translations are deleted after 180 days. Common card sentences are translated ahead of time (`backend/scripts/pretranslate.py`). Numbers, addresses, links and the names of places and programs stay as written. Item names are translated for display only; the app still sends the English name. If Claude can't be reached, the card shows in English. Fixed app labels are translated once and ship in the app.

## 4. Visual design

**Style:** Coastal New England: serif names, cream cards with a colored verdict stripe, small-caps labels, square-ish corners. Mockups are on the original design tab.

| Use | Color | Note |
| --- | --- | --- |
| Wicked Sorted blue (header, buttons) | #1E73BE | Harbor blue; white text stays readable |
| Recycle | #1D5FA8 | Blue, the color most towns' recycling bins and signs already use |
| Donate | #2E7D4F | Green |
| Drop-off | #D9822B | Orange |
| Trash | #2B2B2B | Near-black, like a trash barrel |

Verdict colors follow what people already know from bins and signs, not a team theme (changed Dec 3, 2026). Never team names or logos.

**Closest places first:** a small "Use location" button on the right of the results bar (like the town's Change) asks for location only when tapped. Distance is worked out on the phone from each place's stored map position (backend/scripts/locate_places.py), so the person's location is never sent to our server or saved. Places without a fixed address (bins, pickups) stay listed after the ones with a distance.

**Rules source:** the date the town's rules were last checked and a link to the town's rules page, labeled with the town's name ("Boston's rules"), appear once, under all the result cards, not on each card.

**App icon:** a Boston triple-decker on a Wicked Sorted blue tile, floors top to bottom in Donate green, Drop-off orange and Recycle blue, bright white windows, a thin white outline around the house, no balconies. Ship a separate dark-mode icon for iPhone. A designer refines the final art.

## 5. Agents

One skill set is shared by all agents (town rules lookup, hazard check, nearby-place search, listing writer). Every agent returns structured JSON; agents never call each other directly.

**Per-scan agents**

| Agent | Job | Model / tools |
| --- | --- | --- |
| Vision | Name each item, its condition and material (skipped for typed items) | Larger Claude model |
| Local rules | Bin or drop-off, prep, trash allowed, bulky pickup, safety tip; cites rule IDs | Smaller model + rules pack |
| Donation finder | 2–3 nearby organizations that take the item, with donation hours | Donation list + Google Places |
| Drop-off finder | Sites for e-waste and hard items, with hours and fees | Beyond the Bin data + town overlays |
| Judge | Picks the verdict and checks it against the rules | Larger model + hard rules in code |
| Listing writer | Listing title and description, only when the user taps "Write a listing for me" (10 a day per phone) | Smaller model |

**Judge order:** (1) hard rules in code first: hazardous or MA-banned items can never be Trash, and the model can't override this; (2) Donate if usable and an organization accepts it; (3) Recycle or Special drop-off per the rules pack; (4) Trash only if nothing above applies and rules allow it; (5) Sell added as a secondary option when the item is usable (works or worn) and donatable. Rule-less answers become "Not sure" with the town's link. Each agent has a \~5-second timeout; only a Vision failure stops the scan (the user retakes the photo).

**Background agents**

| Agent | Schedule | What it does |
| --- | --- | --- |
| Rules updater | 1st of each month; pickup schedules every Sat and Sun | Refreshes the rules pack from MassDEP and town pages; changes failing the rules tests are held back and flagged |
| Verification agent | Before any place report expires (90 days) | Re-checks the place's website and Google Maps status and hours; saves a fresh verified status or flags it for Sanket |
| Report triage | Daily, 7 a.m. Boston time | Groups yesterday's reports; Claude proposes small edits to the rules JSON; if the rules tests pass, opens a pull request for Sanket (.github/workflows/report-triage.yml, wicked_sorted/report_triage.py). Runs in GitHub Actions with a read-only AWS role through GitHub's sign-in, so no AWS keys are stored (infra/github_stack.py, role ARN in the AWS\_TRIAGE\_ROLE repository secret). People's notes go to Claude but never into the public pull request or log. |
| Weekly email | Mondays 8 a.m. Boston time | Emails wickedsorted@gmail.com last week's anonymous totals (scans and searches by day, change from the week before, thumbs by verdict, taps), every report, and words with no rule yet (SNS email; wicked_sorted/weekly_report.py) |
| Bug-fix agent | CloudWatch error alarm via EventBridge | Finds the cause, writes a fix and a test, opens a pull request |
| Dependency updater | Weekly | Opens pull requests for security patches |
| Cost watcher | Daily | Emails wickedsorted@gmail.com if a scan exceeds $0.05 or spend nears the monthly cap |
| Quality agent | Every commit, push and pull request | Lint, format, coverage and privacy checks; safe auto-fixes; learns approved fix types |

Background agents never merge or deploy. They use a GitHub token limited to the wicked-sorted repo (pull requests only), strip personal details from logs before anything reaches a public pull request, and have daily run caps.

**Quality agent learning:** fixes that could change behavior (removing code, splitting functions, error handling, logic-affecting types) wait for approval. After a fix type is approved 10 times in a row with all tests passing, it becomes automatic. Real logic changes always need approval.

## 6. Data sources and refresh

| Source | Gives us | Refresh |
| --- | --- | --- |
| Recycle Smart MA / Recyclopedia | Statewide curbside list and prep steps | 1st of each month |
| MassDEP waste-ban list | Items banned from the trash | Quarterly |
| MassDEP Beyond the Bin | Drop-off sites for hard-to-recycle items | 1st of each month |
| Pilot town websites | Pickup schedules, holiday rules, transfer-station hours and fees, bag/sticker rules, bulky pickup | Schedules every Sat and Sun; the rest on the 1st |
| Donation list (10 organizations) | What each accepts, donation hours | 1st of each month |
| Google Maps Platform (Places API (New), Routes API, Maps JavaScript API) | General hours, open status, distances, maps | Live |

**No price lookups (decided Dec 10, 2026).** eBay turned down the developer registration, so eBay, Walmart and SoldComps.io are dropped. Selling uses plain search links instead, which need no keys and send nothing about the user.

No MA source has a public API, so the **rules pack** is our own versioned JSON (state pack + one overlay per town), stored in S3 with versioning on and tested by rules tests.

**Approved donation organizations:** Boomerangs (Boston; free furniture pickup) · Furnishing Hope of Massachusetts (Cambridge-based) · New Life Furniture Bank of MA · Boston Building Resources · Sister Thrift (Watertown, Framingham) · Community Music Center of Boston (instruments) · Second Chances (bins in Boston, Cambridge, Somerville) · Cradles to Crayons (children's items; no toys or baby gear) · Solutions at Work (Cambridge) · DonateStuff (free pickup). Donation-specific hours override general store hours when they differ.

**Drop-off sites (build task):** for each pilot town, pull e-waste and other hard-to-recycle sites from Beyond the Bin, add town sites (e.g., Milton's recycling center, Weston's transfer station), and store them in the town overlay. Before launch, every town must return at least two e-waste sites and two other drop-off sites; a failing town is flagged and shows the statewide Beyond the Bin link.

**Place reports:** saved in a DynamoDB table (place, address, town, reason, date; no user details) and expire after 90 days. When two different phones report one place (same town, name and address), its cards say "Reported closed or wrong by 2 people. Check before going." A separate PlaceFlags table counts the phones per place with a 16-character SHA-256 of the place key plus the app's random ID, so one phone counts once and can't be matched across places; a place's row is deleted 90 days after its last report (wicked_sorted/skills/place_flags.py). If a report turns out wrong, delete that place's row to clear the warning. The verification agent renews each place's status before reports expire.

### Our own calls

A few rules have no Massachusetts source, so the rules pack cites this section (`ws.src.our_call`) instead:

- **Receipts go in the trash.** Most are shiny thermal paper, which can't be recycled. RecycleSmartMA has no entry for receipts. Decided by Sanket, Dec 4, 2026.

## 7. Tech stack and infrastructure

| Layer | Choice |
| --- | --- |
| App | React (React JS) + Capacitor: one codebase for iPhone, Android and the web |
| Back end | Python, FastAPI, on AWS Lambda behind API Gateway; versioned API (/v1/...) |
| Orchestrator | Plain Python with asyncio |
| AI models | Claude API: larger model for Vision and Judge, smaller model for the rest; exact model versions pinned in config |
| Prompts | Versioned files in the repo; changes rerun the accuracy test set |
| Cache | DynamoDB with automatic expiry (lookups keyed by item and town, never by user; 7 days) |
| Rules pack | JSON in S3, versioning on |
| Scheduled jobs | EventBridge Scheduler running Lambda |
| Logs and crashes | CloudWatch; logs kept 30 days. App errors go to a crash endpoint on our backend; after a hard crash the report is sent on next launch |
| Infrastructure | AWS CDK, separate dev and prod stacks; region us-east-1 |
| Secrets | AWS Secrets Manager: wicked-sorted/dev and wicked-sorted/prod, keys ANTHROPIC\_API\_KEY, GOOGLE\_MAPS\_API\_KEY, GITHUB\_TOKEN. Local development uses a .env file excluded by .gitignore |
| Feature switches | On/off flags in an S3 config file (e.g., hide selling) |
| Maps | Google Maps Platform on all platforms |
| Hosting | Web app and privacy page on S3 + CloudFront at wickedsorted.sankettandulwadkar.com (privacy at /privacy); one DNS record in Squarespace; free AWS certificate |

No user database. Scan history, town and settings live on the phone. Photos are shrunk and stripped of GPS metadata on the phone before upload, used once, and discarded.

**Cost and abuse limits**

- AI cost under $0.05 per scan (to be measured in Phase 0).
- 10 photo scans and 30 typed searches per phone per day, tracked by an anonymous app-generated ID kept on the server for 24 hours only, plus per-IP limits. The server keeps only a hash of that ID. Each phone gets one vote per typed word when teaching the matcher, ever; the vote is remembered as a hash of the ID and the word, so neither can be read back.
- Photo size cap and a cap on items per pile.
- Total monthly spend across AWS, Anthropic and Google under $50, with AWS Budgets and console alerts. Raised only for public launch.

## 8. Code quality, testing and CI

Repo: public, github.com/sankettandulwadkar/wicked-sorted. All checks live in the repo (.github/workflows); GitHub Actions runs them for free.

| Area | Standard | Tools |
| --- | --- | --- |
| Back end (Python) | Google Python Style Guide | Flake8 (docstring, import-order and complexity plugins), Black, isort, mypy, pylint max-module-lines 500 |
| Front end (React, TypeScript) | Google JavaScript/TypeScript style | ESLint (React, Hooks, max-lines 500, complexity), Prettier, TypeScript strict |
| Coverage | Overall at least 85%, target 95%; new or changed code at least 85% | pytest-cov, Vitest coverage, diff-cover |
| Secrets and personal info | Block keys, passwords, .env files, emails, phone numbers, addresses, AWS account ID | gitleaks plus a personal-info check |

**Where checks run (layered):** (1) pre-commit hooks on every commit; (2) pre-push agent shows Sanket a summary of what's going out and pushes only after approval; (3) GitHub secret scanning and push protection; (4) CI on every pull request, from any source (Sanket's requests or background agents). A pull request below any threshold can't merge. Household test photos never enter the repo; they stay in a private S3 bucket.

**One commit per pull request:** the repo allows squash merging only, so every pull request lands on main as a single commit titled with the PR title and description. Main also requires linear history.

**If a secret leaks:** revoke and replace it immediately; removing it from Git history is not enough.

**Testing plan:** unit tests for every agent and skill; rules-pack tests; a labeled accuracy test set of about 200 photos (Google's Open Images plus Sanket's household photos) that must reach at least 90% accuracy, aiming for 95%; a smoke test after every deploy. A weekly match check (.github/workflows/match-check.yml, Mondays) types every word in backend/match_check/cases.json into the live matcher; when a word that landed on the right rule in match_check/baseline.json no longer does (failing at least two of three tries), it opens a PR with the report and the new baseline for Sanket's review.

## 9. Privacy

The privacy policy is published at /privacy/ on the app's domain (app/public/privacy/index.html, linked from Settings and About our data). It describes what the app does today and is updated with each feature that sends data anywhere new. Key points: no accounts; photos go to Anthropic for analysis and are not stored; location is approximate and not stored; history and settings stay on the phone; crash reports carry no photos or names; wrong-answer and place reports are stored and emailed to wickedsorted@gmail.com; anonymous usage totals only (scans per day, thumbs ratings, chosen actions), never linked to a person or device; no selling of data, no advertisers, no cross-app tracking. Services named: Anthropic, AWS, Google Maps, ReCollect. Selling links open eBay, Facebook Marketplace or Craigslist directly in the user's browser; the app sends them nothing. Use as is for the family pilot. Before public launch: a free review if possible (e.g., a law school clinic), re-check against the app, match Apple's privacy labels and Google's Data safety form, and set the effective date.

## 10. Weekly milestones

| Week ending | What works |
| --- | --- |
| Dec 6 | Thin slice on Sanket's phone via a link: photo → items → MA statewide + Somerville rules → verdict cards. Repo, lint and coverage checks set up. |
| Dec 13 | All 5 pilot towns, judge hard rules, donation and drop-off finders with hours and Directions, Confirm items screen. |
| Dec 20 | Settings, About our data, pickup reminders with holiday rules, typed search, rate limits, offline handling. |
| Dec 27 | Spanish and Portuguese, accessibility, thumbs and pilot totals, privacy page live; selling with search links and a listing to copy. |
| Jan 3 | Background agents, accuracy test set at 90%+, test builds on our phones. |
| Jan 10 | Wider pilot through TestFlight and Google Play. |

Phases after that: MA launch (town overlays added town by town, App Store release), then New England (one state pack each for NH, RI, CT, ME, VT). 

## 11. Sanket's tasks

- [x] Support email: wickedsorted@gmail.com
- [x] AWS user wicked-sorted with limited policies; secrets wicked-sorted/dev and /prod created
- [x] Google Maps key (restricted to 3 APIs) and Anthropic key added to both secrets
- [x] ~~eBay developer keys~~ Dropped Dec 10, 2026 (registration turned down); selling uses search links
- [x] ~~Walmart affiliate key~~ Dropped Dec 10, 2026
- [ ] GitHub: create the public repo wicked-sorted, turn on secret scanning and push protection, basic branch protection on main; after the first push, require the lint, gitleaks and coverage checks
- [ ] GitHub token: fine-grained, wicked-sorted repo only (contents and pull requests), added to both secrets as GITHUB\_TOKEN
- [ ] List of personal details to block from the repo (personal email, phone, home address)
- [ ] Household photos for the test set
- [ ] Squarespace DNS record for the subdomain (exact record provided at publish time)
- [ ] Before the wider pilot: Apple developer account ($99/year) and Google Play ($25 one-time)
- [ ] Before public launch: privacy policy review and app store privacy forms

Account note: the Google Cloud project and the Anthropic account are on Sanket's personal email for now; move to wickedsorted@gmail.com if the app grows.

## 12. Future ideas (after the pilot)

- **Local sponsors:** clearly labeled "Sponsored" placements from thrift stores, consignment shops and junk-removal services. A sponsor never changes the app's answer. Prefer direct sponsorships over tracking-based ad networks.
- **Server push alerts for surprise pickup changes** (e.g., snowstorms). Needs an anonymous device ID and town stored on our servers, and the paid Apple account.
- **Buy wickedsorted.com** if the app takes off.
- **Tighten AWS permissions** from the broad pilot policies before public launch.

**Ways to cover running costs (goal: about $50/month):**

- **Affiliate links:** earn a small commission through the eBay Partner Network when users tap the app's eBay link (no API keys needed).
- **Local sponsors:** labeled "Sponsored" spots, as above.
- **Towns:** offer towns a paid plan for full local coverage, as cities do with Recycle Coach.
- **Tip jar:** an optional "Support Wicked Sorted" button.
