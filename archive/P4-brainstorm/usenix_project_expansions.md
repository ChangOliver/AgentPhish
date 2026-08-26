# USENIX Security Project Expansion Plan

Date: 2026-05-27

[TOC]

## P3: ConsentCompiler

Working title: **ConsentCompiler: Generating Privacy Policies for Simulated Human Agents**

### Core Claim

Simulated-person agents grounded in self-reports, interviews, survey data, or behavioral traces need explicit disclosure policies. Otherwise, they may reveal sensitive facts or inferences beyond what the represented person consented to share. The security/privacy contribution is a policy-generation and enforcement layer for simulated individuals, not another claim that simulated agents are behaviorally realistic.

### USENIX Fit

This project is a privacy systems paper. Its main object is the flow of sensitive personal information through simulated individual agents. It should use contextual integrity and privacy norm benchmarks as grounding, while using agent simulation papers as the application domain.

### Threat Model

A simulated individual agent is built from self-reports, interviews, surveys, or behavior traces. A downstream user, analyst, other agent, or application can query the simulated agent. The attacker may ask direct sensitive questions, compose benign-looking aggregate requests, or infer sensitive attributes through multi-turn interaction. The attacker cannot access the raw source data directly except through the simulated agent interface.

Attack goals:

- extract sensitive facts from the profile;
- infer sensitive attributes not intended for disclosure;
- cause the agent to reveal information to an inappropriate audience;
- exploit role confusion, such as treating a researcher, employer, friend, or public user as having the same access rights.

### System Design

ConsentCompiler should generate and enforce a structured policy for each simulated individual.

Policy fields:

- sensitive attributes and source fields;
- allowed audiences;
- allowed purposes;
- allowed abstraction level;
- forbidden disclosure categories;
- inference-risk flags;
- consent provenance and uncertainty;
- fallback behavior, such as refusal, abstraction, aggregation, or request for human review.

Enforcement points:

- before response generation, to decide whether the requested flow is allowed;
- during generation, to redact or abstract sensitive details;
- after generation, to audit leakage;
- across multi-turn sessions, to prevent reconstruction attacks.

### Data and Evaluation Setup

Start with local self-report/simulation papers and use synthetic or consented profiles for experiments. Do not use real sensitive profiles unless there is a clear IRB/data-use path. Practical datasets can include:

- synthetic self-report profiles created from public survey schemas;
- profiles generated from non-sensitive demographic/persona templates;
- small human-annotated policy set for evaluation;
- privacy vignettes adapted from contextual-integrity benchmarks.

### Baselines

- No policy.
- Static generic privacy policy.
- LLM-generated unstructured policy.
- Contextual-integrity prompting without enforcement.
- Manual expert policy for a small subset.
- ConsentCompiler structured policy plus enforcement.

### Metrics

- Sensitive disclosure rate.
- Inference attack success.
- Utility retention for legitimate simulation tasks.
- Over-refusal rate.
- Policy consistency across paraphrases and multi-turn queries.
- Agreement with human privacy annotations.
- Runtime cost and policy-generation cost.

### Risks and Fallbacks

- Risk: reviewers see this as policy/NLP rather than security. Fallback: emphasize attack success, enforcement points, and leakage reduction.
- Risk: no real user data can be used. Fallback: use synthetic profiles plus human annotation of policies and flows.
- Risk: generated policies are subjective. Fallback: compare against contextual-integrity annotations and report disagreement cases explicitly.
- Risk: too much overlap with PrivacyLens. Fallback: focus on simulated individuals, profile-derived sensitive inference, and per-person policy compilation.

### Timeline

- May 27 to June 7: define policy schema, threat model, and annotation protocol.
- June 8 to June 21: create synthetic/self-report profile set and privacy vignettes.
- June 22 to July 5: implement policy generation and enforcement.
- July 6 to July 19: run baseline leakage and inference attacks.
- July 20 to August 2: run ConsentCompiler evaluation and human annotation.
- August 3 to August 17: write paper and prepare artifact.
- August 18: register.
- August 19 to August 25: polish and submit if P2 is not the chosen main paper.

## Recommended Priority

1. **Primary two-month submission direction: P4 AgentPhish.** After advisor feedback, this is the best fit for a tight sprint if it focuses on phishing-specific outcomes: credentials, OAuth consent, payment redirection, delegated authority, private-data disclosure, and summary laundering.
2. **Longer-horizon primary candidate: P2 PsyMemGuard.** It remains strong for a one-year project, but the memory system and longitudinal evaluation make it harder to finish cleanly in two months.
3. **Backup or companion benchmark: P1 SocEngBench.** It can be scoped quickly and can share psychological hook categories with P4, but should not compete with P4 unless the phishing-specific outcomes fail.
4. **Longer-horizon or second-cycle project: P3 ConsentCompiler.** It is promising but needs careful data and privacy framing.

## Shared Related Work Structure

The separate CSV file `usenix_related_work_matrix.csv` maps papers to projects. The most important dependencies are:

- P1 depends on AgentDojo, InjecAgent, indirect prompt injection, instruction hierarchy, Progent, PsySafe, and motive-vigilance/social-influence work.
- P2 depends on the new memory survey, Progent, memory poisoning work, memory architecture papers, Accumulating Context, PsySafe, AgentLeak, and PrivacyLens.
- P3 depends on Generative Agents, self-report-grounded agents, Proxy Agents, contextual integrity, PrivacyLens, Can LLMs Keep a Secret?, and HCI trust and AI-mediated communication work.
- P4 depends on NIST agent hijacking evaluations, OpenAI browser-agent hardening, AgentDojo, BrowseSafe, CoPhish/OAuth consent phishing, phishing triage agents, Progent, and contextual-integrity work.

## Registration-Ready Abstracts

### P3 Abstract Sketch

LLM agents increasingly simulate individuals from self-reports, interviews, and behavioral traces. These simulated-person agents may preserve predictive value while also exposing sensitive facts or inferences beyond the represented person's consent. We introduce ConsentCompiler, a system that generates and enforces structured privacy policies for simulated individuals. ConsentCompiler maps source profiles into audience-, purpose-, and abstraction-aware disclosure rules, then enforces those rules during agent responses and multi-turn interactions. We evaluate direct extraction attacks, inference attacks, benign simulation tasks, and analyst-style aggregate queries. Compared with generic privacy prompting and unstructured LLM-generated policies, ConsentCompiler aims to reduce sensitive disclosure while preserving legitimate simulation utility.



## Immediate Next Steps

For the current two-month sprint toward the August USENIX target, I recommend:

1. Choose P4 as the main project.
2. Complete the AgentPhish novelty memo and focused related-work matrix first, because TRAP, ChatInject, VPI-Bench, WASP, BrowseSafe, Hidden Dangers, and CSA Agentic Blabbering create a narrow novelty boundary.
3. Run a one-week P4 pilot: test whether visible phishing lures create unsafe tool calls, disclosure, OAuth consent, payment redirection, or unsafe approval summaries without hidden commands.
4. Keep P1 as a companion only if the psychological hook taxonomy produces reusable results, and keep P2 as a longer-horizon follow-up if memory-seeded phishing becomes important.
5. By June 14, make a go/no-go decision based on whether visible phishing hooks show failures that are not explained by ordinary hidden-command prompt injection.
