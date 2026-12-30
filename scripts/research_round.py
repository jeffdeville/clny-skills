"""Check scoped research funding, shared budgets and observed overlap; the supervisor owns omissions, future holds and matching choice scopes to trigger authority."""

from dataclasses import dataclass
from itertools import combinations


class Hold(Exception):
    """The supplied snapshot cannot safely fund this round."""


def need(ok: bool, message: str) -> None:
    if not ok:
        raise Hold(message)


def text(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def positive(value: object) -> bool:
    return type(value) is int and value > 0


def texts(obj: object, names: str) -> None:
    for name in names.split():
        need(text(getattr(obj, name)), f"{name} must be nonblank text")


def items(value: object, cls: type, label: str) -> None:
    need(type(value) is tuple, f"{label} must be a tuple")
    for item in value:
        need(type(item) is cls, f"{label} has an invalid item")
        if cls is str:
            need(text(item), f"{label} contains blank text")
        else:
            item.__post_init__()


def _path(value: object, *, allow_empty: bool = False) -> None:
    need(type(value) is tuple, "path must be a tuple")
    need(allow_empty or bool(value), "path must be a nonempty tuple")
    for entry in value:
        need(type(entry) is tuple and len(entry) == 2, "invalid path entry")
        need(positive(entry[0]) and text(entry[1]), "invalid path issue or revision")


@dataclass(frozen=True, kw_only=True)
class Line:
    issue: int
    parent: int
    revision: str
    name: str
    origin: str
    owner: str
    question: str
    test: str
    prediction: str
    stop: str
    limit: int
    parked: str = ""
    reopen: str = ""

    def __post_init__(self) -> None:
        texts(self, "revision name origin owner question test prediction stop")
        need(
            all(positive(v) for v in (self.issue, self.parent, self.limit)),
            "line issue, parent and limit must be positive integers",
        )
        need(
            (
                self.parked == ""
                and self.reopen == ""
                and type(self.parked) is str
                and type(self.reopen) is str
            )
            or (text(self.parked) and text(self.reopen)),
            "parking requires both a reason and a reopening condition",
        )


@dataclass(frozen=True, kw_only=True)
class Study:
    project: str
    run: str
    root: int
    question: str
    baseline: str
    limit: int
    required: tuple[str, ...]
    lines: tuple[Line, ...]

    def __post_init__(self) -> None:
        texts(self, "project run question baseline")
        need(positive(self.root) and positive(self.limit), "root and limit must be positive integers")
        items(self.required, str, "required")
        items(self.lines, Line, "lines")
        need(len(set(self.required)) == len(self.required), "duplicate required name")


@dataclass(frozen=True, kw_only=True)
class Attempt:
    token: str
    worker: str
    path: tuple[tuple[int, str], ...]
    state: str
    start: int | None = None
    end: int | None = None
    evidence: str = ""

    def __post_init__(self) -> None:
        texts(self, "token worker state")
        _path(self.path)
        need(
            self.state in ("requested", "reserved", "unknown", "not_started", "ran"),
            "invalid attempt state",
        )
        need(
            type(self.evidence) is str and (self.evidence == "" or text(self.evidence)),
            "invalid evidence text",
        )
        if self.state in ("ran", "not_started"):
            need(text(self.evidence), "ran and not_started require evidence")
        if self.state == "ran":
            need(
                (self.start is None and self.end is None)
                or (positive(self.start) and positive(self.end) and self.end > self.start),
                "ran needs two ordered positive times or two unknown times",
            )
        else:
            need(self.start is None and self.end is None, "only ran may have times")


@dataclass(frozen=True, kw_only=True)
class Trigger:
    key: str
    kind: str
    evidence: str

    def __post_init__(self) -> None:
        texts(self, "key kind evidence")
        need(self.kind in ("success", "blocker", "contrary", "resources"), "invalid trigger kind")


@dataclass(frozen=True, kw_only=True)
class Choice:
    key: str
    action: str
    reason: str
    rival: str
    combination: str
    reversal: str
    fund: tuple[str, ...]
    scope: tuple[tuple[int, str], ...] = ()

    def __post_init__(self) -> None:
        texts(self, "key action reason rival combination reversal")
        need(
            self.action in ("continue", "redirect", "combine", "stop", "escalate"),
            "invalid choice action",
        )
        _path(self.scope, allow_empty=True)
        items(self.fund, str, "fund")
        need(len(set(self.fund)) == len(self.fund), "duplicate funded token")
        need(
            self.action not in ("stop", "escalate") or not self.fund,
            "stop and escalate cannot fund work",
        )


def _tree(study: Study):
    root = study.root
    lines = {line.issue: line for line in study.lines}
    need(len(lines) == len(study.lines) and root not in lines, "duplicate issue number")
    need(len({line.name for line in study.lines}) == len(lines), "duplicate line name")
    children: dict[int, list[int]] = {issue: [] for issue in (root, *lines)}
    for line in study.lines:
        need(line.parent in children, f"unknown parent for issue {line.issue}")
        children[line.parent].append(line.issue)
    paths: dict[int, tuple[int, ...]] = {root: (root,)}
    blocked = {root: False}
    queue = [root]
    for parent in queue:
        for issue in children[parent]:
            need(issue not in paths, "cycle in issue graph")
            paths[issue] = paths[parent] + (issue,)
            blocked[issue] = blocked[parent] or bool(lines[issue].parked)
            queue.append(issue)
    need(len(paths) == len(children), "issue graph is disconnected or cyclic")
    need(len(children[root]) >= 2, "open root needs at least two direct branches")
    direct_names = {lines[issue].name for issue in children[root]}
    need(set(study.required) <= direct_names, "required alternatives must be direct branches")
    revisions = {root: study.run, **{i: line.revision for i, line in lines.items()}}
    limits = {root: study.limit, **{i: line.limit for i, line in lines.items()}}
    return paths, blocked, revisions, limits


def _round(history, requests, triggers, choices, paths, revisions, root):
    prior: dict[str, Attempt] = {}
    for attempt in history:
        need(attempt.state != "requested", "a proposal is not history")
        need(
            attempt.token not in prior or prior[attempt.token] == attempt,
            f"conflicting history for token {attempt.token}",
        )
        prior[attempt.token] = attempt
    requested: set[str] = set()
    for attempt in requests:
        need(attempt.state == "requested", "new work must be requested")
        need(
            attempt.token not in prior and attempt.token not in requested,
            f"repeated proposal token {attempt.token}",
        )
        requested.add(attempt.token)
    trigger_keys = {trigger.key for trigger in triggers}
    choice_keys = {choice.key for choice in choices}
    need(len(trigger_keys) == len(triggers), "duplicate trigger key")
    need(len(choice_keys) == len(choices), "duplicate choice key")
    need(trigger_keys == choice_keys, "each trigger needs exactly one choice; no extras")
    need(not requests or bool(triggers), "requests require a bound funding decision")
    covered: set[str] = set()
    for choice in choices:
        scope = choice.scope or ((root, revisions[root]),)
        ids = tuple(issue for issue, revision in scope)
        need(ids[-1] in paths and ids == paths[ids[-1]], "choice scope violates current ancestry")
        need(
            all(revision == revisions[issue] for issue, revision in scope),
            "choice scope has superseded revisions",
        )
        scoped = {
            attempt.token for attempt in requests
            if attempt.path[:len(scope)] == scope
        }
        need(
            set(choice.fund) == scoped,
            "each choice must fund exactly the requests at or below its scope",
        )
        covered.update(scoped)
    need(covered == requested, "every request must be covered by a choice")
    return prior, requested


def _overlap(observed: list[Attempt], current: dict[str, bool]) -> dict[tuple[str, str], int]:
    overlap: dict[tuple[str, str], int] = {}
    observed.sort(key=lambda a: (a.start, a.token))
    for earlier, later in combinations(observed, 2):
        duration = min(earlier.end, later.end) - max(earlier.start, later.start)
        if duration <= 0:
            continue
        need(earlier.worker != later.worker, "overlapping observed tests on one worker")
        need(earlier.path[-1][0] != later.path[-1][0], "overlapping observed tests on one issue")
        if not (current[earlier.token] and current[later.token]):
            continue
        # A lead and its own descendants do not demonstrate competing lines.
        if len(earlier.path) > 1 and len(later.path) > 1 and earlier.path[1][0] != later.path[1][0]:
            overlap[(earlier.token, later.token)] = duration
    return overlap


def assess(
    *,
    study: Study,
    history: tuple[Attempt, ...],
    requests: tuple[Attempt, ...],
    triggers: tuple[Trigger, ...],
    choices: tuple[Choice, ...],
) -> dict:
    need(type(study) is Study, "invalid study")
    study.__post_init__()
    for value, cls, label in (
        (history, Attempt, "history"),
        (requests, Attempt, "requests"),
        (triggers, Trigger, "triggers"),
        (choices, Choice, "choices"),
    ):
        items(value, cls, label)
    paths, blocked, revisions, limits = _tree(study)
    prior, requested = _round(history, requests, triggers, choices, paths, revisions, study.root)
    spent = dict.fromkeys(paths, 0)
    reserved = dict.fromkeys(paths, 0)
    proposed = dict.fromkeys(paths, 0)
    buckets = {"ran": spent, "reserved": reserved, "unknown": reserved, "requested": proposed}
    workers: set[str] = set()
    targets: set[int] = set()
    observed: list[Attempt] = []
    current: dict[str, bool] = {}
    for attempt in (*prior.values(), *requests):
        ids = tuple(entry[0] for entry in attempt.path)
        target = ids[-1]
        need(target in paths and ids == paths[target], "attempt path violates retained ancestry")
        need(attempt.path[0][1] == study.run, "attempt root revision must equal study run")
        fresh = all(revision == revisions[issue] for issue, revision in attempt.path)
        current[attempt.token] = fresh
        if attempt.token in requested:
            need(fresh, "new request has superseded revisions")
            need(not blocked[target], "new request targets a parked issue or descendant")
        if attempt.state in ("reserved", "unknown", "requested"):
            need(attempt.worker not in workers, "worker has multiple outstanding attempts")
            need(target not in targets, "issue has multiple outstanding attempts")
            workers.add(attempt.worker)
            targets.add(target)
        counts = buckets.get(attempt.state)
        if counts is not None:
            for issue in ids:
                counts[issue] += 1
        if attempt.state == "ran" and attempt.start is not None:
            observed.append(attempt)
    remaining = {i: limits[i] - spent[i] - reserved[i] - proposed[i] for i in paths}
    for issue, amount in remaining.items():
        need(amount >= 0, f"effort limit exceeded at issue {issue}")
    overlap = _overlap(observed, current)
    return {
        "remaining": remaining,
        "spent": spent,
        "reserved": reserved,
        "overlap_ms": overlap,
        "proposed": proposed,
    }
