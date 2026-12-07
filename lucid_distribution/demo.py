"""The founding demonstration: the whole service, run end to end on the
founding artist's evidenced catalog and evidenced earnings.

Run it with: python3 -m lucid_distribution
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .analytics import load_seed_import
from .founding import default_data_dir, load_founding_catalog, load_founding_events
from .kindling import KindlingRegistry
from .money import format_cents
from .principles import ArtistAccount, ServiceConfig
from .royalties import RoyaltyEngine
from .social import DailyLoopPlanner
from .syncpitch import load_pitch_book
from .toolkit import ToolkitRegistry

STATEMENT_START = date(2025, 11, 1)
STATEMENT_END = date(2026, 10, 31)
GENERATED_ON = date(2026, 12, 6)
LOOP_START = date(2026, 12, 7)


@dataclass
class DemoResult:
    artist: object
    catalog: object
    account: ArtistAccount
    engine: RoyaltyEngine
    statement: object
    kindling_model: object
    pitch_book: object
    analytics_book: object
    post_package: object
    toolkit_registry: object

    def render_text(self) -> str:
        out = []
        out.append("=" * 72)
        out.append("MUSIC DISTRIBUTION SERVICE: FOUNDING DEMONSTRATION")
        out.append("Founding artist: Aries Hilton (Frozen In Flames), Lucid Triangulation Records")
        out.append("Founding catalog: the five DistroKid-evidenced albums, 61 tracks,")
        out.append("plus the single Source ID. Earnings: the distributor's own itemized")
        out.append("support ledger (Nov 2025 to Aug 2026) and its app Bank total")
        out.append("(Nov 2025 to Oct 2026, screenshot December 6, 2026).")
        out.append("=" * 72)
        out.append("")
        out.append("CATALOG")
        for release in self.catalog.releases():
            total = release.catalog_track_count
            out.append(
                f"  {release.title} ({release.release_type.value}): "
                f"{total} track{'s' if total != 1 else ''} in the evidenced catalog, "
                f"{release.seeded_track_count} individually named in the record"
            )
        out.append("")
        out.append(self.statement.render_text())
        out.append("")
        out.append(
            f"Artist balance after the statement: "
            f"{format_cents(self.engine.artist_balance_cents(self.artist.artist_id))} "
            f"(visible, withdrawable, no minimum, no debt)"
        )
        out.append(
            f"Collective reinvestment pool: {format_cents(self.engine.pool_balance_cents())} "
            f"(funds the model and the platform for the whole roster)"
        )
        out.append("")
        out.append("KINDLING MODEL")
        model = self.kindling_model
        out.append(
            f"  {model.model_id}: owner {model.owner_id}, version {model.version}, "
            f"registered {model.created_on}, annual fine-tune cycle of 365 days"
        )
        out.append("")
        out.append("SYNC PITCHES (tracked, not submitted)")
        for pitch in self.pitch_book.pitches_for("Crucial Music"):
            out.append(f"  {pitch.track_title}: status {pitch.status.value}, submitted date: none")
        out.append("")
        out.append(self.analytics_book.statement_view().render_text())
        out.append("")
        out.append("SOCIAL DISTRIBUTION: FIRST PACKAGE OF THE DAILY LOOP")
        pkg = self.post_package
        out.append(f"  {pkg.scheduled_date}: {pkg.track_title} on {pkg.platform}, mode {pkg.audio_mode.value}")
        out.append(f"  Sound instruction: {pkg.sound_instruction}")
        out.append(f"  Video status: {pkg.video_status} (Reactor plug-in point)")
        out.append("")
        out.append("TOOLKIT REGISTERED FOR ARTISTS")
        for entry in self.toolkit_registry.entries():
            out.append(
                f"  {entry.name}: tool {entry.tool_status.value}, "
                f"service integration {entry.service_integration.value}"
            )
        out.append("")
        out.append("WHAT REMAINS UNPROVEN")
        out.append("  DSP delivery to real stores is UNPROVEN: no backend delivery")
        out.append("  partner is signed, so no release in this system has been")
        out.append("  delivered to a store by this service.")
        out.append("  Real-world payout disbursement is UNPROVEN: the accounting")
        out.append("  model records withdrawals; no bank or payout rail is integrated.")
        out.append("  Kindling model training is UNPROVEN inside this service: the")
        out.append("  registry, ownership, and cadence are real; training executes")
        out.append("  inside Kindling itself.")
        out.append("  Reactor video rendering through this pipeline is UNPROVEN:")
        out.append("  the plug-in interface is defined and the render is interface-only.")
        out.append("  TikTok posting is UNPROVEN as an automated act: this system")
        out.append("  produces post packages; posting happens through the platform.")
        return "\n".join(out)


def run_founding_demo(data_dir=None) -> DemoResult:
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    artist, catalog = load_founding_catalog(data_dir / "founding_catalog.json")
    config = ServiceConfig()
    account = ArtistAccount(artist_id=artist.artist_id)
    engine = RoyaltyEngine(config)
    engine.register_account(account)
    for event in load_founding_events(artist.artist_id, data_dir / "founding_catalog.json"):
        engine.record_event(event)
    statement = engine.generate_statement(
        artist.artist_id, STATEMENT_START, STATEMENT_END, generated_on=GENERATED_ON
    )
    kindling = KindlingRegistry()
    model = kindling.register_model(
        artist_id=artist.artist_id,
        on_date=date(2025, 12, 5),
        release_ids=[r.release_id for r in catalog.releases()],
    )
    pitch_book = load_pitch_book(data_dir / "sync_pitches.json")
    analytics_book = load_seed_import(data_dir / "distrokid_import.json")
    planner = DailyLoopPlanner()
    packages = planner.plan(
        ["Become Real", "LET YOUR SPIRIT GLIDE (Ultra)", "Freedom For Anti Hero"],
        artist_id=artist.artist_id,
        start_date=LOOP_START,
        caption_for=lambda title: f"{title}. One song a day from the founding catalog.",
    )
    toolkit_registry = ToolkitRegistry.load(data_dir / "toolkit.json")
    return DemoResult(
        artist=artist,
        catalog=catalog,
        account=account,
        engine=engine,
        statement=statement,
        kindling_model=model,
        pitch_book=pitch_book,
        analytics_book=analytics_book,
        post_package=packages[0],
        toolkit_registry=toolkit_registry,
    )
