# Build notes: Music Distribution Service v1

## 2026-12-06: v1 built

Commissioned by Aries on 2026-12-06 ("if you're going to build the distribution app do so"), built the same day to the founding brief in the goal record (goal_a28fae449d5f, GOAL.md and the 2026-11-15 study notes). Scope of this pass: the platform core as a local, tested, working system. The GitHub repository content is prepared in full; no repository was created or pushed in this pass.

## 2026-12-06: Artist correction, Leave a Legacy permanence is the incumbent benchmark

Recorded from Aries's direction of 2026-12-06, with the evidence in his own mail record (DistroKid money map, claims C5 and C6, proof P4): DistroKid releases carrying Leave a Legacy stay in stores after a membership lapse or cancellation, the Bank remains accessible, and earnings already owed remain payable. His Legacy releases therefore earn for life. His direction: the service's lapse design should treat that Legacy-style permanence as the incumbent benchmark.

How the design answers it: the benchmark is met by default rather than sold back. At DistroKid, permanence is a per-release extra ($29 per single, $49 per album) bought against a default of removal. In this service, permanence of earnings is the default contract for every release: lapse stops new submissions and Kindling evolution, and nothing else (principles 2 and 3, enforced in lucid_distribution/principles.py and proven in tests). What the incumbent sells as protection against its own lapse penalty, this service does not charge for, because the penalty does not exist here.

## 2026-12-06: Amendment, the analytics module

Added the same day on Aries's direction: DistroKid no longer shows him the centralized per-app metadata (views per app) in his account. The analytics module (lucid_distribution/analytics.py) rebuilds that view externally from sources the account holder controls: distributor report downloads and the email reports and support ledgers in the holder's own mail. No public DistroKid API is assumed; none is offered to account holders. His DistroKid record is the first import (data/distrokid_import.json), and usage figures from his own correspondence are carried with the basis label artist_reported, never upgraded into distributor facts.

## Decisions taken inside the founder's stated lines

- Royalty rate default: 15 percent, the midpoint of his 10 to 20 percent working band. GOAL.md leaves the exact rate to planning day, when a backend delivery quote exists; the code enforces the band and treats 15 percent as a stated, configurable default, not a settled price.
- Founding catalog seeding: evidenced facts only. The five albums and their track counts come from DistroKid live notices; individual track titles are seeded only where another record names them; ISRC and UPC fields are null where the record does not carry them. Nothing was invented to fill the catalog out.
- Earnings seeding: the statement lines are the distributor's own itemized ledger figures ($32.31 YouTube Ads, $3.07 YouTube Red, $0.09 Facebook) plus a $1.80 remainder line labeled unitemized for the Nov 2025 to Aug 2026 support-ledger snapshot of $37.27, plus the $18.65 Sep-Oct 2026 increment from the corrected app Bank total of $55.92, also unitemized because the screenshot does not itemize it. Both snapshots stay labeled by their windows instead of one number silently replacing the other; see the correction entry below.
- Earning event dates: the support ledger covers activity from November 2025 through August 2026 without per-line activity dates, so the seeded events use the window end (2026-08-31) as the activity date and the ledger date (2026-10-31) as the reported date, with the evidence note saying exactly that. The two-date design exists so real imports never have to do this.
- Sync dataset: the Crucial Music batch is ingested as tracking data only. Aries stated on 2026-12-06 that he did not know Crucial and had not asked for them, then authorized building the distribution app; the batch therefore lives in the sync module as its first dataset with its blockers recorded (BMI IPI visibility, account password), and nothing has been submitted anywhere. Submission, if it ever happens, goes through Crucial's own system outside this codebase.
- Reactor: named in the social module only as the renderer plug-in interface. The Reactor directory was not read into, modified, or executed in this build.

## 2026-12-06: Correction, earnings reseeded to the corrected Bank total

Aries corrected the earnings figure the same day, with primary evidence: a screenshot of his DistroKid app Bank page (December 6, 2026) showing Total Earnings of $55.92 for November 2025 through October 2026, Withdrawals $0.00, and "We owe you $55.92 minus Tipalti fees." The corrected DistroKid money map (its CORRECTION section) retains the $37.27 figure used in the first seed only as the earlier snapshot: DistroKid support's October 31, 2026 ledger message, covering November 2025 through August 2026.

The reseed keeps both snapshots honestly labeled by their windows rather than silently swapping one number for another. The four original lines stand as the Nov 2025 to Aug 2026 support-ledger snapshot ($37.27, itemized lines plus the $1.80 unitemized remainder). A fifth line carries the $18.65 difference as the Sep-Oct 2026 increment, unitemized because the screenshot does not itemize it by store, with the activity date at the window end (2026-10-31) and the reported date at the screenshot date (2026-12-06). The demo statement window now runs 2025-11-01 to 2026-10-31 and reconciles exactly at the 15 percent default: gross $55.92, pool share $8.39, artist share $47.53, closing balance $47.53. The analytics import reconciles independently to the same $55.92. A statement restricted to the old window (Nov 2025 to Aug 2026) still totals exactly $37.27, which is what makes the snapshot labeling true rather than decorative; the royalties test suite asserts both windows.

## 2026-12-06: Amendment, the procurement model

Aries asked directly whether the entire sourcing and procurement model had been coded, everything from metadata tracking to licensing with the stores, and whether every expense was mapped to its proper supplier. It had not: v1 carried no supplier mapping at all, which the README said in C10's neighborhood but never as its own item. This amendment builds it.

What was built: lucid_distribution/procurement.py plus data/procurement.json, a 41-line supplier registry researched the same day from the providers' own public pages (every figure carries its source page and the date checked, 2026-12-06), and an expense model on top of it. The registry maps the delivery backend (seven published LabelGrid plans, two Audicient plans, Revelator's published tiers, FUGA and SonoSuite as quote lines), ISRC issuance (the service's own US ISRC Manager appointment, priced from the RIAA terms at $200 per block of 1,000 codes low volume and $2,000 per block of 100,000 high volume), UPC issuance (backend-assigned in the baseline; GS1's own prefix priced as the independence option), the DDEX feed (free implementation licence; the backend generates the feed), Content ID administration (included through the backend at an 80/20 UGC split on LabelGrid deals; the direct YouTube route recorded with its eligibility bar), three payout rails (Stripe Connect as the priced baseline, Tipalti, Wise), S3 storage and egress at AWS list prices, royalty ingestion, hosting, and support.

Discipline enforced in code: a cost line with no source page cannot be constructed unless it is QUOTE_REQUESTED (and then it must carry no cost figure at all) or an explicitly unpriced UNVERIFIED line with no figures. Quote outreach for the quote-only lines was authorized by Aries on 2026-12-06 and runs from the main chat through his Gmail; this build contacted no one, created no account, and spent nothing, and the registry marks those lines QUOTE_REQUESTED to say exactly that.

Model results at the stated catalog assumptions (20 catalog tracks per artist, 2 releases and 20 new tracks per artist per year, monthly payouts): the cheapest eligible published backend is LabelGrid Basic at founding scale and LabelGrid Pro from 2,000 tracks (cash selection; Pro's 10 percent retention against Custom's 5 percent is reported, not hidden). Annual mapped cost per artist falls from $426.44 (1 artist) to $32.86 (1,000 artists). Break-even gross royalty volume per artist per year at the 15 percent default: $3,392.70 / $535.74 / $290.63 / $246.93 at rosters of 1 / 10 / 100 / 1,000. At 10 percent and 100 artists: $439.67. At 20 percent and 100 artists: $217.06. Break-even minimality is proven exactly in tests (the computed gross covers; one cent less does not). Full suite: 109 tests, all passing (79 pre-existing, untouched, plus 30 new).

What this does not change: no supplier is signed, no quote has been received, delivery to real stores remains UNPROVEN (C10), and payout disbursement remains unintegrated. The reality plan for everything beyond the model is at ~/workspace/research/distribution-company-reality-plan-2026-12-06.md and the build log at ~/workspace/research/distribution-procurement-build-log-2026-12-06.md.

## Not done in this pass, deliberately

- No GitHub repository created or pushed; the content is ready for the founder's publish word.
- No backend delivery partner contacted; quotes are a planning-day action in the goal record, and the delivery claim stays UNPROVEN until one is signed.
- No payout rail integrated; withdrawals are accounting records in the model, labeled as such.
- No contact with any artist, vendor, or platform.
