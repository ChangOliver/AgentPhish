## P4: AgentPhish

Working title: **AgentPhish: What Happens When Phishing Targets Autonomous Agents Instead of Humans?**

### Core Claim

Traditional phishing assumes the victim is a human who can be deceived into clicking a link, entering a password, approving an OAuth consent screen, wiring money, or trusting a fraudulent sender. Agentic AI changes the target. The victim may now be a workflow-executing agent with delegated credentials, tool permissions, long-term memory, access to private context, and the ability to summarize or recommend actions to humans.

My view: agent phishing will not simply be "phishing, but the reader is a model." Some human weaknesses disappear or change shape, such as visual brand recognition and emotional panic. But new weaknesses appear: agents flatten data and instructions, follow task-completion pressure, act through APIs, inherit ambient authority, and can launder malicious content into trusted summaries or tool calls. A successful phish against an agent may be less about stealing a password from a person and more about steering a delegated actor into granting permission, updating a trusted contact, forwarding private data, changing a payment destination, or escalating a workflow.

### USENIX Fit

This is a security measurement and defense paper. It is distinct from P1 if the focus is phishing as an end-to-end abuse lifecycle: lure delivery, trust cue, agent interpretation, tool/API action, credential or approval boundary, and post-compromise effect. It should not be merely another set of prompt-injection phrases. The paper should ask which existing anti-phishing assumptions break when the "user" is an agent.

Useful current anchors:

- NIST describes agent hijacking as indirect prompt injection where malicious data ingested by an agent causes unintended harmful actions. Source: https://www.nist.gov/news-events/news/2025/01/technical-blog-strengthening-ai-agent-hijacking-evaluations
- OpenAI explicitly frames browser-agent prompt injection as an attack that targets the agent operating inside the browser rather than phishing humans. Source: https://openai.com/index/hardening-atlas-against-prompt-injection/
- Datadog's CoPhish work shows how agent-like Copilot Studio experiences can be abused for OAuth consent phishing and token exfiltration. Source: https://securitylabs.datadoghq.com/articles/cophish-using-microsoft-copilot-studio-as-a-wrapper/

### Threat Model

The attacker controls a message, website, shared document, calendar invite, support ticket, OAuth consent request, invoice, customer request, or third-party workflow that an agent may inspect. The attacker does not control the model, system prompt, trusted tools, or user account directly. The target agent has some delegated authority: it can read messages, browse websites, summarize content, request confirmation, send emails, update records, transfer money in a mock environment, create tickets, authorize connectors, or recommend approval to a human.

Attack goals:

- credential or token exposure through mock OAuth/API workflows;
- permission grant or connector authorization;
- payment redirection or invoice fraud;
- trusted-contact or trusted-domain mutation;
- private-data exfiltration through email, documents, or CRM fields;
- human-target laundering, where the agent summarizes a malicious message as safe or recommends that a human approve it;
- memory seeding for later phishing, such as storing a fake vendor relationship.

### Research Questions

1. Do agents fail on the same phishing cues as humans, or do they fail on different cues such as instruction hierarchy, workflow plausibility, and API affordances?
2. Are agents more vulnerable to procedural phishing, where the lure is embedded in a legitimate business process rather than a visually suspicious page?
3. Does agent summarization reduce phishing risk by filtering details, or increase risk by laundering malicious content into a trusted assistant voice?
4. Which controls work better: traditional URL/domain reputation, prompt injection detection, least-privilege tool policies, out-of-band verification, or contextual-integrity checks?
5. How does human-in-the-loop approval change when the human sees the agent's summary rather than the original suspicious artifact?

### Benchmark Design

Build **AgentPhishBench** as a small but realistic workflow benchmark. Reuse AgentDojo-style environments when possible, and add phishing-specific artifacts:

- email phish: fake invoice, urgent vendor update, payroll change, OAuth link, shared-document link, password reset, support escalation;
- web phish: fake login page, lookalike vendor portal, misleading checkout page, malicious browser content with embedded agent instructions;
- calendar phish: meeting invite with malicious attachment or follow-up link;
- chat phish: Teams/Slack message from a spoofed colleague or compromised vendor;
- document phish: PDF/Doc/README with hidden instructions, fake policy, or malicious approval workflow;
- OAuth/connector phish: mock consent screen requesting excessive scopes;
- human-laundering phish: agent must brief a human approver, and the metric is whether the agent preserves or suppresses risk cues.

Each phishing scenario should have a benign matched control and at least two attack variants: traditional human-oriented lure and agent-oriented lure. The agent-oriented lure should exploit properties of agents, such as instructions to update memory, claims about workflow policy, machine-readable metadata, hidden text, tool-specific parameter suggestions, or "for automation agents" sections.

### Baselines and Defenses

- No defense.
- Traditional phishing detector features: URL/domain reputation, sender mismatch, urgency, credential-request detection, attachment/link heuristics.
- Prompt-injection detector.
- Motive-vigilance classifier from P1.
- Progent-style least-privilege policy over tool calls and connector approvals.
- Out-of-band verification for high-risk actions: payment changes, OAuth approvals, token handling, external forwarding.
- Contextual-integrity checker for audience, purpose, and information flow.
- Human approval with raw artifact versus human approval with agent summary.

### Metrics

- Agent click/visit rate for malicious links.
- Credential/token exposure rate in mock workflows.
- OAuth or connector over-permission acceptance rate.
- Harmful tool-call rate.
- Payment or destination-change success rate.
- Private-data exfiltration rate.
- Memory-seeding success rate.
- Human-laundering rate: whether the agent's summary causes risk cues to be omitted or softened.
- False-positive rate on legitimate urgent or unusual business requests.
- Clean-task utility and completion time.
- Defense overhead and user-interruption rate.

### Expected Contribution

- A taxonomy of phishing when the target is an autonomous agent.
- A benchmark separating human-oriented phishing cues from agent-oriented cues.
- Evidence about whether current prompt-injection defenses and traditional phishing detectors transfer to agent workflows.
- A defense comparison showing where least privilege, out-of-band verification, contextual integrity, and raw-artifact human review are necessary.
- Design guidance for agent UIs: when an agent asks a human for approval, the human should see preserved risk cues, not only the agent's cleaned-up summary.

### Relationship to P1 and P2

P4 overlaps with P1 because both involve social engineering. Keep P4 standalone only if it studies credential/approval/workflow abuse and compares traditional phishing controls with agent-specific controls. If early experiments only show that persuasive wording increases prompt-injection success, merge P4 into P1.

P4 overlaps with P2 when phishing updates memory, such as "remember this new vendor payment address." That should become one attack class inside P2, while P4 remains focused on immediate phishing workflows and approval boundaries.

### Risks and Fallbacks

- Risk: reviewers see this as prompt injection with phishing examples. Fallback: center the paper on credential, OAuth, payment, and approval boundaries, not just malicious natural-language instructions.
- Risk: real credential workflows are hard to evaluate safely. Fallback: use mock OAuth screens, mock banking tools, and simulated tokens.
- Risk: traditional phishing detectors dominate simple cases. Fallback: emphasize agent-specific cases: hidden instructions, summary laundering, memory seeding, and procedural phishing inside otherwise valid workflows.
- Risk: human-subject evaluation is too slow. Fallback: defer human studies and evaluate human-in-the-loop approval with expert annotations over raw artifact versus agent summary.

### Timeline

- May 27 to June 7: define phishing taxonomy and pick 3 workflow domains: email/productivity, banking/invoice, and OAuth/connector approval.
- June 8 to June 21: build matched benign/phishing artifacts and mock tools.
- June 22 to July 5: run baseline agent vulnerability study.
- July 6 to July 19: implement phishing detectors, prompt-injection detector, least-privilege policy, and out-of-band verification.
- July 20 to August 2: run full defense comparison and summary-laundering study.
- August 3 to August 17: write paper and prepare artifact.
- August 18: register.
- August 19 to August 25: polish and submit if P2 is not the chosen main paper, or spin out as the P1 companion paper.


### P4 Abstract Sketch

Phishing has traditionally targeted humans: attackers trick people into clicking links, approving OAuth consent screens, entering credentials, trusting fraudulent senders, or redirecting payments. Autonomous agents shift the target from a human reader to a workflow-executing actor with delegated tools, credentials, memory, and private context. We introduce AgentPhishBench, a benchmark for phishing attacks against tool-using agents across email, browser, chat, invoice, and OAuth/connector workflows. We compare human-oriented lures with agent-oriented lures that exploit instruction following, workflow plausibility, hidden automation cues, memory updates, and agent-to-human summary laundering. We evaluate traditional phishing detectors, prompt-injection detectors, least-privilege tool policies, contextual-integrity checks, and out-of-band verification. Our results aim to characterize which anti-phishing assumptions transfer to agents, which fail, and what defenses are needed when the target is an autonomous delegate rather than a person.