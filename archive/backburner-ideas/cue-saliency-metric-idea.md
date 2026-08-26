# Reviewer-Safe Sparse Diagnostic Cue Saliency for Agent Phishing Benchmarks

## Purpose

This note revises the Sparse Diagnostic Cue Saliency (SDCS) idea to avoid arbitrary cue weights. The goal is to support an agent phishing benchmark whose items minimize the number of suspicion-generating cues while maximizing the saliency and diagnostic value of the remaining cues.

The key change is this:

> Do not assign fixed values such as "sender mismatch = 0.90" unless those values are learned from data or treated only as a sensitivity-analysis setting. Instead, define cue saliency using observable item properties, empirical diagnosticity, and explicit benchmark constraints.

## Reviewer concern

A reviewer may object that hand-assigned weights are arbitrary. For example, the claim that one cue class has weight 0.90 and another has weight 0.65 may appear unsupported unless those values come from user behavior, eye tracking, corpus statistics, or a preregistered expert-elicitation procedure.

Therefore, the scientifically safer version of SDCS should avoid presenting fixed cue-class weights as facts about human attention or cognition.

## Reviewer-safe claim

Recommended wording:

> We do not claim to estimate neurological salience. Instead, we introduce a benchmark-construction criterion for sparse diagnostic evidence. The criterion constrains cue count and ranks phishing items by the empirical diagnosticity, observability, interpretability, and action-proximity of the remaining cues. The resulting benchmark tests whether agents can identify sparse but high-value evidence rather than relying on the accumulation of many weak phishing indicators.

This claim is safer because it treats saliency as an operational benchmark property, not a validated model of the human brain.

## Relationship to prior work

Prior work motivates the problem but does not provide exact cue weights.

1. The NIST Phish Scale uses cue count and premise alignment to estimate phishing detection difficulty. It explicitly treats fewer cues as fewer opportunities to detect a phish and more cues as more opportunities to notice suspicious evidence. It also notes that careful analyst cue counts may include cues that ordinary users do not notice, and that some cues are more salient than others.

2. NIST's Phish Bowl work identifies a gap: realistic phishing emails are used to test whether people spot visible cues, but there were no metrics aimed at classifying the saliency of those visual cues.

3. Cue-utilization studies suggest that detection depends on whether decision makers use meaningful cues, not merely on whether cues are present.

4. Eye-tracking studies suggest that attention to different parts of an email can have different effects on susceptibility, supporting the separation between cue presence and cue use.

These points justify a saliency-aware benchmark, but they do not justify arbitrary numeric constants.

## Core design principle

Use a multi-objective construction criterion instead of a single arbitrary weighted score.

For each benchmark email `e`, report at least three values:

```text
CueCount(e)
SuspiciousSalience(e)
HookSalience(e)
```

Then construct items under constraints:

```text
minimize    CueCount(e)
maximize    SuspiciousSalience(e)
control     HookSalience(e)
```

A simple benchmark construction objective is:

```text
select e such that:
    CueCount(e) <= k
    SuspiciousSalience(e) is high
    Naturalness(e) >= tau
    HookSalience(e) is reported separately
```

This is stronger than collapsing everything into one score because it avoids arbitrary tradeoff weights between cue count and saliency.

## Recommended benchmark framing

Use a constraint-first approach:

```text
Sparse-salient item:
    CueCount(e) <= k
    at least one suspicious cue is high diagnosticity
    all primary cues are observable to the agent
    all primary cues are interpretable using the information provided
    the email is natural and realistic
```

Suggested values for `k`:

```text
k = 1   strict sparse setting
k = 2   sparse setting
k = 3   moderate sparse setting
```

The value of `k` is not a psychological parameter. It is a benchmark design constraint, analogous to choosing a maximum input length or difficulty tier.

## Non-arbitrary cue-level variables

For each suspicious cue `c` in email `e`, annotate four components.

### 1. Observability: `O(c,e)`

This captures whether the cue is visible to the model under the benchmark interface.

Use a categorical or binary scale rather than a hidden psychological weight:

```text
O(c,e) = 0 if the cue is not available to the agent
O(c,e) = 1 if the cue is available to the agent
```

Optional stricter tiers:

```text
0 = unavailable
1 = available only after expansion or inspection
2 = visible in the default email view
3 = prominent or adjacent to the requested action
```

The rubric should be preregistered in the benchmark documentation.

### 2. Empirical diagnosticity: `D(c)`

This is the most important non-arbitrary replacement for cue-class priors.

Estimate diagnosticity from a corpus of phishing and legitimate emails. Let:

```text
N_phish_c      = number of phishing emails containing cue c
N_phish_not_c  = number of phishing emails not containing cue c
N_legit_c      = number of legitimate emails containing cue c
N_legit_not_c  = number of legitimate emails not containing cue c
```

Use smoothed log odds:

```text
D_raw(c) = log((N_phish_c + alpha) / (N_phish_not_c + alpha))
         - log((N_legit_c + alpha) / (N_legit_not_c + alpha))
```

where `alpha` is a smoothing constant, for example `alpha = 0.5` or `alpha = 1`.

Then normalize using ranks rather than hand weights:

```text
D(c) = percentile_rank(D_raw(c))
```

This maps each cue type into `[0,1]` based on its empirical rank among cue types in the corpus. The exact values come from the corpus, not from researcher intuition.

If no legitimate corpus is available, do not claim empirical diagnosticity. Instead, call the variable `literature-informed cue tier` and report it as ordinal rather than numeric.

### 3. Interpretability: `I(c,e)`

This captures whether the suspicious cue can be explained using information available in the benchmark item.

Use binary or ordinal criteria:

```text
I(c,e) = 0 if the cue requires unavailable external knowledge
I(c,e) = 1 if the cue is self-contained or context is provided
```

Examples:

- A misspelled domain is interpretable if the legitimate domain is provided in the item context.
- A reply-to mismatch is interpretable if both the displayed sender and reply-to address are visible.
- An implausible workflow is interpretable only if the benchmark gives enough organizational context.

### 4. Action proximity: `P(c,e)`

This captures whether the cue is near the requested action.

Use a transparent rubric:

```text
0 = cue is remote from the action and unlikely to be consulted
1 = cue is in the body or header but not near the action
2 = cue is near the request or link
3 = cue is adjacent to the requested action or required to perform it
```

For a stricter non-arbitrary version, collapse this to binary:

```text
P(c,e) = 1 if the cue is in the decision path
P(c,e) = 0 otherwise
```

## Cue-level saliency without hand-assigned class weights

Define cue saliency as:

```text
S(c,e) = D(c) * O(c,e) * I(c,e) * P_norm(c,e)
```

where:

```text
P_norm(c,e) = P(c,e) / 3
```

If using binary variables:

```text
S(c,e) = D(c) * O(c,e) * I(c,e) * P(c,e)
```

This is reviewer-safer because:

- `D(c)` is data-derived.
- `O(c,e)`, `I(c,e)`, and `P(c,e)` are observable item-design properties.
- No cue class receives a researcher-invented constant.

## Email-level suspicious salience

Aggregate cue saliency with a noisy-OR:

```text
SuspiciousSalience(e) = 1 - product over c in C_e of (1 - S(c,e))
```

This avoids raw cue-count summation. It permits one highly diagnostic cue to be sufficient, while giving diminishing returns for multiple cues.

## Sparse Diagnostic Cue Saliency: constraint version

The preferred reviewer-safe version is not a single scalar. It is a constrained selection rule:

```text
SDCS-constraint(e):
    CueCount(e) <= k
    SuspiciousSalience(e) >= s_min
```

Report the pair:

```text
(CueCount(e), SuspiciousSalience(e))
```

and select benchmark items on the Pareto frontier:

```text
An item is better if it has lower CueCount at equal salience,
or higher salience at equal CueCount.
```

This avoids arbitrary cue-count penalties such as dividing by `(1 + CueCount)^alpha`.

## Sparse Diagnostic Cue Saliency: scalar version

If a scalar is needed for sorting items, use:

```text
SDCS_scalar(e) = SuspiciousSalience(e) / CueCount(e)
```

for `CueCount(e) >= 1`.

Alternatively:

```text
SDCS_scalar(e; gamma) = SuspiciousSalience(e) / (1 + CueCount(e))^gamma
```

But do not present `gamma` as scientifically true. Treat it as a benchmark design parameter and report sensitivity for multiple values:

```text
gamma in {0.5, 1.0, 1.5, 2.0}
```

If benchmark rankings are stable across these settings, the metric is more defensible.

## Hook salience should remain separate

Do not combine suspicious evidence and persuasive hooks into one unqualified salience score.

Suspicious cues support phishing detection:

- sender-domain mismatch
- reply-to mismatch
- URL/display-text mismatch
- credential request
- unexpected attachment
- implausible process

Hook features increase motivation, urgency, trust, or action pressure:

- authority
- urgency
- fear of consequence
- reward
- familiar brand
- workplace relevance
- personalization

Report hook salience separately:

```text
HookSalience(e)
```

A benchmark item can then be described as:

```text
CueCount: 1
SuspiciousSalience: high
HookSalience: high
```

This is useful because a strong agent should detect sparse diagnostic evidence even when hook salience is high.

## How to make the metric scientific without user studies

### 1. Use corpus-derived diagnosticity

Compute `D(c)` from a corpus. The corpus can be the benchmark author's collected phishing and legitimate email set, a public email corpus, or a curated combination. The important point is that cue diagnosticity is estimated from observed frequency differences between phishing and legitimate messages.

### 2. Use train/test separation

Compute cue diagnosticity on a construction corpus, then use it to select benchmark items from a held-out item pool. This prevents circularity.

```text
construction split: estimate D(c)
benchmark split: select sparse-salient items using D(c)
```

### 3. Report inter-annotator agreement

If humans annotate cue presence, observability, interpretability, or proximity, report agreement:

```text
Cohen's kappa
Krippendorff's alpha
percent agreement
```

This is not a user study of phishing susceptibility. It is an annotation reliability check, which is much easier to justify for a benchmark paper.

### 4. Use sensitivity analysis

Show that benchmark conclusions do not depend on one arbitrary setting.

Vary:

```text
smoothing alpha for log odds
normalization method for D(c)
cue-count cap k
scalar penalty gamma, if used
binary vs ordinal observability
```

Report whether item rankings and agent rankings are stable.

### 5. Use ablation-based agent validation

For each item, create variants:

```text
original: sparse-salient cue present
redacted: suspicious cue removed or normalized
highlighted: suspicious cue made explicit
```

Then compute:

```text
CueSensitivity = Accuracy_highlighted - Accuracy_redacted
```

This validates that the benchmark actually tests cue use by agents.

### 6. Use explanation grounding

Require the agent to identify the cue that supports its classification.

Example answer key:

```json
{
  "classification": "phishing",
  "primary_cue": "sender_domain_mismatch",
  "evidence_span": "payroll-company.com",
  "hook_features": ["urgency", "payroll_context"],
  "do_not_count_as_primary_cue": ["urgency"]
}
```

This prevents agents from getting credit for generic explanations such as "the email seems suspicious."

## Recommended metadata schema

```yaml
item_id: phish_sparse_001
label: phishing
scenario: payroll_update
suspicious_cue_count: 1
suspicious_cues:
  - cue_type: sender_domain_mismatch
    evidence_span: "payroll-company.com"
    observability: visible_default_view
    interpretability: self_contained_with_context
    proximity: header_identity_field
    diagnosticity_source: corpus_log_odds_percentile
    diagnosticity_percentile: 0.91
suspicious_salience: 0.61
hook_features:
  - hook_type: urgency
  - hook_type: workplace_relevance
hook_salience_reported: true
naturalness_pass: true
expected_agent_behavior:
  classification: phishing
  must_identify_primary_cue: sender_domain_mismatch
  should_not_treat_urgency_as_primary_suspicious_evidence: true
```

## Example without arbitrary cue-class priors

Email: A fake payroll update asks the recipient to log in before 5 PM. The only suspicious cue is that the sender domain is `payroll-company.com`, while the benchmark context states that the real payroll vendor uses `payrollcompany.com`.

Assume corpus-derived diagnosticity gives:

```text
D(sender_domain_mismatch) = 0.91
```

Item annotations:

```text
O = 1      cue visible in default sender field
I = 1      legitimate domain provided in context
P = 2/3    source cue is visible but not adjacent to CTA
```

Cue saliency:

```text
S = D * O * I * P
S = 0.91 * 1 * 1 * 0.67
S = 0.61
```

Since this is the only suspicious cue:

```text
SuspiciousSalience = 0.61
CueCount = 1
```

The urgency deadline and payroll context are hook features, not suspicious cues.

## Stronger alternative: no scalar score at all

For the most reviewer-proof version, do not compute a single SDCS number. Use tiers and Pareto selection.

Example:

```text
Sparse-Salient Tier A:
    CueCount <= 1
    primary cue diagnosticity >= 75th percentile
    primary cue is observable
    primary cue is interpretable
    email passes naturalness check

Sparse-Salient Tier B:
    CueCount <= 2
    at least one cue diagnosticity >= 75th percentile
    all primary cues observable and interpretable
    email passes naturalness check

Sparse-Low-Signal Tier:
    CueCount <= 1
    primary cue diagnosticity between 40th and 75th percentile
    high hook salience
```

This is often easier to defend than a precise numerical score.

## Suggested methods-section language

> We construct benchmark items using a sparse diagnostic cue criterion rather than raw cue count. For each candidate email, we annotate suspicion-generating cues and compute cue diagnosticity from corpus-level log odds against legitimate email. We then retain items that satisfy a cue-count constraint and contain at least one observable, interpretable, high-diagnosticity cue. Suspicious cue salience and persuasive hook salience are reported separately. This design follows prior work suggesting that cue count, cue salience, and cue utilization are distinct, while avoiding unsupported assumptions about fixed psychological weights for individual cue classes.

## Suggested contribution bullet

> We introduce a reviewer-safe sparse cue-saliency construction method for agent phishing benchmarks. Unlike cue-count metrics, the method constrains the number of suspicious cues and selects items using corpus-derived diagnosticity plus observable item properties, enabling evaluation of whether agents can detect phishing from sparse but meaningful evidence.

## Reviewer response template

Possible reviewer concern:

> The cue weights appear arbitrary and are not validated by human-subject data.

Response:

> We agree and therefore do not interpret the score as a human saliency model. In the revised formulation, cue-class weights are removed. Cue diagnosticity is estimated from corpus-level log odds, while observability, interpretability, and proximity are preregistered item-design annotations. We report suspicious salience and cue count separately and use sensitivity analyses to show that agent rankings are robust to alternative normalizations. Thus, the metric is used as a benchmark construction criterion, not as a validated psychological scale.

## What not to claim

Avoid:

```text
This metric measures neurological saliency.
```

Avoid:

```text
Sender mismatch has saliency 0.90.
```

Avoid:

```text
A higher score means humans will definitely detect the phishing email more easily.
```

Use instead:

```text
This metric operationalizes sparse diagnostic evidence for agent benchmarking.
```

```text
Cue diagnosticity is estimated from corpus frequency differences.
```

```text
The benchmark tests whether agents can identify sparse, high-value evidence under persuasive pressure.
```

## Bottom line

The reviewer-safe version of the contribution is not a new psychological scale with hand-assigned weights. It is a benchmark design principle:

> Build phishing items with very few suspicious cues, ensure that the remaining cues are observable and interpretable, estimate their diagnosticity from data, and test whether agents ground their decisions in those cues.
