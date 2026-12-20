"""Validate the Foreman's private comparison and its continuity across recorded decisions."""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(record, names):
    require(isinstance(record, dict), "expected a strategy record")
    for name in names.split():
        require(isinstance(record.get(name), str) and record[name].strip(), f"missing strategy {name}")


def identity(value):
    return " ".join(value.casefold().split())


def protocol(card):
    """Separate preregistered comparisons from observations and owner responses."""
    candidates = {key: (item["advocate"], item["mechanism"], item["prediction"])
                  for key, item in card["options"].items()}
    return card["direction"], card["baseline"], card.get("trial"), candidates


def check_options(card):
    options = card.get("options")
    require(isinstance(options, dict) and card["baseline"] in options, "name a baseline")
    trial = card.get("trial")
    if "trial" in card:
        fields(trial, "id consumer cases rule grader tie")
    if card["stage"] == "frozen":
        require(isinstance(trial, dict) and isinstance(trial.get("runs"), dict), "name trial operations")
    if card["stage"] in ("frozen", "selected"):
        require(card["effort"] != "none", "cannot run a skipped comparison")
        require(trial, "freeze a shared test")
    mechanisms, advocates = set(), set()
    for key, item in options.items():
        require(isinstance(key, str) and key.strip(), "missing option id")
        fields(item, "mechanism prediction advocate state evidence reopen")
        mechanism = identity(item["mechanism"])
        advocate = identity(item["advocate"])
        require(mechanism not in mechanisms, "group variants under one mechanism")
        mechanisms.add(mechanism)
        require(advocate not in advocates, "assign distinct advocates")
        advocates.add(advocate)
        if trial:
            require(advocate != identity(trial["grader"]), "advocate cannot grade the trial")
        state = item["state"]
        require(state in ("open", "tested", "excluded", "weak", "parked"), "unknown rival state")
        if card["stage"] == "frozen":
            require(state in ("open", "excluded"), "resolve weak or parked contenders before freezing")
        if state == "tested":
            require(card["stage"] not in ("open", "frozen"), "keep pilot evidence separate")
            require(trial and item.get("trial") == trial["id"], "incomparable trial")
            require(item.get("result") in ("best", "behind"), "missing comparative result")
        else:
            require("result" not in item and "trial" not in item, "unexpected trial result")


def check_choice(card):
    stage = card["stage"]
    if stage not in ("selected", "directed"):
        require("choice" not in card and "basis" not in card, "unresolved choice")
        return
    fields(card, "choice")
    options = card["options"]
    choice = card["choice"]
    require(choice in options, "unknown choice")
    if stage == "directed" or card["surprise"] == "high":
        fields(card, "consent")
    if stage == "directed":
        require("basis" not in card, "owner direction is not a win")
        return
    require(all(o["state"] in ("tested", "excluded") for o in options.values()),
            "resolve every credible rival")
    tested = [o for o in options.values() if o["state"] == "tested"]
    require(len(tested) >= 2 and options[card["baseline"]] in tested, "test the baseline and a rival")
    require(options[choice].get("result") == "best", "choice must be among the leaders")
    leaders = sum(o["result"] == "best" for o in tested)
    if leaders > 1:
        require(card.get("basis") == "tiebreak" and identity(card["trial"]["tie"]) != "defer",
                "tie without a frozen tie-break")
    else:
        require(card.get("basis") == "difference", "expected a distinguishing result")


def validate(node, previous):
    card = node.get("evaluation")
    prior = previous.get("evaluation")
    if "evaluation" not in node:
        require(prior is None, "retain the evaluation")
        return
    fields(card, "stage effort direction surprise impact baseline challenge")
    require(card["stage"] in ("open", "frozen", "selected", "inconclusive", "directed"),
            "unknown strategy stage")
    require(card["effort"] in ("none", "medium", "high"), "unknown effort")
    require(card["surprise"] in ("low", "medium", "high"), "unknown surprise")
    if "review" in card:
        fields(card, "review")
    check_options(card)
    check_choice(card)
    if prior:
        require(prior["options"].keys() <= card["options"].keys(), "retain earlier rivals")
        for key, option in prior["options"].items():
            require(card["options"][key]["mechanism"] == option["mechanism"],
                    "use a new ID for a different mechanism")
    same_epoch = previous.get("epoch") == node["epoch"]
    if card == prior and same_epoch:
        return
    if prior and prior["surprise"] == "high" and card["surprise"] != "high":
        fields(card, "consent")
    if prior and same_epoch:
        require(prior["stage"] not in ("directed", "selected", "inconclusive"),
                "advance epoch to revisit a decision")
        require(card["direction"] == prior["direction"], "advance epoch for new direction")
        if prior["stage"] == "frozen":
            require(card["stage"] != "open", "advance epoch before reopening a freeze")
            require(protocol(prior) == protocol(card), "advance epoch for a different comparison")
            for key, option in prior["options"].items():
                excluded = option["state"] == "excluded"
                require(excluded == (card["options"][key]["state"] == "excluded"),
                        "advance epoch and refreeze changed eligibility")
    if not any(o["state"] == "tested" for o in card["options"].values()):
        return
    if card["stage"] == "directed":
        require(prior and all(prior.get(key) == card.get(key) for key in ("baseline", "trial", "options")),
                "owner direction may carry forward only unchanged grades and their original comparison")
    else:
        require(prior and same_epoch and prior["stage"] == "frozen" and protocol(prior) == protocol(card),
                "record the same freeze before grading")


def check_trial_ids(policy, history):
    """A new epoch cannot recycle a previously frozen trial, even via an open checkpoint."""
    for key, node in policy.get("investigations", {}).items():
        card = node.get("evaluation", {})
        if card.get("stage") != "frozen":
            continue
        for entry in reversed(history):
            earlier = entry["control"].get("investigations", {}).get(key)
            if not earlier:
                break
            old = earlier.get("evaluation", {})
            if old.get("stage") != "frozen":
                continue
            if earlier["epoch"] == node["epoch"]:
                break
            require(identity(old["trial"]["id"]) != identity(card["trial"]["id"]),
                    "use a new trial ID after reopening")


def waiting(key, nodes, op, mode, seen):
    """Only the named trial or initial discovery can proceed through an open choice."""
    if key in seen:
        return False
    seen.add(key)
    node = nodes[key]
    card = node.get("evaluation")
    if card and card["stage"] not in ("selected", "directed"):
        trial = card.get("trial", {})
        if card["stage"] == "frozen":
            if op not in trial.get("runs", {}).values() and op != trial.get("grade"):
                return True
        elif card["stage"] != "open" or mode not in ("discovery", "evaluation"):
            return True
    return any(waiting(source, nodes, op, mode, seen) for source in node["uses"])
