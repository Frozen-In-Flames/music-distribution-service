import unittest

from lucid_distribution.backup import (
    BACKUP_PROCEDURE, CloudBackupTarget, SongBackupRecord,
    build_manifest, build_port_out_package, non_commercial_backup,
    verify_manifest, verify_port_out_package,
)


def _record(audio=b"master-audio-bytes"):
    return SongBackupRecord.from_audio(
        "artist-1", "release-1", "Porch Light", audio,
        {"genre": "Hip-Hop/Rap", "label": "Lucid Triangulation Records",
         "writers": [{"name": "Aries Hilton", "share_percent": 100}]},
        isrc="USXXX2600001",
    ), audio


class TestCloudBackupTarget(unittest.TestCase):
    def test_supplier_connected_target_refused(self):
        with self.assertRaises(ValueError):
            CloudBackupTarget("example-cloud", "artist-backups",
                              supplier_connected=True)

    def test_supplier_as_provider_refused(self):
        with self.assertRaises(ValueError):
            CloudBackupTarget("ToneGrid", "artist-backups")

    def test_independent_target_accepted(self):
        target = CloudBackupTarget("example-cloud", "artist-backups")
        self.assertFalse(target.supplier_connected)


class TestManifestAndPortOut(unittest.TestCase):
    def test_manifest_deterministic_and_verifiable(self):
        record, _ = _record()
        target = CloudBackupTarget("example-cloud", "artist-backups")
        first = build_manifest(target, [record])
        second = build_manifest(target, [record])
        self.assertEqual(first, second)
        self.assertTrue(verify_manifest(first))
        self.assertEqual(first["port_out_charge_cents"], 0)
        self.assertFalse(first["supplier_connected"])

    def test_port_out_package_round_trip(self):
        record, audio = _record()
        target = CloudBackupTarget("example-cloud", "artist-backups")
        package = build_port_out_package(
            target, [record], {record.audio_object_key: audio})
        manifest = verify_port_out_package(package)
        self.assertEqual(manifest["records"][0]["title"], "Porch Light")
        self.assertEqual(
            manifest["records"][0]["metadata"]["label"],
            "Lucid Triangulation Records")

    def test_missing_audio_refused(self):
        record, _ = _record()
        target = CloudBackupTarget("example-cloud", "artist-backups")
        with self.assertRaises(ValueError):
            build_port_out_package(target, [record], {})

    def test_altered_audio_refused(self):
        record, _ = _record()
        target = CloudBackupTarget("example-cloud", "artist-backups")
        with self.assertRaises(ValueError):
            build_port_out_package(
                target, [record], {record.audio_object_key: b"tampered"})


class TestNonCommercialBackup(unittest.TestCase):
    def test_lapse_keeps_backup_portable_at_zero_charge(self):
        state = non_commercial_backup()
        self.assertTrue(state.backup_retained)
        self.assertFalse(state.commercial_distribution)
        self.assertTrue(state.port_out_available)
        self.assertEqual(state.port_out_charge_cents, 0)
        self.assertFalse(state.supplier_dependency)
        self.assertFalse(state.takedown_of_backup)

    def test_procedure_names_manual_copy_and_restore_test(self):
        joined = " ".join(BACKUP_PROCEDURE)
        self.assertIn("before supplier submission", joined)
        self.assertIn("restore test", joined)
        self.assertIn("zero charge", joined)


if __name__ == "__main__":
    unittest.main()
