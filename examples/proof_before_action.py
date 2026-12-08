"""Offline, synthetic release-review example for Python 3.10+.

No access to repositories, credentials, networks, or live systems.
Fixture labels do not authenticate identities. "Eligible" performs no action.
"""
import argparse
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
import unittest


class Decision(str, Enum):
    HOLD_MISSING = "HOLD: missing record"
    HOLD_SCOPE = "HOLD: scope mismatch"
    HOLD_TIME = "HOLD: invalid time or expired record"
    HOLD_SOURCE = "HOLD: untrusted check source"
    HOLD_CHECK = "HOLD: check did not pass"
    HOLD_APPROVAL = "HOLD: no independent approval"
    ELIGIBLE = "ELIGIBLE FOR SYNTHETIC HANDOFF"


@dataclass(frozen=True)
class Scope:
    candidate: str
    action: str
    target: str


@dataclass(frozen=True)
class Check:
    scope: Scope
    producer: str
    observed_at: datetime
    passed: bool


@dataclass(frozen=True)
class Approval:
    scope: Scope
    reviewer: str
    issued_at: datetime
    expires_at: datetime
    approved: bool


def aware(value: datetime) -> bool:
    return value.tzinfo is not None and value.utcoffset() is not None


def evaluate(
    scope: Scope, check: Check | None, approval: Approval | None, now: datetime
) -> Decision:
    """Evaluate one check and one approval from already authenticated upstream inputs."""
    if check is None or approval is None:
        return Decision.HOLD_MISSING
    if not all((scope.candidate, scope.action, scope.target)):
        return Decision.HOLD_SCOPE
    if check.scope != scope or approval.scope != scope:
        return Decision.HOLD_SCOPE
    if not all(map(aware, (now, check.observed_at, approval.issued_at, approval.expires_at))):
        return Decision.HOLD_TIME
    if not (
        now - timedelta(minutes=15) <= check.observed_at <= approval.issued_at
        <= now < approval.expires_at
    ):
        return Decision.HOLD_TIME
    if check.producer != "fixture-checker":
        return Decision.HOLD_SOURCE
    if check.passed is not True:
        return Decision.HOLD_CHECK
    if (
        approval.reviewer != "fixture-reviewer"
        or approval.reviewer == check.producer
        or approval.approved is not True
    ):
        return Decision.HOLD_APPROVAL
    return Decision.ELIGIBLE


NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)
SCOPE = Scope("example-revision-b", "promote", "example-preview")
CHECK = Check(SCOPE, "fixture-checker", NOW - timedelta(minutes=4), True)
APPROVAL = Approval(
    SCOPE, "fixture-reviewer", NOW - timedelta(minutes=2),
    NOW + timedelta(minutes=5), True,
)


class GateTests(unittest.TestCase):
    def test_exact_current_records(self):
        self.assertIs(evaluate(SCOPE, CHECK, APPROVAL, NOW), Decision.ELIGIBLE)

    def test_missing_records(self):
        for check, approval in [(None, APPROVAL), (CHECK, None)]:
            with self.subTest(check=check, approval=approval):
                self.assertIs(evaluate(SCOPE, check, approval, NOW), Decision.HOLD_MISSING)

    def test_old_candidate_even_with_successful_check(self):
        old = replace(CHECK, scope=replace(SCOPE, candidate="example-revision-a"))
        self.assertIs(evaluate(SCOPE, old, APPROVAL, NOW), Decision.HOLD_SCOPE)

    def test_approval_cannot_transfer_to_other_action_or_target(self):
        for changed in [replace(SCOPE, action="remove"), replace(SCOPE, target="example-other")]:
            with self.subTest(scope=changed):
                self.assertIs(
                    evaluate(SCOPE, CHECK, replace(APPROVAL, scope=changed), NOW),
                    Decision.HOLD_SCOPE,
                )

    def test_incomplete_scope(self):
        empty = replace(SCOPE, target="")
        self.assertIs(
            evaluate(empty, replace(CHECK, scope=empty), replace(APPROVAL, scope=empty), NOW),
            Decision.HOLD_SCOPE,
        )

    def test_expired_approval_at_boundary(self):
        self.assertIs(
            evaluate(SCOPE, CHECK, replace(APPROVAL, expires_at=NOW), NOW),
            Decision.HOLD_TIME,
        )

    def test_check_freshness_boundary(self):
        boundary = replace(CHECK, observed_at=NOW - timedelta(minutes=15))
        stale = replace(boundary, observed_at=boundary.observed_at - timedelta(microseconds=1))
        self.assertIs(evaluate(SCOPE, boundary, APPROVAL, NOW), Decision.ELIGIBLE)
        self.assertIs(evaluate(SCOPE, stale, APPROVAL, NOW), Decision.HOLD_TIME)

    def test_future_or_naive_timestamps(self):
        for bad in [NOW + timedelta(seconds=1), NOW.replace(tzinfo=None)]:
            with self.subTest(timestamp=bad):
                self.assertIs(
                    evaluate(SCOPE, replace(CHECK, observed_at=bad), APPROVAL, NOW),
                    Decision.HOLD_TIME,
                )

    def test_approval_before_observation(self):
        early = replace(APPROVAL, issued_at=CHECK.observed_at - timedelta(seconds=1))
        self.assertIs(evaluate(SCOPE, CHECK, early, NOW), Decision.HOLD_TIME)

    def test_untrusted_source(self):
        self.assertIs(
            evaluate(SCOPE, replace(CHECK, producer="fixture-proposer"), APPROVAL, NOW),
            Decision.HOLD_SOURCE,
        )

    def test_failed_check(self):
        self.assertIs(
            evaluate(SCOPE, replace(CHECK, passed=False), APPROVAL, NOW),
            Decision.HOLD_CHECK,
        )

    def test_self_approval_or_negative_approval(self):
        for bad in [replace(APPROVAL, reviewer=CHECK.producer), replace(APPROVAL, approved=False)]:
            with self.subTest(approval=bad):
                self.assertIs(evaluate(SCOPE, CHECK, bad, NOW), Decision.HOLD_APPROVAL)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    options = parser.parse_args()
    if options.test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(GateTests)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1

    cases = (
        ("Passing check for a different revision",
         replace(CHECK, scope=replace(SCOPE, candidate="example-revision-a")), APPROVAL),
        ("Matching check, no approval", CHECK, None),
        ("Matching check, expired approval", CHECK, replace(APPROVAL, expires_at=NOW)),
        ("Matching check and separate current approval", CHECK, APPROVAL),
    )
    for label, check, approval in cases:
        print(f"{label}: {evaluate(SCOPE, check, approval, NOW).value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
