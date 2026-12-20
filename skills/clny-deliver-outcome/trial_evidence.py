"""Connect strategy decisions to the original delegated operations and verified returns."""

from strategy_review import fields, identity, require


def assignments(key, card, tasks, bindings):
    trial = card["trial"]
    fields(trial, "scout challenge grade scorecard")
    runs = trial.get("runs")
    options = card["options"]
    active = {name for name, item in options.items() if item["state"] != "excluded"}
    require(isinstance(runs, dict) and set(runs) == active and len(active) >= 2
            and card["baseline"] in active, "freeze the baseline and every viable rival")
    discovery = [trial["scout"], trial["challenge"]]
    testing = [*runs.values(), trial["grade"]]
    operations = discovery + testing
    require(len(set(operations)) == len(operations) and all(
        op in tasks and bindings[op]["lead"] == key for op in operations),
        "use distinct operations under the decision lead")
    for field in ("role", "mandate"):
        require(len({identity(tasks[op][field]) for op in operations}) == len(operations),
                "separate discovery, challenge, advocacy and grading mandates and roles")
    for name, op in runs.items():
        require(tasks[op]["role"] == options[name]["advocate"], "bind each advocate to its assignment")
    grade = tasks[trial["grade"]]
    require(grade["role"] == trial["grader"] and set(grade["depends_on"]) == set(runs.values()),
            "the independent grader must wait for all the contenders")
    return discovery, testing


def check(nodes, prior, tasks, statuses, claims, bindings, read_score):
    """Check transitions strictly. Drift in a saved choice suspends use without losing recovery."""
    invalid = set()
    for key, node in nodes.items():
        card = node.get("evaluation", {})
        stage = card.get("stage")
        graded = any(o["state"] == "tested" for o in card.get("options", {}).values())
        if stage == "directed" or (stage != "frozen" and not graded):
            continue
        old = prior.get(key, {})
        entering = old.get("epoch") != node["epoch"] or old.get("evaluation", {}).get("stage") != stage
        discovery, testing = assignments(key, card, tasks, bindings)
        if entering and stage == "frozen":
            require(set(testing) <= set(node["plan"]), "include every contender and grader in the frozen plan")
            require(not set(testing).intersection(claims), "freeze before any contender or grader starts")
        required = discovery + (testing if graded else [])
        current = all(statuses[op] == "returned" and claims.get(op) == bindings[op] for op in required)
        if current and graded:
            require(all(o["state"] in ("tested", "excluded") for o in card["options"].values()),
                    "record partial studies without grades and leave the comparison inconclusive")
            trial = card["trial"]
            expected = {op: card["options"][name].get("result") for name, op in trial["runs"].items()}
            current = read_score(trial["grade"], trial["scorecard"]) == dict(
                decision=key, epoch=node["epoch"], trial=trial["id"], results=expected)
        if not current:
            require(not entering, "need current independent returns and matching trial grades")
            invalid.add(key)
    return invalid


def suspend(memory, bindings, invalid, blocked):
    """Propagate withdrawn evidence through declared premises including dependent siblings."""
    while invalid:
        key = invalid.pop()
        if memory[key].get("comparison_review"):
            continue
        memory[key]["comparison_review"] = True
        invalid.update(other for other, node in memory.items() if key in node["uses"])
    for op, binding in bindings.items():
        if memory[binding["lead"]].get("comparison_review"):
            blocked[op] = "strategy"


def discovery_plans(nodes, tasks, bindings, entries, statuses):
    """A new name or child cannot extend open discovery beyond its last reviewed plan."""
    waiting = set()
    for key, node in nodes.items():
        card = node.get("evaluation", {})
        if card.get("stage") != "open":
            continue
        scope = {key}
        while True:
            linked = {k for k, n in nodes.items() if scope.intersection(n["uses"])}
            if linked <= scope:
                break
            scope.update(linked)
        work = {op for op, binding in bindings.items() if binding["lead"] in scope}
        reviewers = {op for op in work if tasks[op]["role"] == "Strategy reviewer"
                     and bindings[op]["lead"] == key}
        allowed = None
        started = set()
        pending = set()
        completed = set()
        last_review = None
        for entry in entries:
            past = entry["control"].get("investigations", {})
            previous = past.get(key, {})
            if not previous:
                continue
            event = entry["event"]
            op = event.get("operation")
            if event["kind"] == "claim" and op in work:
                started.add(op)
                if op in reviewers:
                    if previous["epoch"] == node["epoch"]:
                        pending.add(op)
                else:
                    pending.clear()
                    completed.clear()
                    if allowed is None:
                        allowed = {p for k in scope if k in past for p in past[k]["plan"]}
            if event["kind"] == "return" and op in pending:
                pending.remove(op)
                completed.add(op)
            review = previous.get("evaluation", {}).get("review")
            if event["kind"] == "record" and review and review != last_review and review in completed:
                if statuses.get(review) == "returned":
                    retained = (allowed or set()) & started
                    allowed = retained | {p for k in scope if k in past for p in past[k]["plan"]}
                completed.clear()
            last_review = review
        if allowed is not None:
            waiting.update(work - allowed - reviewers)
    return waiting
