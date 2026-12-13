"""Artist cloud backup and port-out, independent of the delivery supplier.

Dec 13, 2026 design: the service manually holds a copy of every song and
its metadata in cloud storage that is not connected to ToneGrid or any
other delivery supplier. That separation is the fallback that makes a
supplier bridge workable without a debt trap:

- Ingest copies the audio master and a metadata snapshot into the
  backup cloud before any supplier submission, with SHA-256 hashes so
  the copy can be verified byte for byte.
- On artist non-renewal or stop-pay, the catalog switches to
  non-commercial status and the backup remains the artist's
  non-commercial copy. Nothing is deleted as leverage.
- Port-out is a package the artist can take anywhere: audio files,
  metadata JSON, and a manifest with hashes. The port-out charge is
  zero by construction, and no field records an amount owed for it.
- The backup target refuses construction if it is supplier-connected,
  so the fallback can never quietly become another supplier lock-in.

This module is the manifest, verification, and packaging core. The
storage adapter that writes objects to a chosen cloud bucket is an
operational integration; the package format and guarantees are proven
here with in-memory bytes.
"""

import hashlib
import io
import json
import zipfile
from dataclasses import dataclass, field

PORT_OUT_CHARGE_CENTS = 0


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class CloudBackupTarget:
    """Backup cloud location. Supplier-connected targets are refused."""

    provider: str
    bucket: str
    supplier_connected: bool = False

    def __post_init__(self):
        if self.supplier_connected:
            raise ValueError(
                "backup cloud must not be connected to the delivery "
                "supplier; the fallback has to survive the supplier"
            )
        if self.provider.strip().lower() == "tonegrid":
            raise ValueError("backup cloud cannot be the delivery supplier")
        if not self.bucket.strip():
            raise ValueError("backup target requires a bucket or container")


@dataclass(frozen=True)
class SongBackupRecord:
    """One manually held song copy plus its metadata snapshot."""

    artist_id: str
    release_id: str
    title: str
    audio_object_key: str
    audio_sha256: str
    audio_bytes: int
    metadata: dict = field(default_factory=dict)
    isrc: str | None = None
    status: str = "BACKED_UP"

    def __post_init__(self):
        if self.audio_bytes <= 0:
            raise ValueError("a backup record requires the audio copy")
        if len(self.audio_sha256) != 64:
            raise ValueError("audio_sha256 must be a SHA-256 hex digest")

    @classmethod
    def from_audio(cls, artist_id, release_id, title, audio: bytes,
                   metadata: dict, isrc=None) -> "SongBackupRecord":
        safe_title = "".join(
            c if c.isalnum() or c in "-_" else "-" for c in title.strip()
        ).strip("-") or "untitled"
        key = f"artists/{artist_id}/releases/{release_id}/{safe_title}.audio"
        return cls(
            artist_id=artist_id, release_id=release_id, title=title,
            audio_object_key=key, audio_sha256=sha256_hex(audio),
            audio_bytes=len(audio), metadata=dict(metadata), isrc=isrc,
        )

    def manifest_entry(self) -> dict:
        return {
            "artist_id": self.artist_id,
            "release_id": self.release_id,
            "title": self.title,
            "isrc": self.isrc,
            "audio_object_key": self.audio_object_key,
            "audio_sha256": self.audio_sha256,
            "audio_bytes": self.audio_bytes,
            "metadata": self.metadata,
            "status": self.status,
        }


def build_manifest(target: CloudBackupTarget,
                   records: list[SongBackupRecord]) -> dict:
    """Deterministic backup manifest for one artist catalog snapshot."""
    entries = sorted(
        (r.manifest_entry() for r in records),
        key=lambda e: (e["release_id"], e["title"], e["audio_object_key"]),
    )
    manifest = {
        "format": "lucid-artist-backup/1",
        "provider": target.provider,
        "bucket": target.bucket,
        "supplier_connected": False,
        "port_out_charge_cents": PORT_OUT_CHARGE_CENTS,
        "records": entries,
    }
    canonical = json.dumps(manifest, sort_keys=True).encode()
    manifest["manifest_sha256"] = sha256_hex(canonical)
    return manifest


def verify_manifest(manifest: dict) -> bool:
    digest = manifest.get("manifest_sha256")
    body = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    return digest == sha256_hex(json.dumps(body, sort_keys=True).encode())


@dataclass(frozen=True)
class NonCommercialBackup:
    """Lapse state of the backup: retained, portable, never leverage."""

    backup_retained: bool = True
    commercial_distribution: bool = False
    monetization: bool = False
    port_out_available: bool = True
    port_out_charge_cents: int = PORT_OUT_CHARGE_CENTS
    supplier_dependency: bool = False
    takedown_of_backup: bool = False
    reactivatable_same_isrcs: bool = True


def non_commercial_backup() -> NonCommercialBackup:
    return NonCommercialBackup()


# Manual operating procedure, stated so it can be audited.
BACKUP_PROCEDURE = (
    "copy audio master to backup cloud at ingest, before supplier "
    "submission",
    "snapshot full release and track metadata beside the audio copy",
    "verify SHA-256 of stored audio against the ingest hash",
    "refresh metadata snapshot on every metadata change",
    "quarterly restore test: rebuild one release from backup alone",
    "on non-renewal, switch catalog to non-commercial and keep the "
    "backup as the artist copy",
    "on port-out request, deliver the package at zero charge with "
    "manifest, metadata, and audio; no balance is created",
)


def build_port_out_package(target: CloudBackupTarget,
                           records: list[SongBackupRecord],
                           audio_by_key: dict[str, bytes]) -> bytes:
    """Zip package an artist can take to any other distributor.

    Every record's audio must be present and hash-match its manifest
    entry; a package with a missing or altered song is refused rather
    than shipped incomplete.
    """
    manifest = build_manifest(target, records)
    for record in records:
        audio = audio_by_key.get(record.audio_object_key)
        if audio is None:
            raise ValueError(f"missing backup audio: {record.audio_object_key}")
        if sha256_hex(audio) != record.audio_sha256:
            raise ValueError(f"backup audio hash mismatch: {record.title}")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json",
                    json.dumps(manifest, indent=2, sort_keys=True))
        zf.writestr("metadata.json", json.dumps(
            [r.manifest_entry() for r in records], indent=2, sort_keys=True))
        zf.writestr("PORT-OUT.txt",
                    "Artist port-out package. Audio masters, metadata, "
                    "and a hashed manifest. Charge: zero. This backup "
                    "was held in cloud storage not connected to the "
                    "delivery supplier, so leaving never requires the "
                    "supplier's permission and creates no balance owed.\n")
        for record in records:
            zf.writestr(record.audio_object_key,
                        audio_by_key[record.audio_object_key])
    return buffer.getvalue()


def verify_port_out_package(package: bytes) -> dict:
    """Verify manifest checksum and every audio hash inside a package."""
    with zipfile.ZipFile(io.BytesIO(package)) as zf:
        manifest = json.loads(zf.read("manifest.json"))
        if not verify_manifest(manifest):
            raise ValueError("manifest checksum mismatch")
        for entry in manifest["records"]:
            audio = zf.read(entry["audio_object_key"])
            if sha256_hex(audio) != entry["audio_sha256"]:
                raise ValueError(f"audio hash mismatch: {entry['title']}")
            if len(audio) != entry["audio_bytes"]:
                raise ValueError(f"audio size mismatch: {entry['title']}")
    return manifest
