"""Synthetic recovery-evidence demo. No network, dependencies, or live data."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import sys
import unittest

WINDOW = timedelta(hours=24)
NOW = datetime(2030, 1, 1, 12, tzinfo=timezone.utc)
BACKUP = "demo-backup"


@dataclass(frozen=True)
class RestoreEvidence:
    backup_id: str
    checked_at: datetime
    passed: bool


def recovery_verified(backup_id: str, evidence: RestoreEvidence | None, now: datetime) -> bool:
    """Accept only fresh, successful evidence tied to the selected backup."""
    if (
        not backup_id
        or evidence is None
        or evidence.backup_id != backup_id
        or evidence.passed is not True
        or now.utcoffset() is None
        or evidence.checked_at.utcoffset() is None
    ):
        return False
    age = now.astimezone(timezone.utc) - evidence.checked_at.astimezone(timezone.utc)
    return timedelta(0) <= age <= WINDOW


def demo() -> int:
    cases = (
        ("No restore test", None, False),
        ("Expired restore test", RestoreEvidence(BACKUP, NOW - timedelta(days=2), True), False),
        ("Recent successful restore test", RestoreEvidence(BACKUP, NOW - timedelta(hours=2), True), True),
    )
    matches = True
    for label, evidence, expected in cases:
        actual = recovery_verified(BACKUP, evidence, NOW)
        print(f"{label}: {'VERIFIED' if actual else 'NOT VERIFIED'}")
        matches &= actual == expected
    return 0 if matches else 1


class RecoveryEvidenceTests(unittest.TestCase):
    def verify(self, checked_at: datetime, *, backup_id: str = BACKUP, passed: bool = True) -> bool:
        return recovery_verified(BACKUP, RestoreEvidence(backup_id, checked_at, passed), NOW)

    def test_no_restore_test(self):
        self.assertFalse(recovery_verified(BACKUP, None, NOW))

    def test_expired_restore_test(self):
        self.assertFalse(self.verify(NOW - WINDOW - timedelta(seconds=1)))

    def test_recent_success(self):
        self.assertTrue(self.verify(NOW - timedelta(hours=2)))

    def test_exact_age_limit(self):
        self.assertTrue(self.verify(NOW - WINDOW))

    def test_wrong_backup(self):
        self.assertFalse(self.verify(NOW, backup_id="another-demo-backup"))

    def test_failed_restore(self):
        self.assertFalse(self.verify(NOW, passed=False))

    def test_future_dated_evidence(self):
        self.assertFalse(self.verify(NOW + timedelta(seconds=1)))

    def test_timestamp_without_timezone(self):
        self.assertFalse(self.verify(NOW.replace(tzinfo=None)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        raise SystemExit(demo())
    else:
        raise SystemExit("Usage: python3 examples/recovery_evidence.py [--test]")
