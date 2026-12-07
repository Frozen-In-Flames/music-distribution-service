# Music Distribution Service

A music distribution service core, built under Lucid Triangulation Records, that differs from DistroKid, TuneCore, and UnitedMasters in two ways that are enforced in code rather than promised in marketing. First, the royalty model is a percentage of earnings inside a fixed 10 to 20 percent band, never a paywall, and the data model contains no debt, recoupment, or amount-owed field anywhere, so an artist can never end up owing the service for distributing their own music. Second, artists who distribute here also get the open-source music and video toolkit (VariTheory, fif-ears, Reactor, the Channel Strip, the Scale System, and Kindling), and every artist gets a Kindling custom model trained on their own catalog, which the artist owns permanently.

The founding catalog is the founding artist's own: Aries Hilton (Frozen In Flames), 700+ songs released, with the five DistroKid-evidenced albums (61 tracks) seeded from the distributor's own notices and the earnings seeded from the distributor's own support ledger and app Bank record.

## Claims

**C1. Percentage, not paywall.** The service share is a percentage of royalties, configurable only inside the founding band of 10 to 20 percent. Default in v1: 15 percent. A configuration outside the band cannot be constructed.
Status: PROVEN in code and tests (test_principles.TestRateBand).

**C2. No debt trap.** No data structure in this service carries a debt, recoupment, or amount-owed field for an artist. Balances are built only from earnings and withdrawals and cannot go negative; an overdraft withdrawal is refused.
Status: PROVEN in code and tests (test_principles.TestNoDebtAnywhere, test_royalties.TestWithdrawalsAndPool).

**C3. Lapse stops the work, never the ownership or the earnings.** When an artist stops paying: new submissions stop, Kindling evolution pauses, and nothing else happens. There is no takedown path, no earnings shutoff, and no ownership change anywhere in the lapse machinery. A lapsed artist keeps earning on the catalog already out.
Status: PROVEN in code and tests (test_principles.TestLapseSemantics, test_royalties.TestEarningEvents.test_lapsed_artist_still_accrues_earnings, test_kindling ownership tests).

**C4. The pool is collective.** The percentage funds the model and the platform for the whole roster, per the founding correction of November 16, 2026 ("reinvested into the model and the platform not just them"). The pool is a separate account: pool spending never touches an artist balance, and an artist balance is never spent as pool money.
Status: PROVEN in code and tests (test_royalties.TestWithdrawalsAndPool).

**C5. Dated, transparent statements.** Every earning event carries an activity date and a reported date, so reporting lag is visible on the statement instead of hidden by it. Every statement names its window and reconciles exactly: gross equals pool share plus artist share.
Status: PROVEN in code and tests (test_royalties.TestStatements), and demonstrated end to end in examples/demo_output.txt.

**C6. One custom model per artist, owned by the artist, on an annual cycle.** The Kindling registry registers one model per artist with the artist as owner. A fine-tune is refused before a full year of catalog accumulates (never a weak model), refused while the account is lapsed (evolution is what stops), and the renewal generative review queues a cover and a remaster of every full album so renewal is judged on demonstrated growth the artist can hear.
Status: PROVEN for the registry, ownership, cadence, and lapse rules (test_kindling). Model training itself executes inside Kindling and is UNPROVEN inside this service.

**C7. The per-app view the incumbent stopped showing, rebuilt externally.** The analytics module imports the account holder's own distributor reports (report downloads and email reports; no public DistroKid API is assumed, because none is offered) and reconstructs per-platform, per-release earnings tables plus usage metrics with their basis labeled, distributor-reported or artist-reported.
Status: PROVEN in code and tests (test_analytics), with the founding artist's DistroKid record as the first import, reconciling to the corrected $55.92 Bank total (Nov 2025 to Oct 2026, per the December 6, 2026 app screenshot), with the earlier $37.27 support-ledger snapshot (Nov 2025 to Aug 2026) kept labeled inside it by its window.

**C8. Sync pitches tracked, never auto-submitted.** The sync module ingests prepared pitch batches with target terms and per-cycle caps enforced, tracks status, and refuses to mark a pitch submitted while blockers stand. This system submits nothing anywhere.
Status: PROVEN in code and tests (test_syncpitch). The first dataset is the prepared Crucial Music batch of 2026-12-06, all three pitches PREPARED, submitted date none.

**C9. The daily social loop as a pipeline stage.** A catalog track goes in and a complete TikTok post package comes out, shaped so the post pays: the sound is attached from TikTok's own library inside the TikTok UI (the library use that pays through distribution at full pass-through), never baked into an uploaded video by default. Video rendering plugs in through a defined interface where Reactor connects.
Status: PROVEN for package construction and the daily planner (test_social). The Reactor connection is interface-only in v1, and automated posting is UNPROVEN.

**C10. Delivery to real stores.** UNPROVEN. No backend delivery partner is signed. Nothing in this repository has delivered a release to Spotify, Apple Music, or any other store, and no claim in this README should be read as saying otherwise. The backend decision (white-label infrastructure versus direct deals) is a planning question with named options in the goal record; the toolkit sits on top of whichever backend is chosen and does not itself deliver music to stores.

**C11. Every expense is mapped to a supplier, and coverage is computed, not asserted.** The procurement module carries a supplier registry (data/procurement.json, 41 lines) mapping every expense of running the service to its supplier: delivery backend, ISRC issuance, UPC issuance, DDEX feed, Content ID administration, payout rail, storage and bandwidth, royalty ingestion, hosting, and support. Every priced line was read from the provider's own published page on 2026-12-06 and carries its source and date; a line whose provider publishes no price is marked QUOTE_REQUESTED and carries no invented number, and the registry refuses to construct a cost line with no source at all. The expense model prices rosters of 1, 10, 100, and 1,000 artists at stated catalog assumptions, selects the cheapest eligible published-price backend at each scale, and computes the break-even gross royalty volume per artist at 10, 15, and 20 percent. At the 15 percent default, break-even gross per artist per year is $3,392.70 at a one-artist roster, $535.74 at 10, $290.63 at 100, and $246.93 at 1,000.
Status: PROVEN in code and tests (test_procurement, 30 tests) for the registry, the selection, and the arithmetic, with break-even minimality proven exactly (the computed gross covers; one cent less does not). The model is built from published terms only: no supplier is signed, no quote has been received yet, and C10 stands unchanged. Quote outreach for the QUOTE_REQUESTED lines was authorized by the founder on 2026-12-06 and runs outside this repository.

## Implications

- Because the share is a percentage of earnings that exist, the mechanism itself can never put an artist underwater. Principle 1 holds by arithmetic, not by policy.
- Because the pool is collective, contributing artists fund the evolution they receive, and an artist who stops contributing fairly stops receiving the enrichment while keeping everything they own. That is what makes the lapse cutoff just, in the founder's framing.
- Because statements show both dates on every event, an artist can see the difference between a store being slow and the service being slow. The founding artist's own DistroKid stall (YouTube royalties undated for months) is the documented failure this design answers.
- Because each artist's model is trained on their own catalog with consent and owned by them, the artist count and the custom-model count are the same number, and the corpus the company tunes on compounds with every annual cycle.
- The honest limit: until a backend partner is signed (C10), this is the platform core and the accounting, model, pitch, analytics, and social machinery around a delivery pipe that does not exist yet. The procurement model (C11) prices that pipe from published terms and names exactly what it costs to run; it does not conjure the pipe into existence.

## Methods

- `lucid_distribution/money.py`: integer-cent money and the percentage split (pool share rounded half up, artist receives the remainder, parts always sum to the gross).
- `lucid_distribution/principles.py`: the founding constitution as code. The rate band, the default rate, and the complete lapse contract on ArtistAccount.
- `lucid_distribution/catalog.py`: artists, releases, and tracks with ISRC and UPC/EAN validation (including check digits), duplicate-ISRC rejection across the catalog, a DDEX-informed field set, and honest partial seeding (an evidenced catalog track count can exceed the individually named tracks, and the gap is a number, not an invention).
- `lucid_distribution/royalties.py`: earning events, the split ledger, the separate collective pool, withdrawals against visible balances, and dated statement generation with explicit windows.
- `lucid_distribution/kindling.py`: the per-artist model registry, ownership, the 365-day fine-tune cadence, lapse behavior, and the renewal generative review manifest.
- `lucid_distribution/analytics.py`: report import (tab or comma separated, tolerant header mapping, platform normalization) and the reconstructed per-app statement view, with basis labels preserved end to end.
- `lucid_distribution/syncpitch.py`: pitch targets with published terms, per-cycle caps, status tracking, and blocker-gated submission marking.
- `lucid_distribution/social.py`: post package construction with the library-sound rule enforced, house caption rules enforced (no em dashes, no forbidden hashtags), the daily loop planner, and the VideoRenderer plug-in interface.
- `lucid_distribution/toolkit.py`: the toolkit registry, keeping tool status and service integration as separate, honestly labeled axes.
- `lucid_distribution/founding.py` and `demo.py`: the founding artist's evidenced catalog and earnings as seed data, and the end-to-end demonstration that runs the whole service over them.
- `lucid_distribution/procurement.py`: the supplier registry and expense model. Every expense line mapped to its supplier with source and date, quote-only lines marked QUOTE_REQUESTED with no invented numbers, backend selection at catalog scale, and exact break-even computation inside the founding band.
- `data/`: the seed datasets, each carrying its evidence and source notes inside the file.

## Proofs

- Test suite: 109 tests, all passing, run with the standard library only: `python3 -m unittest discover -s tests`.
- Founding demonstration: `python3 -m lucid_distribution` runs the full pipeline and its captured output is in examples/demo_output.txt. The statement it generates reconciles exactly: gross $55.92 (the corrected DistroKid Bank total, Nov 2025 to Oct 2026 per the December 6, 2026 app screenshot), pool share $8.39 at the 15 percent default, artist share $47.53, closing balance $47.53.
- The analytics import of the same record reconciles independently to the same $55.92, with YouTube at $35.38, Facebook at $0.09, the $1.80 remainder of the Nov 2025 to Aug 2026 support-ledger snapshot ($37.27) carried openly as unitemized because that ledger does not itemize it, and the $18.65 Sep-Oct 2026 increment carried as its own unitemized row because the app screenshot does not itemize it by store.
- Negative controls in the suite: out-of-band rates are refused, overdrafts are refused, pool overspend is refused, malformed ISRC and UPC codes are refused, duplicate ISRCs are refused, a fourth pitch in a capped cycle is refused, a blocked pitch cannot be marked submitted, an early fine-tune is refused, and a fine-tune while lapsed is refused.
- Procurement proofs (test_procurement): a supplier line with no source is refused at construction; a QUOTE_REQUESTED line carrying any cost figure is refused; scenario totals equal the sum of their lines at every scale; break-even gross at each band point covers exactly and fails one cent below; out-of-band break-even requests are refused by the same band validation as the royalty engine.

## What remains UNPROVEN

- DSP delivery to real stores (C10): no backend partner signed. The procurement model prices the options from published terms; pricing a pipe is not signing for one.
- Quoted prices for the quote-only suppliers (FUGA, SonoSuite, Revelator setup and distribution fees, Tipalti per-payment fees, Wise Platform per-route fees, LabelGrid Imprint): outreach authorized 2026-12-06 and in flight outside this repository; the registry carries no numbers for these lines until a real quote lands.
- Real-world payout disbursement: the accounting model records withdrawals; no bank or payout rail (Tipalti or other) is integrated.
- Kindling model training inside this service: registry, ownership, and cadence are real; training executes inside Kindling.
- Reactor rendering through the social pipeline: the interface is defined; the Reactor directory was not touched in this build.
- Automated TikTok posting: the system produces post packages; posting happens through the platform.
- The exact royalty rate: 15 percent is the stated default inside the founder's 10 to 20 percent band. GOAL.md leaves the final rate to planning day, when a backend delivery quote exists. The procurement model now bounds what the quotes must beat: at published terms the service covers its mapped costs at 15 percent once an artist's catalog grosses roughly $291 a year at a 100-artist roster, and the final rate decision can be made against the quoted backend retention when it lands.

## Running it

```bash
python3 -m unittest discover -s tests   # 109 tests
python3 -m lucid_distribution           # the founding demonstration
```

No dependencies beyond the Python 3.11+ standard library.

## Founding principles (from GOAL.md, recorded 2026-11-16)

1. Not a debt trap: artists never end up owing the service for distributing their own music.
2. Stopping payment stops the evolution, never the ownership: no takedown as leverage, and the artist's trained model stays theirs permanently.
3. Lapsed artists keep earning: no new posts and a paused model, but earnings on the catalog already out are never shut off.
4. No fake 100 percent: a stated portion of royalties is reinvested into the model and the platform for the whole roster, not clawed back in fine print.
5. Percentage, not paywall: the share runs on a percentage, so it exists only when earnings exist.
6. Annual fine-tune, never a weak model: the custom model updates yearly, on a full year of the artist's catalog across their albums.
7. Renewal is a generative review: at renewal, the new model generates covers and remasters of the artist's full albums, and the artist judges the growth by hearing it.

The model in one line, in the founder's framing: Suno, but with distribution attached, a creation home and a distributor in one place, where artists stay because their working catalog lives and evolves there, not because they are trapped.

## Layout

```
lucid_distribution/   the service core (money, principles, catalog,
                      royalties, kindling, analytics, syncpitch,
                      social, toolkit, procurement, founding, demo)
data/                 seed datasets with evidence notes
tests/                109 standard-library tests
examples/             captured founding demonstration output
BUILD-NOTES.md        dated build record, including artist corrections
```

License: Apache-2.0.
