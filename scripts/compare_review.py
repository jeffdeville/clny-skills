#!/usr/bin/env python3
"""Detect contradictions in local PR observations before supervised handoff.

The two files contain claims. The supervisor must verify their source independently.
"""

import json
import re
import sys


COMPARISON = {
    'repository', 'number', 'target', 'base', 'head',
    'diff_sha256', 'criteria_sha256',
}
IDENTITY = {'provider', 'client', 'model', 'authenticated'}
LIVE = {'before', 'after', 'authors', 'authors_complete'}
REVIEW = {
    'reviewed', 'reviewer', 'independent', 'complete', 'verdict',
    'unresolved', 'brood',
}
CHANGES = (
    ('repository', 'repository_changed'), ('number', 'number_changed'),
    ('target', 'target_changed'), ('base', 'base_changed'),
    ('head', 'head_changed'), ('diff_sha256', 'diff_changed'),
    ('criteria_sha256', 'criteria_changed'),
)


def require(condition):
    if not condition:
        raise ValueError('invalid observation')


def exact_object(value, keys):
    require(type(value) is dict and value.keys() == keys)


def nonblank(value):
    return type(value) is str and bool(value.strip())


def boolean(value):
    require(type(value) is bool)


def integer(value, minimum):
    require(type(value) is int and value >= minimum)


def digest(value, length):
    require(type(value) is str)
    require(re.fullmatch('[0-9a-f]{' + str(length) + '}', value) is not None)
    require(value != '0' * length)


def comparison(value):
    exact_object(value, COMPARISON)
    require(type(value['repository']) is str)
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',
                         value['repository']) is not None)
    require(all(part not in ('.', '..')
                for part in value['repository'].split('/')))
    integer(value['number'], 1)
    require(nonblank(value['target']))
    for key in ('base', 'head'):
        digest(value[key], 40)
    require(value['base'] != value['head'])
    for key in ('diff_sha256', 'criteria_sha256'):
        digest(value[key], 64)


def identity(value):
    exact_object(value, IDENTITY)
    for key in ('provider', 'client', 'model'):
        require(value[key] is None or nonblank(value[key]))
    boolean(value['authenticated'])


def validate(live, review):
    exact_object(live, LIVE)
    comparison(live['before'])
    comparison(live['after'])
    require(type(live['authors']) is list)
    for author in live['authors']:
        identity(author)
    boolean(live['authors_complete'])
    exact_object(review, REVIEW)
    comparison(review['reviewed'])
    identity(review['reviewer'])
    for key in ('independent', 'complete', 'brood'):
        boolean(review[key])
    require(type(review['verdict']) is str)
    require(review['verdict'] in ('pass', 'changes_requested', 'incomplete'))
    integer(review['unresolved'], 0)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_float(_value):
    # Neither schema has any floating-point fields, including overflow values.
    raise ValueError('invalid observation')


def load(path):
    with open(path, 'r', encoding='utf-8') as stream:
        return json.load(stream, object_pairs_hook=unique_object,
                         parse_constant=reject_float, parse_float=reject_float)


def known(person):
    supported = {
        ('OpenAI', 'Codex'): ('gpt-', 'codex-'),
        ('Anthropic', 'Claude Code'): ('claude-',),
        ('Google', 'Antigravity'): ('gemini-',),
    }
    prefixes = supported.get((person['provider'], person['client']), ())
    model = person['model']
    return model is not None and any(
        model.startswith(prefix) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._:-]*', model[len(prefix):])
        for prefix in prefixes
    )


def compare(live, review):
    reasons = []

    def add(condition, code):
        if condition and code not in reasons:
            reasons.append(code)

    before, after, reviewed = live['before'], live['after'], review['reviewed']
    add(before != after, 'live_changed')
    for field, code in CHANGES:
        add(before[field] != reviewed[field] or after[field] != reviewed[field],
            code)
    authors, reviewer = live['authors'], review['reviewer']
    add(not authors or not live['authors_complete'], 'authors_incomplete')
    add(any(not known(author) for author in authors), 'author_unknown')
    add(not known(reviewer), 'reviewer_unknown')
    add(any(not person['authenticated'] for person in authors + [reviewer]),
        'unauthenticated')
    add(reviewer['provider'] is not None and any(
        author['provider'] == reviewer['provider'] for author in authors
    ), 'same_provider')
    add(not review['independent'], 'not_independent')
    add(not review['brood'], 'not_brood')
    add(not review['complete'] or review['verdict'] == 'incomplete',
        'review_incomplete')
    add(review['verdict'] == 'changes_requested', 'changes_requested')
    add(review['unresolved'] != 0, 'unresolved_findings')
    return reasons


def main():
    try:
        require(len(sys.argv) == 3)
        live, review = load(sys.argv[1]), load(sys.argv[2])
        validate(live, review)
    except (OSError, ValueError, RecursionError):
        sys.stderr.write('{"error":"invalid observation"}\n')
        return 2
    reasons = compare(live, review)
    state = 'blocked' if reasons else 'independent_confirmation_required'
    sys.stdout.write(json.dumps({'state': state, 'reasons': reasons}) + '\n')
    return 1 if reasons else 0


if __name__ == '__main__':
    sys.exit(main())
