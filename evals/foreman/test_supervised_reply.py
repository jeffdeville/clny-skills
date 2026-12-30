"""Lose the process handle, then the lead response, across actual store reopens."""

from dataclasses import replace
import hashlib
import json
import os
import unittest

from evals.foreman.test_brood_launch import LaunchFixture
from scripts.assignment_admission import Admission, Hold as LaunchHold
from scripts.brood_launch import MAX_REPLY, inspect_reply
from scripts.child_delivery import Delivery
from scripts.current_reports import (
    Clearance,
    EarlierDecision,
    history_ref,
    wake_with_exits,
)
from scripts.issue_handoff import Window
from scripts.parent_returns import Decision, Hold, ParentReturns, Scope
from scripts.supervised_reply import (
    Approval, ApprovedReply, FinishedBatch, prepare, wake_finished,
)


class Reopen(LaunchFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        running = self.start(self.turn.prompt)
        self.assertEqual(running.process.wait(timeout=5), 0)
        self.record = running.record
        self.reply = self.record / "reply"
        self.native = running.native
        self.approval = Approval(
            grant=self.grant,
            native=self.native,
            pid=running.process.pid,
            reply_digest=hashlib.sha256(self.reply.read_bytes()).hexdigest(),
            attempt=7,
            recipient="lead",
            cost="two minutes",
            completed="unknown",
            summary=json.dumps(
                dict(
                    issue=15,
                    action="continue",
                    reason="missing control",
                    evidence="one case",
                    contrary="conflicting report",
                    remaining="second case",
                    reversal="control disagrees",
                    next_step="compare",
                )
            ),
        )
        self.pin = self.approval.fingerprint()
        self.admission = Admission(self.store, **self.identity)

    def read(self):
        return inspect_reply(
            admission=self.admission, grant=self.grant, native=self.native
        )

    def settle(self):
        self.admission.settle(
            self.grant,
            native=self.native,
            outcome="finished",
            cost="two minutes",
            stopped=True,
            reconciled=True,
            evidence="process and effects checked",
        )

    def prepare(self, *, outside_clear=True):
        return prepare(
            admission=self.admission,
            approval=self.approval,
            approved_fingerprint=self.pin,
            no_outside_response=outside_clear,
        )

    def test_inspection_is_private_and_cannot_settle(self):
        before = self.admission.inspect()
        found = self.read()
        self.assertEqual(found.answer["text"], "candidate")
        self.assertNotIn("candidate", repr(found))
        self.assertIsNone(found.answer["verified_usage"])
        self.assertIsNone(found.exit_code)
        self.assertRaises(Hold, self.prepare)
        self.assertEqual(before, self.admission.inspect())
        with self.assertRaises(LaunchHold):
            inspect_reply(
                admission=self.admission,
                grant=replace(self.grant, packet="changed"),
                native=self.native,
            )
        with self.assertRaises(LaunchHold):
            inspect_reply(admission=self.admission, grant=self.grant, native="other")

    def test_incomplete_duplicate_oversize_or_redirected_files(self):
        for name in ("launch.json", "process.json", "reply"):
            path = self.record / name
            original = path.read_bytes()
            first = original.split(b",")[0].split(b"}")[0]
            for raw in (b"", original[:-3], first + b"," + original[1:]):
                path.write_bytes(raw)
                self.assertRaises(LaunchHold, self.read)
            path.write_bytes(original)
            self.read()
        self.reply.write_bytes(b" " * MAX_REPLY + self.reply.read_bytes())
        self.assertRaises(LaunchHold, self.read)
        self.reply.unlink()
        self.assertRaises(LaunchHold, self.read)
        self.reply.symlink_to(self.record / "process.json")
        self.assertRaises(LaunchHold, self.read)
        self.reply.unlink()
        os.mkfifo(self.reply)
        self.assertRaises(LaunchHold, self.read)

    def test_authorization_pins_and_prior_manual_response(self):
        self.settle()
        for outside_clear in (None, False, 1):
            self.assertRaises(Hold, self.prepare, outside_clear=outside_clear)
        original = self.approval
        for change in (
            dict(recipient="other"),
            dict(attempt=8),
            dict(summary=original.summary + " "),
            dict(cost="free"),
            dict(completed="today"),
        ):
            self.approval = replace(original, **change)
            self.assertRaises(Hold, self.prepare)
        self.approval = original
        notice = self.prepare().delivery.notice
        with self.assertRaises(Hold):
            Delivery.from_enqueued(
                recipient="lead",
                event=dict(
                    event="inbox.enqueued",
                    inbox=dict(id=notice, sender="original", text="body"),
                ),
            )
        self.admission.control(
            action="pause", expected=0, requested="now", evidence="stop"
        )
        self.read()
        self.assertRaises(Hold, self.prepare)
        self.admission.control(
            action="release", expected=1, requested="later", evidence="resume"
        )
        self.assertRaises(Hold, self.prepare)

    def test_one_lead_call_after_losing_acknowledgement(self):
        self.settle()
        scope = Scope(
            project=self.grant.project,
            run=self.grant.run,
            path=(10,),
            mode="implementation",
            revision="root",
        )
        path = self.root / "parent"
        store = ParentReturns.create(path, scope)
        history = history_ref(store)
        previous = ()
        responses = []

        def current():
            return FinishedBatch(
                scope=scope,
                replies=(ApprovedReply(
                    approval=self.approval, approved_fingerprint=self.pin,
                    no_outside_response=True,
                ),),
                obligations=("verify control",), evidence=self.pin,
                history=history, previous=previous, control_version=0,
            )

        def lead(fresh, brief):
            (item,) = fresh
            responses.append(
                (
                    item,
                    Decision(
                        action="continue",
                        reason="compare",
                        notices=(item.notice,),
                        obligations="verify control",
                        follow_up="second case",
                    ),
                )
            )
            raise RuntimeError("acknowledgement lost")

        def wake():
            return wake_finished(
                admission=self.admission, store=store,
                read_approval=current, decide=lead,
            )

        self.assertRaises(Hold, wake)
        store = ParentReturns(path, scope)
        self.assertRaises(Hold, wake)
        ((item, decision),) = responses
        self.assertIn("Supervisor summary", item.evidence)
        self.assertIn(self.approval.reply_digest, item.evidence)
        self.assertNotIn("candidate", repr(item))
        self.assertEqual(
            (item.cost, item.completed, item.contrary),
            ("two minutes", "unknown", "conflicting report"),
        )
        (batch,) = store.history()
        self.assertEqual(batch["status"], "reserved")
        store.resolve(
            batch["id"],
            decision,
            current=lambda: scope,
            evidence="saved response",
            basis="recovered",
        )
        self.assertRaises(Hold, wake)
        store.confirm(
            batch["id"],
            decision,
            current=lambda: scope,
            tracker="checked tracker readback",
        )
        history = history_ref(store)
        previous = (
            EarlierDecision(
                batch=batch["id"],
                notices=decision.notices,
                replaced=(),
                revision=scope.revision,
                original_basis="recovered",
                basis="recovered",
                action=decision.action,
                reason=decision.reason,
                evidence="readback",
                risks="missing control",
            ),
        )
        self.assertEqual(wake(), "covered")
        original = self.reply.read_bytes()
        self.reply.write_bytes(original.replace(b"candidate", b"swapped"))
        self.assertRaises(Hold, wake)
        self.reply.write_bytes(original)
        self.assertEqual(wake(), "covered")
        self.approval = replace(
            self.approval,
            summary=self.approval.summary.replace("one case", "both cases"),
        )
        self.pin = self.approval.fingerprint()
        self.assertEqual(self.prepare().delivery.notice, item.notice)
        self.assertRaises(Hold, wake)
        self.assertEqual(len(responses), 1)
        self.assertEqual(
            (self.turn.workspace / "codex/calls").read_text().splitlines(),
            [self.turn.prompt],
        )

    def test_finished_nested_siblings_current_authority_and_covered_prefix(self):
        from scripts.brood_launch import launch

        self.settle()
        scope = Scope(
            project=self.grant.project, run=self.grant.run,
            path=(10, 20), mode="implementation", revision="parent-v2",
        )
        store = ParentReturns.create(self.root / "nested", scope)
        jobs = []

        def child(issue):
            task = self.request(f"child-{issue}")
            grant = replace(
                self.grant, worker=f"worker-{issue}", attempt=f"attempt-{issue}",
                packet=task.digest(),
                path=((10, "root"), (20, "parent-v2"), (issue, "child-v9")),
            )
            job = launch(
                admission=self.admission, grant=grant, current=lambda: grant, turn=task,
            )
            self.assertEqual(job.process.wait(timeout=5), 0)
            self.admission.settle(
                grant, native=job.native, outcome="finished", cost="two minutes",
                stopped=True, reconciled=True, evidence="process and effects checked",
            )
            approval = replace(
                self.approval, grant=grant, native=job.native, pid=job.process.pid,
                reply_digest=hashlib.sha256((job.record / "reply").read_bytes()).hexdigest(),
                summary=json.dumps(dict(json.loads(self.approval.summary), issue=issue)),
            )
            jobs.append(task)
            return ApprovedReply(
                approval=approval, approved_fingerprint=approval.fingerprint(),
                no_outside_response=True,
            )

        first, second = child(21), child(22)
        batch = FinishedBatch(
            scope=scope, replies=(first, second), obligations=("verify control",),
            history=history_ref(store), control_version=0, evidence="both independently checked",
        )
        calls = []

        def lead(fresh, brief):
            calls.append((fresh, brief))
            self.assertEqual(brief.scope, scope)
            self.assertEqual(brief.obligations, batch.obligations)
            self.assertTrue(all(item.contrary == "conflicting report" for item in fresh))
            return Decision(
                action="continue", reason="compare", notices=tuple(r.notice for r in fresh),
                obligations="verify control", follow_up="second case",
            )

        def wake(read=None):
            return wake_finished(
                admission=self.admission, store=store,
                read_approval=read or (lambda: batch), decide=lead,
            )

        changed = replace(second.approval, recipient="other")
        mixed = replace(second, approval=changed, approved_fingerprint=changed.fingerprint())
        for invalid in (
            None, replace(batch, replies=()), replace(batch, replies=(first,)),
            replace(batch, replies=(first, first, second)),
            replace(batch, replies=(first, mixed)),
            replace(batch, scope=replace(scope, revision="child-v9")),
            replace(batch, replies=(replace(first, approved_fingerprint="altered"), second)),
            replace(batch, replies=(replace(first, no_outside_response=False), second)),
            replace(batch, control_version=1), replace(batch, history="unreviewed"),
        ):
            with self.subTest(invalid=type(invalid).__name__):
                self.assertRaises(Hold, wake, lambda: invalid)
                self.assertEqual(calls, [])
                self.assertEqual(store.history(), [])

        for replacement in (None, replace(batch, evidence="changed authority")):
            reads = iter((batch, replacement))
            self.assertRaises(Hold, wake, lambda: next(reads))
            self.assertEqual(calls, [])

        # The root child from setUp is unrelated to this nested parent.
        self.assertEqual(wake(), "decided")
        self.assertEqual(tuple(r.child for r in calls[0][0]), (21, 22))
        self.assertRaises(Hold, wake)
        self.assertEqual(len(calls), 1)
        (saved,) = store.history()
        decision = Decision(**{**saved["decision"], "notices": tuple(saved["decision"]["notices"])})
        store.confirm(saved["id"], decision, current=lambda: scope, tracker="checked readback")
        batch = replace(
            batch, history=history_ref(store),
            previous=(EarlierDecision(
                batch=saved["id"], notices=decision.notices, replaced=(),
                revision=scope.revision, original_basis="lead", basis="lead",
                action=decision.action, reason=decision.reason,
                evidence="independent readback", risks="missing control",
            ),),
        )
        self.assertEqual(wake(), "covered")
        third = child(23)
        self.assertRaises(Hold, wake)
        batch = replace(batch, replies=(first, second, third))
        self.assertEqual(wake(), "decided")
        self.assertEqual(tuple(r.child for r in calls[-1][0]), (23,))
        self.assertEqual(len(calls), 2)
        self.admission.control(
            action="replace", issue=21, revision="replaced", expected=0,
            requested="now", evidence="scope changed",
        )
        batch = replace(batch, control_version=1)
        self.assertRaises(Hold, wake)
        batch = replace(batch, replies=(second, third))
        self.assertRaises(Hold, wake)
        self.assertEqual(len(calls), 2)
        for task in (self.turn, *jobs):
            self.assertEqual((task.workspace / "codex/calls").read_text().splitlines(), [task.prompt])

    def _last_preparation_change(self, *, after_lead=False, change="replace"):
        from contextlib import contextmanager
        from unittest.mock import patch
        from scripts import current_reports, issue_handoff, supervised_reply
        from scripts.brood_launch import launch

        self.settle()
        task = self.request("last-sibling")
        grant = replace(
            self.grant, worker="bob", attempt="two", packet=task.digest(),
            path=((10, "root"), (16, "second")),
        )
        job = launch(
            admission=self.admission, grant=grant, current=lambda: grant, turn=task,
        )
        self.assertEqual(job.process.wait(timeout=5), 0)
        self.admission.settle(
            grant, native=job.native, outcome="finished", cost="two minutes",
            stopped=True, reconciled=True, evidence="separate result",
        )
        sibling = replace(
            self.approval, grant=grant, native=job.native, pid=job.process.pid,
            reply_digest=hashlib.sha256((job.record / "reply").read_bytes()).hexdigest(),
            summary=json.dumps(dict(json.loads(self.approval.summary), issue=16)),
        )
        scope = Scope(
            project=grant.project, run=grant.run, path=(10,),
            mode="implementation", revision="root",
        )
        path = self.root / "last-preparation-parent"
        store = ParentReturns.create(path, scope)
        batch = FinishedBatch(
            scope=scope,
            replies=tuple(ApprovedReply(
                approval=a, approved_fingerprint=a.fingerprint(),
                no_outside_response=True,
            ) for a in (self.approval, sibling)),
            obligations=("verify control",), history=history_ref(store),
            control_version=0, evidence="independent review",
        )
        permission = batch
        responses = []
        armed = False
        fired = False
        original_check = current_reports._check
        original_prepare = supervised_reply.prepare
        renewal_pending = False
        releases = []
        release_errors = []

        def read_approval():
            nonlocal permission, renewal_pending, fired
            approved = permission
            if renewal_pending:
                renewal_pending = False
                fired = True
                if change == "renewal-control":
                    # This must succeed without waiting on a review-held lock.
                    self.admission.control(
                        action="replace", issue=15, revision="renewed-replacement",
                        expected=0, requested="now", evidence="changed during renewal",
                    )
                else:
                    import sqlite3
                    from threading import Timer

                    # Enter a real competing transaction inside the final read.
                    # The old post-renewal inventory would wait behind this lock.
                    competitor = sqlite3.connect(
                        self.admission.database, timeout=0, isolation_level=None,
                        check_same_thread=False,
                    )
                    try:
                        competitor.execute("BEGIN IMMEDIATE")
                    except Exception:
                        competitor.close()
                        raise

                    def withdraw_and_release():
                        nonlocal permission
                        try:
                            permission = None
                            competitor.rollback()
                        except Exception as exc:
                            release_errors.append(exc)
                        finally:
                            competitor.close()

                    release = Timer(0.1, withdraw_and_release)
                    releases.append(release)
                    release.start()
            return approved

        original_context = issue_handoff._context
        original_db = store._db
        in_lead = False
        saving_answer = False

        def entering_lead(**kwargs):
            nonlocal in_lead
            context = original_context(**kwargs)
            in_lead = True
            return context

        def checked(admission, clearance):
            nonlocal armed
            result = original_check(admission, clearance)
            # The last renewal prepares each sibling after the snapshot check.
            # The save path has a second refresh inside the write transaction.
            # Target that final refresh for contention, not the earlier callback.
            boundary = in_lead and bool(responses) is after_lead
            if after_lead and change in ("contention", "renewal-control"):
                boundary = saving_answer
            if boundary and not fired and change != "write":
                armed = True
            return result

        @contextmanager
        def transaction(*, write=False):
            nonlocal permission, fired, saving_answer
            with original_db(write=write) as db:
                saving_answer = write and bool(responses)
                if change == "write" and responses and write and not fired:
                    # Simulate withdrawal while waiting for the decision write lock.
                    permission = None
                    fired = True
                yield db
                saving_answer = False

        def preparing(**kwargs):
            nonlocal permission, armed, fired, renewal_pending
            if armed and kwargs["approval"].grant == grant:
                armed = False
                if change in ("contention", "renewal-control"):
                    result = original_prepare(**kwargs)
                    renewal_pending = True
                    return result
                fired = True
                if change == "replace":
                    self.admission.control(
                        action="replace", issue=15, revision="replaced", expected=0,
                        requested="now", evidence="earlier sibling invalidated",
                    )
                elif change == "list":
                    permission = replace(batch, replies=list(batch.replies))
                elif change == "withdraw":
                    permission = None
                else:
                    permission = replace(batch, replies=(
                        replace(batch.replies[0], no_outside_response=1),
                        batch.replies[1],
                    ))
            return original_prepare(**kwargs)

        def lead(fresh, brief):
            decision = Decision(
                action="continue", reason="compare",
                notices=tuple(item.notice for item in fresh),
                obligations="verify control", follow_up="second case",
            )
            # Retain the private response without dispatching follow-up work.
            responses.append(decision)
            return decision

        with (
            patch.object(store, "_db", new=transaction),
            patch.object(issue_handoff, "_context", new=entering_lead),
            patch.object(current_reports, "_check", new=checked),
            patch.object(supervised_reply, "prepare", new=preparing),
        ):
            try:
                self.assertRaises(
                    Hold, wake_finished, admission=self.admission, store=store,
                    read_approval=read_approval, decide=lead,
                )
            finally:
                for release in releases:
                    release.join()
        self.assertEqual(release_errors, [])
        if change == "contention":
            self.assertEqual(len(releases), 1)
            self.assertIsNone(permission)
        if change == "renewal-control":
            self.assertEqual(self.admission.inspect()["version"], 1)
        self.assertTrue(fired, "must reach the requested change during handoff")
        self.assertEqual(len(responses), int(after_lead))
        (reserved,) = ParentReturns(path, scope).history()
        self.assertEqual(reserved["status"], "reserved")
        self.assertIsNone(reserved.get("decision"))
        for turn in (self.turn, task):
            self.assertEqual(
                (turn.workspace / "codex/calls").read_text().splitlines(),
                [turn.prompt],
            )

    def test_sqlite_contention_after_renewal_blocks_lead(self):
        self._last_preparation_change(change="contention")

    def test_sqlite_contention_after_renewal_keeps_private_response_unsaved(self):
        self._last_preparation_change(after_lead=True, change="contention")

    def test_control_change_during_renewal_blocks_lead(self):
        self._last_preparation_change(change="renewal-control")

    def test_control_change_during_renewal_blocks_persistence(self):
        self._last_preparation_change(after_lead=True, change="renewal-control")

    def test_last_preparation_replacement_blocks_lead(self):
        self._last_preparation_change()

    def test_last_preparation_replacement_blocks_persistence(self):
        self._last_preparation_change(after_lead=True)

    def test_last_preparation_independent_withdrawal(self):
        self._last_preparation_change(change="withdraw")

    def test_last_preparation_boolean_is_not_integer_approval(self):
        self._last_preparation_change(change="boolean")

    def test_last_preparation_requires_the_original_reply_tuple(self):
        self._last_preparation_change(change="list")

    def test_withdrawal_while_waiting_to_record_keeps_reservation(self):
        self._last_preparation_change(after_lead=True, change="write")

    def test_finished_pause_during_lead_keeps_reservation(self):
        self.settle()
        scope = Scope(
            project=self.grant.project, run=self.grant.run, path=(10,),
            mode="implementation", revision="root",
        )
        path = self.root / "paused-parent"
        store = ParentReturns.create(path, scope)
        batch = FinishedBatch(
            scope=scope, replies=(ApprovedReply(
                approval=self.approval, approved_fingerprint=self.pin,
                no_outside_response=True,
            ),), obligations=("verify control",), history=history_ref(store),
            control_version=0, evidence="independent review",
        )
        responses = []
        private = self.root / "private-lead-answer.json"

        def lead(fresh, brief):
            decision = Decision(
                action="continue", reason="compare",
                notices=tuple(item.notice for item in fresh),
                obligations="verify control", follow_up="second case",
            )
            responses.append(decision)
            with open(private, "x", opener=lambda p, flags: os.open(p, flags, 0o600)) as saved:
                json.dump(dict(
                    action=decision.action, reason=decision.reason,
                    notices=decision.notices, obligations=decision.obligations,
                    follow_up=decision.follow_up,
                ), saved)
            self.admission.control(
                action='pause', requested='now', evidence='owner pause', expected=0,
            )
            return decision

        def wake():
            return wake_finished(
                admission=self.admission, store=store,
                read_approval=lambda: batch, decide=lead,
            )

        self.assertRaises(Hold, wake)
        self.assertTrue(self.admission.inspect()["paused"])
        self.assertEqual(len(responses), 1)
        self.assertEqual(json.loads(private.read_text())["action"], "continue")
        (reserved,) = store.history()
        self.assertEqual(reserved["status"], "reserved")
        self.assertIsNone(reserved.get("decision"))
        store = ParentReturns(path, scope)
        self.assertRaises(Hold, wake)
        self.assertEqual(len(responses), 1)
        self.assertEqual(store.history(), [reserved])
        self.assertEqual(
            (self.turn.workspace / "codex/calls").read_text().splitlines(),
            [self.turn.prompt],
        )

    def test_finished_omission_includes_old_parent_paths(self):
        from unittest.mock import patch

        self.settle()
        scope = Scope(
            project=self.grant.project, run=self.grant.run, path=(10,),
            mode="implementation", revision="root",
        )
        store = ParentReturns.create(self.root / "omitted", scope)
        batch = FinishedBatch(
            scope=scope, replies=(ApprovedReply(
                approval=self.approval, approved_fingerprint=self.pin,
                no_outside_response=True,
            ),), obligations=("verify control",), history=history_ref(store),
            control_version=0, evidence="independent review",
        )
        snapshot = self.admission.inspect()
        original = snapshot["attempts"][0]
        for index, path in enumerate((
            [[10, "old-parent"], [16, "old-child"]],
            [[99, "old-root"], [10, "root"], [17, "old-child"]],
        )):
            attempt = f"omitted-{index}"
            omitted = dict(
                original, attempt=attempt, native=f"omitted-native-{index}", stale=True,
                worker=f"omitted-worker-{index}", issue=path[-1][0],
                grant=dict(
                    original["grant"], attempt=attempt,
                    worker=f"omitted-worker-{index}", path=path,
                ),
            )
            calls = []

            def lead(fresh, brief):
                calls.append(fresh)
                return Decision(
                    action="continue", reason="compare",
                    notices=tuple(item.notice for item in fresh),
                    obligations="verify control", follow_up="second case",
                )

            with patch.object(Admission, "inspect", return_value=dict(
                snapshot, attempts=[original, omitted],
            )):
                self.prepare()
                self.assertRaises(
                    Hold, wake_finished, admission=self.admission, store=store,
                    read_approval=lambda: batch, decide=lead,
                )
            self.assertEqual(calls, [])
            self.assertEqual(store.history(), [])

            # Change only the omitted row's parent: it is now unrelated due work.
            unrelated_path = [pair[:] for pair in path]
            unrelated_path[-2][0] = 98
            unrelated = dict(
                omitted, grant=dict(omitted["grant"], path=unrelated_path),
            )
            control = ParentReturns.create(self.root / f"unrelated-{index}", scope)
            control_batch = replace(batch, history=history_ref(control))
            with patch.object(Admission, "inspect", return_value=dict(
                snapshot, attempts=[original, unrelated],
            )):
                self.assertEqual(wake_finished(
                    admission=self.admission, store=control,
                    read_approval=lambda: control_batch, decide=lead,
                ), "decided")
            self.assertEqual(len(calls), 1)
            self.assertEqual(tuple(item.child for item in calls[0]), (15,))
            (saved,) = control.history()
            self.assertIsNotNone(saved["decision"])
        self.assertEqual((self.turn.workspace / "codex/calls").read_text().splitlines(), [self.turn.prompt])

    def test_restart_can_exclude_a_replaced_child_and_deliver_its_sibling(self):
        from scripts.brood_launch import launch
        from scripts.current_reports import Exclusion
        from scripts.issue_handoff import collect

        self.settle()
        original = self.prepare()
        task = self.request("sibling")
        grant = replace(
            self.grant,
            worker="bob",
            attempt="two",
            packet=task.digest(),
            path=((10, "root"), (16, "second")),
        )
        job = launch(
            admission=self.admission, grant=grant, current=lambda: grant, turn=task
        )
        self.assertEqual(job.process.wait(timeout=5), 0)
        self.admission.settle(
            grant,
            native=job.native,
            outcome="finished",
            cost="two minutes",
            stopped=True,
            reconciled=True,
            evidence="separate result",
        )
        sibling = replace(
            self.approval,
            grant=grant,
            native=job.native,
            pid=job.process.pid,
            reply_digest=hashlib.sha256(
                (job.record / "reply").read_bytes()
            ).hexdigest(),
            summary=json.dumps(
                dict(
                    json.loads(self.approval.summary), issue=16, evidence="sibling only"
                )
            ),
        )
        pins = (self.pin, sibling.fingerprint())
        self.admission.control(
            action="replace",
            issue=15,
            revision="revised",
            expected=0,
            requested="now",
            evidence="change scope",
        )
        self.admission = Admission(self.store, **self.identity)
        scope = Scope(
            project=grant.project,
            run=grant.run,
            path=(10,),
            mode="implementation",
            revision="root",
        )
        store = ParentReturns.create(self.root / "lead", scope)
        history = history_ref(store)
        calls = []

        def rebuild(index, exclude):
            return prepare(
                admission=self.admission,
                approval=(self.approval, sibling)[index],
                approved_fingerprint=pins[index],
                no_outside_response=True,
                for_exclusion_only=exclude,
            )

        self.assertRaises(Hold, rebuild, 0, False)
        self.assertRaises(Hold, rebuild, 0, 1)
        self.assertRaises(Hold, rebuild, 1, True)
        self.assertEqual(rebuild(0, True), original)

        def current():
            old, active = rebuild(0, True), rebuild(1, False)
            window = Window(
                scope=scope,
                lineage=grant.path[:-1],
                recipient="lead",
                assignments=(old.assignment, active.assignment),
                reports=(old.report, active.report),
                deliveries=(old.delivery, active.delivery),
                obligations=("follow both",),
            )
            exclusion = Exclusion(
                child=15,
                attempt=7,
                notices=old.assignment.notices,
                reason="scope changed",
                disposition="exclude",
                replacement="awaiting new work",
            )
            return Clearance(
                window=window,
                launches=(old.launch, active.launch),
                excluded=collect(window=window)[:1],
                exclusions=(exclusion,),
                history=history,
                evidence="both checked",
                control_version=1,
            )

        def lead(fresh, brief):
            calls.append((fresh, brief))
            return Decision(
                action="continue",
                reason="verify sibling",
                notices=tuple(r.notice for r in fresh),
                obligations="follow both",
                follow_up="check replacement",
            )

        def wake(clearance):
            return wake_with_exits(
                admission=self.admission,
                store=store,
                clearance=clearance,
                authorized=current,
                decide=lead,
            )

        self.assertRaises(Hold, wake, replace(current(), excluded=(), exclusions=()))
        self.assertEqual(wake(current()), "decided")
        (((item,), brief),) = calls
        self.assertEqual(item.child, 16)
        self.assertEqual(brief.exclusions[0].child, 15)
        self.assertNotIn("one case", repr(calls))
        self.assertNotIn(self.approval.reply_digest, repr(calls))
        self.admission.control(
            action="pause", expected=1, requested="later", evidence="pause"
        )
        self.assertRaises(Hold, rebuild, 0, True)
        self.assertRaises(Hold, rebuild, 1, False)
