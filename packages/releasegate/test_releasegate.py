"""Tests for releasegate — a release is a chain of custody."""

import unittest

import releasegate


def _snapshot(rev=2, digest="sha-facts-001"):
    return {"id": "snap-A", "revision": rev, "fact_digest": digest,
            "manifest": {"dataset": "path-ds@7", "rules": "rules@3",
                         "mappings": "map@11", "models": "models@2"}}


def _request(**kw):
    args = {"requester": "rel-nnenna", "recipient": "registry-ng",
            "purpose": "registry-submission", "expires_day": 400}
    args.update(kw)
    return releasegate.request_release(_snapshot(), **args)


class TestRegistry(unittest.TestCase):
    def test_four_closed_purposes(self):
        self.assertEqual(len(releasegate.PURPOSES), 4)

    def test_every_purpose_four_eyes(self):
        for entry in releasegate.PURPOSES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_purpose_refuses_naming_candidates(self):
        with self.assertRaises(releasegate.ReleaseError) as ctx:
            releasegate.get_purpose("marketing")
        self.assertIn("registry-submission", str(ctx.exception))


class TestRequest(unittest.TestCase):
    def test_request_is_draft(self):
        self.assertEqual(_request()["status"], "DRAFT")

    def test_unpinned_manifest_refuses_naming_field(self):
        snap = _snapshot()
        snap["manifest"]["models"] = "  "
        with self.assertRaises(releasegate.ReleaseError) as ctx:
            releasegate.request_release(
                snap, requester="a", recipient="b",
                purpose="registry-submission", expires_day=10)
        self.assertIn("models", str(ctx.exception))

    def test_unknown_purpose_refuses(self):
        with self.assertRaises(releasegate.ReleaseError):
            releasegate.request_release(
                _snapshot(), requester="a", recipient="b",
                purpose="vibes", expires_day=10)


class TestApprove(unittest.TestCase):
    def test_self_approval_refuses(self):
        with self.assertRaises(releasegate.ReleaseError) as ctx:
            releasegate.approve(_request(), approver="rel-nnenna",
                                witness="rel-kunle")
        self.assertIn("self-approval", str(ctx.exception))

    def test_four_eyes(self):
        with self.assertRaises(releasegate.ReleaseError):
            releasegate.approve(_request(), approver="rel-kunle",
                                witness="rel-kunle")

    def test_approved(self):
        rel = releasegate.approve(_request(), approver="rel-kunle",
                                  witness="rel-adaeze")
        self.assertEqual(rel["status"], "APPROVED")


class TestVoidOnChange(unittest.TestCase):
    def test_changed_fact_voids_pending(self):
        rel = releasegate.void_on_change(
            _request(), changed_fact_digest="sha-facts-002")
        self.assertEqual(rel["status"], "VOID")
        self.assertIn("never transfer", rel["void_reason"])

    def test_unchanged_survives(self):
        rel = releasegate.void_on_change(
            _request(), changed_fact_digest="sha-facts-001")
        self.assertEqual(rel["status"], "DRAFT")


class TestDownload(unittest.TestCase):
    def _approved(self):
        return releasegate.approve(_request(), approver="rel-kunle",
                                   witness="rel-adaeze")

    def test_expired_refuses_naming_days(self):
        with self.assertRaises(releasegate.ReleaseError) as ctx:
            releasegate.download(self._approved(), day=425,
                                 snapshot_revision=2)
        self.assertIn("25", str(ctx.exception))

    def test_superseded_snapshot_refuses(self):
        with self.assertRaises(releasegate.ReleaseError) as ctx:
            releasegate.download(self._approved(), day=100,
                                 snapshot_revision=3)
        self.assertIn("revision 3", str(ctx.exception))

    def test_valid_download_records_delivery(self):
        rel = releasegate.download(self._approved(), day=100,
                                   snapshot_revision=2)
        self.assertEqual(rel["deliveries"], [100])


class TestRevoke(unittest.TestCase):
    def test_revocation_names_deliveries(self):
        rel = releasegate.approve(_request(), approver="rel-kunle",
                                  witness="rel-adaeze")
        rel = releasegate.download(rel, day=100,
                                   snapshot_revision=2)
        rel = releasegate.revoke(rel, by="rel-nnenna",
                                 witness="rel-adaeze")
        self.assertEqual(rel["status"], "REVOKED")
        self.assertEqual(rel["follow_up_deliveries"], [100])

    def test_four_eyes(self):
        rel = releasegate.approve(_request(), approver="rel-kunle",
                                  witness="rel-adaeze")
        with self.assertRaises(releasegate.ReleaseError):
            releasegate.revoke(rel, by="a", witness="a")


class TestVerifyCensus(unittest.TestCase):
    def test_verify(self):
        rel = releasegate.approve(_request(), approver="rel-kunle",
                                  witness="rel-adaeze")
        rep = releasegate.verify_releases([rel], reporter="a",
                                          auditor="b")
        self.assertEqual(rep["by_status"], {"APPROVED": 1})
        self.assertFalse(rep["overridden"])

    def test_posture_seven_false(self):
        self.assertEqual(len(releasegate.POSTURE), 7)
        self.assertFalse(any(releasegate.POSTURE.values()))

    def test_census(self):
        c = releasegate.census()
        self.assertEqual(c["purpose_count"], 4)
        self.assertEqual(c["adopters"], ["packages/xrelease"])


if __name__ == "__main__":
    unittest.main()
