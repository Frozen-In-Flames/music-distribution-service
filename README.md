# Music Distribution Service

A music distribution service core, built under Lucid Triangulation Records, that differs from incumbent distributors in two ways that are enforced in code rather than promised in marketing. First, the royalty model is a percentage of earnings inside a fixed 10 to 20 percent band, never a paywall, and the data model contains no debt, recoupment, or amount-owed field anywhere, so an artist can never end up owing the service for distributing their own music. Second, artists who distribute here also get the open-source music and video toolkit (VariTheory, fif-ears, Reactor, the Channel Strip, the Scale System, and Kindling), and every artist gets a Kindling custom model trained on their own catalog, which the artist owns permanently.

The founding catalog is the founding artist's own: Aries Hilton (Frozen In Flames), 700+ songs released, with the five DistroKid-evidenced albums (61 tracks) seeded from the distributor's own notices and the earnings seeded from the distributor's own support ledger and app Bank record.

## Claims

**C1. Percentage, not paywall.** The service share is a percentage of royalties, configurable only inside the founding band of 10 to 20 percent. Default in v1: 15 percent. A configuration outside the band cannot be constructed.
Status: PROVEN in code and tests (test_principles.TestRateBand).

**C2. No debt trap.** No data structure in this service carries a debt, recoupment, or amount-owed field for an artist. Balances are built only from earnings and withdrawals and cannot go negative; an overdraft withdrawal is refused.
Status: PROVEN in code and tests (test_principles.TestNoDebtAnywhere, test_royalties.TestWithdrawalsAndPool).

**C3. Lapse stops the work, never the ownership or the earnings.** When an artist stops paying: new submissions stop, Kindling evolution pauses, and nothing else happens. There is no takedown path, no earnings shutoff, and no ownership change anywhere in the lapse machinery. A lapsed artist keeps earning on the catalog already out.
Status: PROVEN in code and tests (test_principles.TestLapseSemantics, test_royalties.TestEarningEvents.test_lapsed_artist_still_accrues_earnings, test_kindling ownership tests). Backend-dependency note (Dec 13, 2026): ownership, model, and earnings are absolute and ours to guarantee. Store presence during bridge phases runs through a delivery supplier and is protected by a continuity reserve plus migration inside the supplier termination window, stated in those words in artist terms. Store presence becomes fully ours to guarantee only at Phase 4 of the evolution roadmap below. Non-renewal model (Dec 13, 2026): an artist who stops paying switches to non-commercial status instead of takedown. Commercial distribution, new submissions, monetization, Content ID claiming, and Kindling evolution pause; the catalog stays present and reactivatable on the same ISRCs, ownership, model, and accrued earnings untouched. A priced non-commercial retention tier in place of the supplier 60-day termination takedown is a named negotiation claim with the bridge supplier.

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

**C10. Delivery to real stores.** UNPROVEN. No backend delivery partner is signed. Nothing in this repository has delivered a release to Spotify, Apple Music, or any other store, and no claim in this README should be read as saying otherwise. Strongest written quote on file (Dec 13, 2026): ToneGrid Pro, $399/mo plus 5.5 percent net royalty fee, 10,000 releases, custom domain, production API, 150+ stores, YouTube through a direct deal plus Merlin for human releases only, Content ID 15 percent replacing the distribution fee, payout 60 to 90 days with a $100 platform minimum, termination takedown within 60 days. Signature is gated on written catalogue-survival or wind-down terms, bounded fraud clause, server-side API confirmation, and export format. The supplier is a bridge with an exit date and exit data, never the business.

**C11. Every expense is mapped to a supplier, and coverage is computed, not asserted.** The procurement module carries a supplier registry (data/procurement.json, 44 lines) mapping every expense of running the service to its supplier: delivery backend, ISRC issuance, UPC issuance, DDEX feed, Content ID administration, payout rail, storage and bandwidth, royalty ingestion, hosting, and support. Every priced line was read from the provider's own published page on 2026-12-06 and carries its source and date; a line whose provider publishes no price is marked QUOTE_REQUESTED and carries no invented number, and the registry refuses to construct a cost line with no source at all. The expense model prices rosters of 1, 10, 100, and 1,000 artists at stated catalog assumptions, selects the cheapest eligible published-price backend at each scale, and computes the break-even gross royalty volume per artist at 10, 15, and 20 percent. At the 15 percent default, break-even gross per artist per year is $3,392.70 at a one-artist roster, $535.74 at 10, $290.63 at 100, and $246.93 at 1,000.
Status: PROVEN in code and tests (test_procurement, 30 tests) for the registry, the selection, and the arithmetic, with break-even minimality proven exactly (the computed gross covers; one cent less does not). The model is built from published terms plus dated written quotes (ToneGrid, Dec 13, 2026, status QUOTED in the registry): no supplier is signed and C10 stands unchanged.

**C12. Proposed business model: bridge economics inside the band, human-only distribution, phased independence, no subsidy.** The artist-facing share stays one number inside the 10 to 20 percent band; a bridge supplier percentage and subscription come out of the service share, never billed to artists, never recorded as artist debt, and there is no fixed yearly fee: a user pays the share of what they earn and nothing else ($0 gross pays $0; $100 gross at 15 percent pays $15/yr; $504 gross pays $75.60/yr). There is no founder subsidy. Measured break-even roster gross at the 15 percent default is ToneGrid Starter $1,986.67/mo ($23,840/yr; $149/mo plus 7.5 percent, 2,000 releases, no API), Pro $4,200/mo ($50,400/yr; $399/mo plus 5.5 percent), Scale $8,410.53/mo ($100,926.32/yr; $799/mo plus 5.5 percent); at 20 percent Starter breaks even at $1,192/mo and Pro at $2,751.72/mo. Starter is cheapest until $12,500/mo gross, 2,000 releases, or a production-API requirement forces Pro; Scale only above 10,000 releases. Artists needed at the founding-catalog average of $55.92/yr gross: 427 on Starter at 15 percent, 902 on Pro; at $504/yr average gross, 48 on Starter. The start gate refuses to sign any supplier plan until signed commitments with evidenced catalog gross cover break-even and cash on hand covers six months of subscription runway through the 60 to 90 day payout lag (Starter $894, Pro $2,394); below the gate the service builds the waitlist, standards layer, and backup at zero supplier cost instead of signing and hoping. Content ID disclosure, ToneGrid email only: the Dec 13, 2026 email states a fee of 15 percent of Content ID revenue, replacing the Standard Distribution Fee on that revenue and only if used, on every plan, for releases with no AI-generated music, with YouTube reached through ToneGrid direct deal with YouTube and through Merlin. The email does not state a YouTube percentage, and it does not define the Content ID revenue base, so no artist percentage of original advertising revenue is quoted from it and none is encoded in this repository. The disclosed 20 percent platform sub-rate applies to the Content ID revenue amount as reported, with the supplier 15 points inside it and 5 points to the pool: on $100 of reported Content ID revenue, supplier receives $15, pool $5, and artist $80. What YouTube retains before that reported amount, and whether the base is gross, net, or paid out, must be confirmed by ToneGrid in writing before signing and disclosed on statements. At a 15 percent platform total the pool retains nothing on Content ID revenue because the supplier alone takes 15 points of the reported amount. Distribution accepts human-authored music only; each artist Kindling model is built for research and creation support and its output is flagged non-distributable with no code path to submission. Payout lag of 60 to 90 days is disclosed with dated statements; the $100 minimum is platform-level and pooled, no per-artist minimum, no advances. Continuity reserve and migration playbook are funded from accumulated pool surplus before scale-up, inside the 60-day termination window.
Status: PROVEN for the arithmetic, start gate, plane separation, and claim wording in code and tests (test_business_model, 19 tests). UNPROVEN for delivery, supplier signature, and every phase gate below.

**C13. Artist cloud backup and zero-charge port-out, independent of the supplier.** The service manually holds a copy of every song and its metadata in cloud storage that is not connected to ToneGrid or any delivery supplier, copied at ingest before supplier submission and verified by SHA-256. On artist non-renewal or stop-pay, the catalog switches to non-commercial status and the backup remains the artist non-commercial copy; it is never deleted as leverage. Port-out delivers a package of audio masters, metadata JSON, and a hashed manifest at zero charge, creating no balance owed, so leaving never requires the supplier permission and cannot become a debt trap. The backup target refuses construction if supplier-connected.
Status: PROVEN for the manifest, hash verification, package round-trip, refusal of missing or altered audio, and zero-charge lapse state in code and tests (test_backup). UNPROVEN for the live cloud storage adapter and operational backup of real artist masters, which require the chosen bucket and ingest integration.

**C14. Port-out ends handling; non-payment is portable; deletion is explicit.** Port-out passes the artist their last recorded data and then we no longer handle metadata or anything else for that catalog: no updates, corrections, delivery management, or finding a new distributor, which is the artist next step if needed. An artist who cannot pay is not in a debt trap: non-payment opens the last recorded portable snapshot, the backup is retained, no balance is created, and the account is not deleted. Deleting the entire account is different from not paying: only an explicit artist account-deletion request deletes their songs and metadata from the backup cloud, and only that artist objects are deleted.
Status: PROVEN for the three distinct exit states, last-recorded port-out terms, non-payment portable state, and explicit-only deletion planning in code and tests (test_backup, 15 tests). UNPROVEN for live cloud deletion execution, which requires the chosen bucket adapter.

## Evolution roadmap (supplier as bridge only)

We own every layer except the store pipe, then earn the pipe. Each phase removes one dependency and is gated by measured volume, not hope.

- Phase 0, bridge: starts only when the no-subsidy start gate clears (committed gross at or above break-even, six months subscription runway in cash); supplier monthly only, Starter first, fee inside the service share, continuous export of catalog, metadata, ISRC/UPC, and royalty history, migration playbook rehearsed. Gate out: roster gross measured, delivery QC error rate near zero, statements reconciled monthly.
- Phase 1, own the standards layer (months 3 to 12, parallel): DDEX ERN generation and DSR ingestion into the royalty ledger, own ISRC registrant and GS1 UPC prefixes, QC and fraud screening. Gate out: ERN packages validate against schemas, DSR ingestion reconciles to supplier statements to the cent.
- Phase 2, Merlin membership when eligible: collective licensing at 1.5 percent admin with trade association membership; the supplier percentage disappears. At $10,000/mo gross the bridge costs $949/mo and Merlin admin is $150/mo; the difference funds engineering and reserve inside the band.
- Phase 3, direct DSP deals, volume-gated: specialist stores first, direct major deals and direct Content ID when volume and evidence force the conversation.
- Phase 4, supplier becomes optional commodity: catalogue survival stops being a negotiation and the lapse promise is fully ours to guarantee.

Claims as revised Dec 13, 2026: ownership, model, and earnings absolute; store presence backend-dependent during bridge phases and protected by reserve plus migration; human-authored distribution only with artist AI research separate; payout lag and pooled threshold disclosed; Content ID sub-rate disclosed on reported Content ID revenue, with the ToneGrid email stating no YouTube percentage and no base definition. Nothing is claimed beyond what the current phase controls.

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
- `lucid_distribution/backup.py`: artist cloud backup independent of the delivery supplier. Song and metadata copies with SHA-256 manifest, non-commercial lapse state, zero-charge last-recorded port-out package with hash verification, supplier-connected targets refused, and the three distinct exits: non-payment opens the portable snapshot, port-out ends metadata handling, explicit account deletion alone deletes the cloud copy.
- `lucid_distribution/business_model.py`: the Dec 13, 2026 proposed model as code. Bridge economics with the supplier fee inside the service share, exact break-even, Content ID split of reported Content ID revenue with the sub-rate at the band ceiling, and no YouTube percentage encoded because the ToneGrid email states none, human/research plane separation, continuity reserve, evolution phases, and revised claim wording.
- `lucid_distribution/procurement.py`: the supplier registry and expense model. Every expense line mapped to its supplier with source and date, quote-only lines marked QUOTE_REQUESTED with no invented numbers, backend selection at catalog scale, and exact break-even computation inside the founding band.
- `data/`: the seed datasets, each carrying its evidence and source notes inside the file.

## Proofs

- Test suite: 143 tests, all passing, run with the standard library only: `python3 -m unittest discover -s tests`.
- Founding demonstration: `python3 -m lucid_distribution` runs the full pipeline and its captured output is in examples/demo_output.txt. The statement it generates reconciles exactly: gross $55.92 (the corrected DistroKid Bank total, Nov 2025 to Oct 2026 per the December 6, 2026 app screenshot), pool share $8.39 at the 15 percent default, artist share $47.53, closing balance $47.53.
- The analytics import of the same record reconciles independently to the same $55.92, with YouTube at $35.38, Facebook at $0.09, the $1.80 remainder of the Nov 2025 to Aug 2026 support-ledger snapshot ($37.27) carried openly as unitemized because that ledger does not itemize it, and the $18.65 Sep-Oct 2026 increment carried as its own unitemized row because the app screenshot does not itemize it by store.
- Negative controls in the suite: out-of-band rates are refused, overdrafts are refused, pool overspend is refused, malformed ISRC and UPC codes are refused, duplicate ISRCs are refused, a fourth pitch in a capped cycle is refused, a blocked pitch cannot be marked submitted, an early fine-tune is refused, and a fine-tune while lapsed is refused.
- Procurement proofs (test_procurement): a supplier line with no source is refused at construction; a QUOTE_REQUESTED line carrying any cost figure is refused; scenario totals equal the sum of their lines at every scale; break-even gross at each band point covers exactly and fails one cent below; out-of-band break-even requests are refused by the same band validation as the royalty engine.

## What remains UNPROVEN

- DSP delivery to real stores (C10): no backend partner signed. The procurement model prices the options from published terms; pricing a pipe is not signing for one.
- Quoted prices for the remaining quote-only suppliers (FUGA, SonoSuite, Revelator, LabelGrid Imprint, payout rails): outreach in flight outside this repository; the registry carries no numbers for these lines until a real quote lands. ToneGrid quoted in writing Dec 13, 2026 and recorded as QUOTED; Symphonic and Vydia automated receipts only, no terms yet.
- Real-world payout disbursement: the accounting model records withdrawals; no bank or payout rail (Tipalti or other) is integrated.
- Kindling model training inside this service: registry, ownership, and cadence are real; training executes inside Kindling.
- Reactor rendering through the social pipeline: the interface is defined; the Reactor directory was not touched in this build.
- Automated TikTok posting: the system produces post packages; posting happens through the platform.
- The exact royalty rate: 15 percent is the stated default inside the founder's 10 to 20 percent band. GOAL.md leaves the final rate to planning day, when a backend delivery quote exists. The procurement model now bounds what the quotes must beat: at published terms the service covers its mapped costs at 15 percent once an artist's catalog grosses roughly $291 a year at a 100-artist roster, and the final rate decision can be made against the quoted backend retention when it lands.

## Running it

```bash
python3 -m unittest discover -s tests   # 143 tests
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

The model in one line: a creation home and a distributor in one place, where artists stay because their working catalog lives and evolves there, not because they are trapped. Human music is distributed; each artist's own model is built for research and creation support and is not distributed through the platform.

## Layout

```
lucid_distribution/   the service core (money, principles, catalog,
                      royalties, kindling, analytics, syncpitch,
                      social, toolkit, procurement, founding, demo)
data/                 seed datasets with evidence notes
tests/                135 standard-library tests
examples/             captured founding demonstration output
BUILD-NOTES.md        dated build record, including artist corrections
```

License: Apache-2.0.
