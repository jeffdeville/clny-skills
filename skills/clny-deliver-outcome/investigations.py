"""Check delegated decisions and derive private supervision status from the coordinator's recorded claims."""

from collections import Counter

import strategy_review


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def decision_errors(decision):
    fields = {"by", "evidence", "choice", "alternative", "reason", "until"}
    if not isinstance(decision, dict) or set(decision) != fields:
        yield "expected strategy decision fields"
        return
    for field in sorted(fields):
        if not text(decision[field]):
            yield f"missing strategy {field}"
    if all(text(v) for v in decision.values()):
        if decision["choice"].strip().casefold() == decision["alternative"].strip().casefold():
            yield "strategy alternative repeats the choice"


def validate_node(key, node, parent, nodes):
    fields = "lead question mode state premise epoch uses limit allowance plan accepted decision"
    require(isinstance(node, dict) and set(node) - {"evaluation"} == set(fields.split()), "invalid investigation fields")
    for field in ("lead", "question", "premise", "allowance"):
        require(text(node[field]), f"missing {key} {field}")
    require(node["mode"] in ("discovery", "strategy", "experiment", "evaluation", "delivery"),
            "unknown investigation mode")
    require(node["state"] in ("active", "review", "parked", "returned"), "unknown investigation state")
    for field in ("limit", "epoch"):
        require(type(node[field]) is int and node[field] > 0, f"invalid {field}")
    for field in ("plan", "accepted"):
        names = node[field]
        require(isinstance(names, list) and all(text(n) for n in names)
                and len(names) == len(set(names)), f"invalid {field}")
    uses = node["uses"]
    require(isinstance(uses, dict) and key not in uses, "invalid premise references")
    for source, revision in uses.items():
        require(source in nodes and type(revision) is int and 0 < revision <= nodes[source]["epoch"],
                "unknown or future premise")
    if parent is not None:
        require(parent in uses, "child must bind the parent premise")
        require(node["limit"] <= nodes[parent]["limit"], "child exceeds parent limit")
    errors = list(decision_errors(node["decision"]))
    require(not errors, ", ".join(errors))
    require(node["decision"]["by"] == node["lead"], "decision belongs to another lead")


def validate_change(node, old, supervisor_changed):
    require(node["question"] == old["question"], "open a new question under a new iteration")
    if node["lead"] != old["lead"]:
        require(supervisor_changed and node["epoch"] > old["epoch"],
                "replacement lead needs supervisor approval and a new premise binding")
    require(node["epoch"] >= old["epoch"], "premise rollback")
    if node["premise"] != old["premise"] or node["uses"] != old["uses"]:
        require(node["epoch"] > old["epoch"], "advance the affected premise")
    if node["epoch"] != old["epoch"]:
        require(not node["accepted"], "clear old approvals before reviewing a new premise")
    if node["limit"] > old["limit"] or node["allowance"] != old["allowance"]:
        require(supervisor_changed, "renewal requires a supervising decision")
    # A stop can restrict work immediately. It cannot approve new evidence by itself.
    if node != old and (node["state"] == "active" or node["epoch"] != old["epoch"]
                        or node["accepted"] != old["accepted"]):
        require(node["decision"] != old["decision"], "record the lead's new decision")


def assignment_leads(tasks, parents, nodes):
    leads = {}
    for op, task in tasks.items():
        assignment = task["assignment"]
        lead = assignment if assignment in nodes else parents[assignment]
        require(lead in nodes, "missing lead for operation")
        leads[op] = lead
    return leads


def validate_tree(policy, prior, parents, effects):
    nodes = policy["investigations"]
    before = prior.get("investigations", {})
    require(isinstance(nodes, dict) and nodes and before.keys() <= nodes.keys(),
            "retain the supervision tree")
    require(before or not effects, "begin supervision before the first claim")
    for key, node in nodes.items():
        parent = parents[key]
        validate_node(key, node, parent, nodes)
        require(node["mode"] not in ("strategy", "experiment") or "evaluation" in node,
                "declare a comparison before strategy or experiment work")
        strategy_review.validate(node, before.get(key, {}))
        if parent is None:
            require(node["lead"] == policy["owner"], "root decision needs the coordinator")
        supervisor = parent or key
        changed = nodes[supervisor]["decision"] != before.get(supervisor, {}).get("decision")
        if key in before:
            validate_change(node, before[key], changed)
        elif before and parent:
            require(changed, "delegate a new question through its parent")
    require(sum(parents[k] is None for k in nodes) == 1, "expected one supervising root")
    tasks = policy["operations"]
    leads = assignment_leads(tasks, parents, nodes)
    if before:
        for op, old in prior["operations"].items():
            require(op in tasks and dict(old, state=tasks[op]["state"]) == tasks[op],
                    "use a fresh operation ID for a changed assignment")
            require(leads[op] == assignment_leads({op: old}, parents, before)[op],
                    "cannot move a recorded operation to a different lead")
            key = leads[op]
            if before[key]["mode"] in ("delivery", "evaluation"):
                require(nodes[key]["mode"] == before[key]["mode"], "preserve delivery and evaluator roles")
    for key, node in nodes.items():
        for op in node["plan"] + node["accepted"]:
            require(leads.get(op) == key, "decision names another lead's operation")
        for op in node["accepted"]:
            require("return" in effects.get(op, {}), "only a returned operation can be reaccepted")
    return leads


def review(policy, prior, snapshot, effects, claims, *, held_rows):
    """Return coordinator memory, blocked operations and claim bindings. Preserve legacy runs."""
    if "investigations" not in policy:
        require("investigations" not in prior, "cannot drop supervision")
        return {}, {}, {}
    parents = {r["id"]: r["parent"] for r in snapshot["iterations"]}
    leads = validate_tree(policy, prior, parents, effects)
    nodes = policy["investigations"]
    used = Counter()
    for op in effects:
        key = leads[op]
        while key is not None:
            used[key] += 1
            key = parents[key]

    states = {}
    held = set(policy["holds"]) | held_rows

    def state(key, visiting):
        if key in states:
            return states[key]
        require(key not in visiting, "circular premise dependency")
        node = nodes[key]
        result = "held" if key in held else node["state"]
        for source, epoch in node["uses"].items():
            upstream = state(source, visiting | {key})
            if epoch != nodes[source]["epoch"] or upstream in ("stale", "review", "parked", "held"):
                result = "stale"
        states[key] = result
        return result

    memory = {}
    for key, node in nodes.items():
        require(used[key] <= node["limit"], "limit below committed work")
        memory[key] = dict(node, parent=parents[key], used=used[key], status=state(key, set()))

    blocked, bindings = {}, {}
    for op, key in leads.items():
        node = nodes[key]
        bindings[op] = dict(lead=key, epoch=node["epoch"])
        if states[key] in ("stale", "parked", "review", "held"):
            blocked[op] = "strategy"
        elif op in effects and claims.get(op) != bindings[op] and op not in node["accepted"]:
            blocked[op] = "reassess"
        elif "return" in effects.get(op, {}):
            continue
        elif strategy_review.waiting(key, nodes, op, node["mode"], set()):
            blocked[op] = "strategy"
        elif op not in node["plan"]:
            blocked[op] = "unplanned"
        else:
            while key is not None:
                if states[key] != "active":
                    blocked[op] = "strategy"
                elif op not in effects and used[key] >= nodes[key]["limit"]:
                    blocked[op] = "allowance"
                key = parents[key]
    return memory, blocked, bindings
