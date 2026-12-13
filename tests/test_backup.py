import unittest

from lucid_distribution.backup import (
    BACKUP_PROCEDURE, CloudBackupTarget, ExitReason, SongBackupRecord,
    build_manifest, build_port_out_package, non_commercial_backup,
    port_out_terms, request_account_deletion,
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

    def test_non_payment_opens_last_recorded_portable_not_deletion(self):
        state = non_commercial_backup()
        self.assertTrue(state.last_recorded_portable)
        self.assertFalse(state.metadata_handling_continues)
        self.assertFalse(state.account_deleted)
        self.assertFalse(state.balance_created)
        self.assertTrue(state.backup_retained)


class TestPortOutTerms(unittest.TestCase):
    def test_port_out_passes_last_data_and_ends_handling(self):
        terms = port_out_terms()
        self.assertTrue(terms.last_recorded_data_only)
        self.assertFalse(terms.metadata_handling_continues)
        self.assertFalse(terms.metadata_updates)
        self.assertFalse(terms.delivery_management_continues)
        self.assertTrue(terms.artist_finds_new_distributor)
        self.assertEqual(terms.port_out_charge_cents, 0)
        self.assertFalse(terms.balance_created)
        self.assertFalse(terms.supplier_permission_required)
        self.assertFalse(terms.account_deleted)

    def test_exit_reasons_are_distinct(self):
        self.assertEqual(
            len({ExitReason.NON_PAYMENT, ExitReason.PORT_OUT,
                 ExitReason.ACCOUNT_DELETION_REQUEST}), 3)


class TestAccountDeletion(unittest.TestCase):
    def test_deletion_requires_explicit_request(self):
        record, _ = _record()
        with self.assertRaises(ValueError):
            request_account_deletion("artist-1", [record],
                                     explicit_request=False)

    def test_explicit_deletion_deletes_only_that_artist_cloud(self):
        record, _ = _record()
        other = SongBackupRecord.from_audio(
            "artist-2", "release-9", "Other Song", b"other-audio",
            {"genre": "Hip-Hop/Rap"})
        deletion = request_account_deletion(
            "artist-1", [record, other], explicit_request=True)
        self.assertTrue(deletion.distinct_from_non_payment)
        self.assertFalse(deletion.non_payment_alone_triggers_deletion)
        self.assertTrue(deletion.delete_cloud_audio)
        self.assertTrue(deletion.delete_cloud_metadata)
        self.assertEqual(deletion.deleted_object_keys,
                         (record.audio_object_key,))
        self.assertEqual(deletion.retained_object_keys,
                         (other.audio_object_key,))

    def test_procedure_separates_deletion_from_non_payment(self):
        joined = " ".join(BACKUP_PROCEDURE)
        self.assertIn("last recorded portable", joined)
        self.assertIn("explicit account deletion request only", joined)
        self.assertIn("distinct from non-payment", joined)


if __name__ == "__main__":
    unittest.main()
