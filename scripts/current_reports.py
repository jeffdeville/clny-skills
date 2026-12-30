"""Gate supervised parent decisions on current child reports and verified worker exits.

One trusted supervisor must serialize the entire operation per parent and use this
exclusive decision route. It independently verifies the durable journal, complete
due prefixes, identities, costs, prior decisions, late work, obligations, tracker
permission, pauses and disclosure. Matching and settlement never grant authority.
The supervisor retains excluded reports and their dispositions in its journal.
authorized must independently reread local immutable determinations, never perform
remote reads or access ParentReturns: it also runs under the parent lock. The lead
callback must preserve its response privately and perform no follow-up dispatch.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, replace
from typing import Callable

from scripts import issue_handoff
from scripts.assignment_admission import Admission, Grant
from scripts.parent_returns import EXIT_PREFIX, Decision, Hold, ParentReturns, Return, Scope


_MESSAGE = "parent wake held; reconcile before further action"


def _require(condition: bool) -> None:
    if not condition:
        raise Hold(_MESSAGE)


def _text(value: object) -> None:
    _require(type(value) is str and bool(value.strip()))
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError:
        raise Hold(_MESSAGE) from None


def _dump(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False)


def _history_ref(context: dict) -> str:
    return "current-reports-history-1:sha256:" + hashlib.sha256(
        _dump(context).encode("utf-8")
    ).hexdigest()


def history_ref(store: ParentReturns) -> str:
    """Digest the actual complete parent context, including private corrections."""
    try:
        _require(type(store) is ParentReturns)
        return _history_ref(store.context())
    except Exception:
        raise Hold(_MESSAGE) from None


@dataclass(frozen=True, kw_only=True)
class ExitSummary:
    """Approved account for a lead deciding an exit without the worker's transcript."""

    last_notice: str
    evidence: str
    contrary: str
    cost: str
    blocker: str
    remaining: str
    proposed: str

    def __post_init__(self) -> None:
        for value in (self.last_notice, self.evidence, self.contrary, self.cost,
                      self.blocker, self.remaining, self.proposed):
            _text(value)


@dataclass(frozen=True, kw_only=True)
class Launch:
    attempt: str
    sender: str
    native: str
    no_final_message: str | None = None
    active_evidence: str | None = None
    reconciled_difference: str | None = None
    reuse_after_release: str | None = None
    # Private attestation: no prior response anywhere, including mixed turns,
    # external rescue and uncertain effects. Required only for a new exit.
    exit_unanswered: str | None = None
    exit_summary: ExitSummary | None = None

    def __post_init__(self) -> None:
        if self.exit_summary is not None:
            _require(type(self.exit_summary) is ExitSummary)
            self.exit_summary.__post_init__()
        if self.exit_unanswered is not None:
            _text(self.exit_unanswered)
        for value in (self.attempt, self.sender, self.native):
            _text(value)
        if self.no_final_message is not None:
            _text(self.no_final_message)
        if self.active_evidence is not None:
            _text(self.active_evidence)
            _require(self.no_final_message is None)
        if self.reuse_after_release is not None:
            _text(self.reuse_after_release)
            _require(self.reconciled_difference is None)
        if self.reconciled_difference is not None:
            _text(self.reconciled_difference)
            _require(self.no_final_message is None and self.active_evidence is None)


@dataclass(frozen=True, kw_only=True)
class EarlierDecision:
    """Supervisor-approved account of one confirmed batch, without raw past messages."""

    batch: int
    notices: tuple[str, ...]
    replaced: tuple[str, ...]
    revision: str
    original_basis: str
    basis: str
    action: str
    reason: str
    evidence: str
    risks: str

    def __post_init__(self) -> None:
        _require(type(self.batch) is int and self.batch > 0)
        for group in (self.notices, self.replaced):
            _require(type(group) is tuple)
            for notice in group:
                _text(notice)
            _require(len(group) == len(set(group)))
        _require(bool(self.notices) and set(self.replaced) <= set(self.notices))
        for field in (self.revision, self.original_basis, self.basis, self.action, self.reason, self.evidence, self.risks):
            _text(field)


@dataclass(frozen=True, kw_only=True)
class Exclusion:
    """Approved explanation of unavailable work, never the obsolete answer."""

    child: int
    attempt: int
    notices: tuple[str, ...]
    reason: str
    disposition: str
    replacement: str

    def __post_init__(self) -> None:
        for number in (self.child, self.attempt):
            _require(type(number) is int and number > 0)
        _require(type(self.notices) is tuple and bool(self.notices))
        for value in (*self.notices, self.reason, self.disposition, self.replacement):
            _text(value)


@dataclass(frozen=True, kw_only=True)
class ActiveAssignment:
    child: int
    attempt: int
    last_notice: str


@dataclass(frozen=True, kw_only=True)
class Settlement:
    child: int
    attempt: int
    last_notice: str
    outcome: str
    exit_notice: str | None = None
    summary: ExitSummary | None = None


@dataclass(frozen=True, kw_only=True)
class LeadBrief:
    scope: Scope
    obligations: tuple[str, ...]
    previous: tuple[EarlierDecision, ...]
    handovers: tuple[str, ...]
    settlements: tuple[Settlement, ...]
    active: tuple[ActiveAssignment, ...]
    exclusions: tuple[Exclusion, ...]


@dataclass(frozen=True, kw_only=True)
class Clearance:
    """Private independent determination, not permission inferred from a match."""

    window: issue_handoff.Window
    launches: tuple[Launch, ...]
    excluded: tuple[Return, ...]
    evidence: str
    history: str
    control_version: int
    previous: tuple[EarlierDecision, ...] = ()
    handovers: tuple[str, ...] = ()
    exclusions: tuple[Exclusion, ...] = ()
    # Ordered IDs of excluded former-inbox messages verified never acted on.
    # The private evidence reference covers this determination as well.
    unused_prior: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require(type(self.window) is issue_handoff.Window)
        _require(type(self.launches) is tuple and bool(self.launches))
        _require(type(self.excluded) is tuple and type(self.unused_prior) is tuple)
        for notice in self.unused_prior:
            _text(notice)
        _require(type(self.exclusions) is tuple)
        for entry in self.exclusions:
            _require(type(entry) is Exclusion)
            entry.__post_init__()
        for launch in self.launches:
            _require(type(launch) is Launch)
            launch.__post_init__()
        for item in self.excluded:
            _require(type(item) is Return)
            item.__post_init__()
        _text(self.evidence)
        _text(self.history)
        _require(type(self.previous) is tuple and type(self.handovers) is tuple)
        for item in self.previous:
            _require(type(item) is EarlierDecision)
            item.__post_init__()
        for handover in self.handovers:
            _text(handover)
        _require(type(self.control_version) is int and self.control_version >= 0)


def _check_outcome(row: dict, launch: Launch, last: str,
                   started: dict | None, event: dict | None) -> None:
    if launch.active_evidence is not None:
        _require(started is not None and started["native"] == launch.native)
        _text(row["launched"])
        _require(last in ("partial", "stuck") and event is None)
        _require(all(row[k] is None for k in ("settled", "outcome", "cost", "evidence")))
        return

    _require(event is not None)
    _require(row["outcome"] in ("finished", "failed", "cancelled"))
    for field in ("settled", "evidence", "cost"):
        _text(row[field])
    if launch.reconciled_difference is not None:
        # For an independently reconciled exclusion only. Never convert
        # a worker report to match the later state of its process.
        _require(row["stale"] and last != row["outcome"])
    elif last in ("partial", "stuck"):
        # A missing receipt cannot establish that the worker sent nothing.
        _require(launch.no_final_message is not None)
        _require(row["outcome"] in ("failed", "cancelled"))
    else:
        _require(launch.no_final_message is None and last == row["outcome"])
    _require(event.get("stopped") is True and event.get("reconciled") is True)
    _require(all(event.get(key) == row[key]
                 for key in ("native", "outcome", "cost", "evidence")))


def _inspect(admission: Admission, clearance: Clearance,
             reports: tuple[Return, ...]) -> dict:
    """Read admission once and check all attempts against that single snapshot."""
    snapshot = admission.inspect()
    _require(type(snapshot) is dict)
    _require(type(snapshot["version"]) is int and snapshot["version"] >= 0)
    _require(snapshot["version"] == clearance.control_version and snapshot["paused"] is False)
    _require(type(snapshot["attempts"]) is list)
    _require(type(snapshot["events"]) is list)
    rows = {}
    for row in snapshot["attempts"]:
        _require(type(row) is dict)
        _text(row["attempt"])
        _require(row["attempt"] not in rows)
        rows[row["attempt"]] = row

    launches = {}
    natives, senders = set(), set()
    for launch in clearance.launches:
        _require(launch.attempt not in launches)
        _require(launch.native not in natives and launch.sender not in senders)
        launches[launch.attempt] = launch
        natives.add(launch.native)
        senders.add(launch.sender)
    window = clearance.window
    _require(set(launches) == {a.grant.attempt for a in window.assignments})
    by_notice = {item.notice: item for item in reports}
    stale_notices = set()
    events = {}
    for event in snapshot["events"]:
        if event["kind"] in ("launched", "settled") and event["attempt"] in launches:
            key = event["kind"], event["attempt"]
            _require(key not in events)
            events[key] = event
    for row in rows.values():
        if row["native"] in natives:
            _require(row["attempt"] in launches)
    for assignment in window.assignments:
        grant = assignment.grant
        _require((grant.project, grant.run, grant.path[0][0]) ==
                 (admission.project, admission.run, admission.root))
        row = rows.get(grant.attempt)
        _require(row is not None)
        _require(Grant.from_record(row["grant"]) == grant)
        launch = launches[grant.attempt]
        _require(launch.sender == assignment.sender)
        _require(row["native"] == launch.native)
        _require(row["issue"] == grant.path[-1][0] and row["worker"] == grant.worker)
        _require(type(row["stale"]) is bool)
        last = by_notice[assignment.notices[-1]].outcome
        _check_outcome(row, launch, last, events.get(("launched", grant.attempt)),
                       events.get(("settled", grant.attempt)))
        # Current staleness may differ from staleness at settlement.
        if launch.reuse_after_release is not None:
            _require(row["stale"] and row["prior_generation_only"] is True)
        elif row["stale"]:
            stale_notices.update(assignment.notices)
    excluded = tuple(item for item in reports if item.notice in stale_notices)
    _require(clearance.excluded == excluded)
    expected = [(a.grant.path[-1][0], a.attempt, a.notices) for a in window.assignments
                if a.notices[-1] in stale_notices]
    _require([(e.child, e.attempt, e.notices) for e in clearance.exclusions] == expected)
    # Another worker can settle while this lead decides. Only the controls
    # and the due attempts can invalidate the approved admission snapshot.
    return {attempt: rows[attempt] for attempt in launches}


def _check(admission: Admission, clearance: Clearance) -> tuple[tuple[Return, ...], dict]:
    _require(type(clearance) is Clearance)
    clearance.__post_init__()
    clearance.window.__post_init__()
    # Never filter before matching the entire due window, including old inboxes.
    reports = issue_handoff.collect(window=clearance.window)
    return reports, _inspect(admission, clearance, reports)


def _check_history(context: dict, clearance: Clearance,
                   reports: tuple[Return, ...]) -> None:
    window = clearance.window
    _require(_history_ref(context) == clearance.history)
    _require(_dump(context["handovers"][-1]["scope"]) == _dump(asdict(window.scope)))
    _require(len(clearance.handovers) == len(context["handovers"]) - 1)
    _require(len(clearance.previous) == len(context["batches"]))
    excluded = {r.notice for r in clearance.excluded}
    excluded_attempts = {(r.child, r.attempt) for r in clearance.excluded}
    excluded.update(r["notice"] for b in context["batches"] for r in b["returns"]
                    if r["ordinal"] == 0
                    and (r["child"], r["attempt"]) in excluded_attempts)
    notices, sources = {}, {}
    for summary, batch in zip(clearance.previous, context["batches"]):
        _require(batch["status"] == "confirmed")
        _require(summary.batch == batch["id"] and summary.basis == batch["basis"])
        original = (batch["corrections"] or [batch])[0]
        _require(summary.original_basis == original["basis"])
        _require(summary.revision == batch["deciding_revision"])
        _require(summary.action == batch["decision"]["action"])
        _require(summary.notices == tuple(r["notice"] for r in batch["returns"]))
        _require(excluded.intersection(summary.notices) <= set(summary.replaced))
        for record in batch["returns"]:
            item = Return(**record)
            source = (item.child, item.attempt, item.ordinal)
            _require(item.notice not in notices and source not in sources)
            notices[item.notice] = record
            sources[source] = record
    previous = {notice for a in window.assignments
                for notice in a.notices[:len(a.prior_recipients)]}
    unused = []
    for item in reports:
        record = asdict(item)
        source = (item.child, item.attempt, item.ordinal)
        if item.notice in notices:
            _require(notices[item.notice] == record)
        if source in sources:
            _require(sources[source] == record)
        if item.notice in previous and item.notice not in notices:
            # No reservation exists. A disposition in the supervisor journal
            # can cover a never-used obsolete report, never a current one.
            _require(item.notice in excluded)
            unused.append(item.notice)
    _require(tuple(unused) == clearance.unused_prior)
    # A shortened delivery could describe old progress as the final message.
    attempts = {(r.child, r.attempt) for r in reports}
    current = {r.notice for r in reports}
    for record in notices.values():
        if (record["child"], record["attempt"]) in attempts and record["ordinal"] > 0:
            _require(record["notice"] in current)


def _project(clearance: Clearance) -> issue_handoff.Window | None:
    window = clearance.window
    excluded = {item.notice for item in clearance.excluded}
    assignments = tuple(a for a in window.assignments
                        if a.notices[-1] not in excluded)
    if not assignments:
        return None
    notices = {notice for a in assignments for notice in a.notices}
    return replace(
        window, assignments=assignments,
        reports=tuple(r for r in window.reports if r.notice in notices),
        deliveries=tuple(d for d in window.deliveries if d.notice in notices),
    )


def _exit_observations(clearance: Clearance, snapshot: dict,
                       reports: tuple[Return, ...]) -> tuple[Return, ...]:
    """Project immutable settlement facts without exposing private evidence or cost."""
    launches = {launch.attempt: launch for launch in clearance.launches}
    by_notice = {r.notice: r for r in reports}
    observations = []
    for assignment in clearance.window.assignments:
        launch = launches[assignment.grant.attempt]
        if launch.no_final_message is None:
            continue
        last = by_notice[assignment.notices[-1]]
        row = snapshot[assignment.grant.attempt]
        _require(last.outcome in ("partial", "stuck"))
        _require(row["outcome"] in ("failed", "cancelled"))
        binding = dict(grant=asdict(assignment.grant), native=launch.native,
                       attempt=assignment.attempt, last=asdict(last),
                       settlement={k: row[k] for k in
                                   ("settled", "outcome", "native", "cost", "evidence")})
        # One exit per recorded dispatch, even if a caller renumbers a report.
        identity = (assignment.grant.project, assignment.grant.run, assignment.grant.attempt)
        notice = EXIT_PREFIX + hashlib.sha256(_dump(identity).encode()).hexdigest()
        fingerprint = hashlib.sha256(_dump(binding).encode()).hexdigest()
        observations.append(Return(
            notice=notice, child=last.child, attempt=last.attempt, ordinal=0,
            revision=last.revision, outcome=row["outcome"],
            blocker="Worker exited without a final message",
            evidence=_dump(dict(provenance="supervisor settlement observation",
                                reference=fingerprint, last_notice=last.notice)),
            contrary="The worker supplied no final conclusion",
            cost="See the original settlement for cost. Count it once.",
            remaining="Reconcile unfinished work from the linked report",
            proposed="Lead must decide the disposition of this exit",
            completed=row["settled"],
        ))
    return tuple(observations)


def _eligible_exits(clearance: Clearance, saved: dict, reports: tuple[Return, ...],
                    verified: tuple[Return, ...], with_exits: bool) -> tuple[Return, ...]:
    """Check earlier exits before filtering, including reports on replaced branches."""
    existing = {(r["child"], r["attempt"]): r for r in saved.values() if r["ordinal"] == 0}
    observed = {(r.child, r.attempt): asdict(r) for r in verified}
    for report in reports:
        key = report.child, report.attempt
        if key in existing:
            _require(observed.get(key) == existing[key])
    excluded = {(r.child, r.attempt) for r in clearance.excluded}
    launches = {launch.attempt: launch for launch in clearance.launches}
    by_attempt = {(a.grant.path[-1][0], a.attempt): launches[a.grant.attempt]
                  for a in clearance.window.assignments}
    last = {(r.child, r.attempt): r.notice for r in reports}
    eligible = []
    for item in verified:
        key = item.child, item.attempt
        if item.notice in saved:
            _require(saved[item.notice] == asdict(item))
        if with_exits and key not in excluded:
            if key not in existing:
                launch = by_attempt[key]
                _require(launch.exit_unanswered is not None)
                _require(launch.exit_summary is not None and launch.exit_summary.last_notice == last[key])
            eligible.append(item)
    return tuple(eligible)


def _settlements(window: issue_handoff.Window, launches: tuple[Launch, ...], snapshot: dict,
                 observations: tuple[Return, ...], fresh: tuple[Return, ...]) -> tuple[Settlement, ...]:
    exits = {(r.child, r.attempt): r.notice for r in observations}
    due = {r.notice for r in fresh if r.is_exit}
    by_launch = {launch.attempt: launch for launch in launches}
    result = []
    for assignment in window.assignments:
        dispatch = assignment.grant.attempt
        row = snapshot[dispatch]
        if row["settled"] is None:
            continue
        child = assignment.grant.path[-1][0]
        notice = exits.get((child, assignment.attempt))
        result.append(Settlement(
            child=child, attempt=assignment.attempt, last_notice=assignment.notices[-1],
            outcome=row["outcome"], exit_notice=notice,
            summary=by_launch[dispatch].exit_summary if notice in due else None,
        ))
    return tuple(result)


def wake_with_exits(*, admission: Admission, store: ParentReturns,
                    clearance: Clearance,
                    authorized: Callable[[], Clearance | None],
                    decide: Callable[[tuple[Return, ...], LeadBrief], Decision]) -> str:
    """Exclusive supervised route for progress and verified unanswered exits."""
    return _wake_current(admission=admission, store=store, clearance=clearance,
                         authorized=authorized, decide=decide, with_exits=True)


def wake_current(*, admission: Admission, store: ParentReturns,
                 clearance: Clearance,
                 authorized: Callable[[], Clearance | None],
                 decide: Callable[[tuple[Return, ...], LeadBrief], Decision]) -> str:
    """Keep the progress-only route; settlement alone does not trigger a decision."""
    return _wake_current(admission=admission, store=store, clearance=clearance,
                         authorized=authorized, decide=decide, with_exits=False)


def _wake_current(*, with_exits: bool, admission: Admission, store: ParentReturns,
                 clearance: Clearance,
                 authorized: Callable[[], Clearance | None],
                 decide: Callable[[tuple[Return, ...], LeadBrief], Decision]) -> str:
    """Exclude cleared stale attempts without stopping the parent or its siblings.

    Any uncertainty yields Hold, without retry. A Hold after admission may leave
    a reserved or decided batch: the supervisor must reconcile before more work.
    """
    try:
        _require(type(admission) is Admission and type(store) is ParentReturns)
        _require(callable(authorized) and callable(decide))
        reports, admission_snapshot = _check(admission, clearance)
        determination = _dump(asdict(clearance))
        admission_binding = _dump(admission_snapshot)
        window = clearance.window
        context = store.context()
        _check_history(context, clearance, reports)
        initial_history = _dump(context)
        prior_ids = tuple(batch["id"] for batch in context["batches"])
        projected = _project(clearance)
        current_reports = () if projected is None else issue_handoff.collect(window=projected)
        saved = {r["notice"]: r for b in context["batches"] for r in b["returns"]}
        verified = _exit_observations(clearance, admission_snapshot, reports)
        observations = _eligible_exits(clearance, saved, reports, verified, with_exits)
        current_reports += observations
        expected_fresh = tuple(r for r in current_reports if r.notice not in saved)
        answer: Decision | None = None

        def refresh() -> issue_handoff.Window | None:
            # No parent-store access here: this is also called under its lock.
            live = authorized()
            live_reports, snapshot = _check(admission, live)
            _require(_dump(asdict(live)) == determination)
            _require(live_reports == reports)
            _require(_dump(snapshot) == admission_binding)
            _require(_exit_observations(live, snapshot, live_reports) == verified)
            # A short wait behind another dispatch can age an earlier approval.
            renewed = authorized()
            _require(type(renewed) is Clearance and _dump(asdict(renewed)) == determination)
            return _project(live)

        def unchanged_history() -> None:
            _require(_dump(store.context()) == initial_history)

        def lead(fresh: tuple[Return, ...], prior: issue_handoff.LeadContext) -> Decision:
            nonlocal answer
            refresh()
            _require(tuple(batch["id"] for batch in prior.batches) == prior_ids)
            _require(prior.scope == window.scope and prior.obligations == window.obligations)
            _require(fresh == expected_fresh and bool(fresh))
            # Only fresh current bodies cross the lead boundary.
            settlements = _settlements(projected, clearance.launches, admission_snapshot,
                                       observations, fresh)
            active = tuple(
                ActiveAssignment(child=a.grant.path[-1][0], attempt=a.attempt,
                                 last_notice=a.notices[-1])
                for a in window.assignments
                if admission_snapshot[a.grant.attempt]["settled"] is None
            )
            brief = LeadBrief(scope=window.scope, obligations=window.obligations,
                              previous=clearance.previous, handovers=clearance.handovers,
                              settlements=settlements, active=active,
                              exclusions=clearance.exclusions)
            result = decide(fresh, brief)
            refresh()
            _require(type(result) is Decision)
            result.__post_init__()
            _require(set(result.notices) == {item.notice for item in fresh})
            answer = result
            return result

        refresh()
        unchanged_history()  # Exact actual history checked before any reservation.
        if projected is None:
            refresh()
            unchanged_history()
            return "excluded"

        outcome = issue_handoff._wake(
            store=store, window=projected, authorized=refresh, decide=lead,
            observations=observations, recheck_before_save=True,
        )
        _require(outcome in ("decided", "covered"))
        final = store.context()
        _require(final["handovers"] == context["handovers"])
        if outcome == "covered":
            _require(not expected_fresh and answer is None)
            _require(_dump(final) == initial_history)
        else:
            _require(answer is not None)
            batches = final["batches"]
            _require(len(batches) == len(prior_ids) + 1)
            _require(batches[:-1] == context["batches"])
            batch = batches[-1]
            _require(batch["id"] not in prior_ids and batch["status"] == "decided")
            _require(batch["returns"] == [asdict(r) for r in expected_fresh])
            _require(_dump(batch["decision"]) == _dump(asdict(answer)))
            _require(batch["revision"] == window.scope.revision)
            _require(batch["deciding_revision"] == window.scope.revision)
            _require(batch["basis"] == "lead" and not batch["corrections"])
        refresh()  # Final live permission check, never inferred from persistence.
        return outcome
    except Exception:
        raise Hold(_MESSAGE) from None
