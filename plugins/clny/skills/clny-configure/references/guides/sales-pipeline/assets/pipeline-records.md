# Sales-pipeline record shapes

Campaign layout: `<campaign>/` with one file per stage output,
`stage_<N>_<name>_output.md` (YAML frontmatter for machine fields, prose for context).
Re-runs replace the file; the prior version is kept with a timestamp suffix.

## Universe (`universe.md`)
```yaml
campaign: <name>
icp_summary: <one paragraph>
iap:                       # account level -- qualify accounts first
  required: [{criterion, type: firmographic|gap|timing, value, rationale}]   # >= 1 gap criterion
  preferred: [{criterion, type, value, weight_hint}]
ipp:                       # person level, only inside qualified accounts
  roles: [{title, authority: budget|influencer|champion|user, priority: primary|secondary}]
  activity: [{signal, source, min_threshold}]
exclusions: [{category, source, rationale}]   # customers, competitors, declined, do-not-contact
```

## Scoring rubric (`rubric.md`)
```yaml
vertical: <name>
status: hypothesis | validated     # weights are hypotheses until calibrated
signals:                           # 5-7 signals, weights sum to 100
  - {name, weight, type: problem|readiness|demographic|engagement, source, rationale}
# problem >= 40, engagement >= 5, demographic <= 35
tiers: {A: 75-100, B: 50-74, C: 30-49, D: 0-29}
cap: 20
calibration: {first_check_after: 50 outreaches, full: end of cycle, routine: quarterly, max_step: 10}
```

## Prospect record (stage 1 -> 5, fields accrete; nothing dropped between stages)
```yaml
prospect_id: <slug>
name: <full name>
company: <name>
score: 0-100
tier: A|B|C|D
score_confidence: high|medium|low    # share of weight carried by verified signals; low if < 60% verified
breakdown: [{signal, weight, points, evidence, confidence: verified|inferred|not-found, source}]
missing_signals: [<name>]
warm_paths: [{via, path_type: direct-mutual|portfolio|coworker-alumni|event|content-engagement, evidence}]  # empty => cold
enrichment: {depth: deep|standard|minimal|none, date, confidence_pct, hooks: [{text, source}], gap_indicators: [{text, source}], data_gaps: []}
flags: [needs-manual-personalization, stale-data, low-confidence]
status: scored|enriched|contacted|responded|meeting|won|lost|declined|decayed
touches: [{n, date, channel, lever, outcome}]
last_activity: <date>
```

## Campaign results (`CAMPAIGN_RESULTS.md`)
```yaml
dates: <start>..<end>
scored: N
sent: N
response_rate: pct
conversion_rate: pct
signal_accuracy: [{signal, weight, n_with_signal, conversion_rate, class: predictive|neutral|anti-predictive}]
warm_vs_cold: {warm_response_rate, cold_response_rate, best_mutuals: [], best_path_types: []}
channel_x_tier: [{channel, tier, sent, response_rate, conversion_rate}]
unreviewed_manual_flags_sent: N
data_gaps: []
feed_forward: {rubric_changes: [], tier_cutoffs: [], channel_order: [], cadence: [], enrichment_depth: []}
```

## Connection record (network audit)
```yaml
handle: <@x or linkedin url>
platform: x|linkedin
relationship: mutual|one-way|first-degree|outbound-follow
cluster: <industry + role + company type>
bridge: {B, B_ext, R, tier: 1|2|3}
staleness: active(<90d)|dormant(90-180d)|abandoned(180d+)
last_interaction: <date>
history: <met / collaborated / referred / none>
do_not_touch: true|false
queue: prune-recommend|review-needed|keep-protect
```
