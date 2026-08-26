# AgentPhish Novelty Memo

Date: 2026-05-28

## Bottom Line

AgentPhish is viable, but the claim must be narrow. The field already has persuasive and visual prompt-injection work against agents, especially TRAP, ChatInject, VPI-Bench, WASP, BrowseSafe, Hidden Dangers of Browsing AI Agents, and CSA Agentic Blabbering. The safe novelty claim is not "nobody has studied psychological attacks on agents." The safer claim is: **existing work mostly studies prompt injection, task redirection, or hidden/explicit malicious instructions; AgentPhish studies phishing-style visible psychological and visual hooks against agents, with phishing-specific security outcomes and agent-to-human summary laundering.**

## Claim to Use

AgentPhish is the first systematic benchmark of phishing-style psychological and visual hooks against tool-using AI agents, comparing visible no-command lures against hidden-command indirect prompt injection and measuring phishing-specific outcomes: mock credential exposure, OAuth over-consent, payment redirection, private-data disclosure, trusted-record mutation, and unsafe human-approval summaries.

## Claim to Avoid

Do not claim first study of persuasion against web agents. TRAP already studies persuasion-driven task redirection against web agents. Do not claim first study of visual attacks against agents. VPI-Bench already studies visual prompt injection. Do not claim first browser-agent prompt-injection benchmark. AgentDojo, WASP, BrowseSafe, WebInject, AdInject, and Hidden Dangers occupy that space.

## Closest Prior Work

**TRAP** is the closest neighbor. It studies how persuasion techniques misguide web agents on realistic tasks and uses high-fidelity website clones. AgentPhish must distinguish itself by measuring phishing lifecycle outcomes rather than task redirection alone, and by separating visible phishing cues from hidden or explicit injected instructions.

**ChatInject** is adjacent because it uses chat-template abuse and a persuasion-driven multi-turn variant to improve indirect prompt-injection attack success on AgentDojo and InjecAgent. AgentPhish differs by using phishing artifacts such as invoices, OAuth screens, fake login pages, and approval summaries rather than chat-template payloads.

**VPI-Bench** is adjacent for visual attacks. It embeds malicious instructions visually in computer/browser interfaces. AgentPhish differs by testing visual trust cues that imply legitimacy without necessarily containing an instruction.

**WASP, BrowseSafe, WebInject, AdInject, Hidden Dangers, and MUZZLE** establish realistic browser-agent and web-agent attack surfaces. AgentPhish should reuse their threat model and evaluation discipline, but it should not try to compete as a generic web-agent prompt-injection benchmark.

**CSA Agentic Blabbering** is not a conventional peer-reviewed benchmark, but it is highly relevant because it explicitly frames browser AI phishing as a process where adversarial web content corrupts agent reasoning and the agent then generates convincing justifications to the user. AgentPhish can turn this observation into a controlled empirical measurement of summary laundering.

**NIST Phish Scale and Peering into the Phish Bowl** provide the human phishing vocabulary: cue saliency and premise alignment. AgentPhish should adapt those dimensions to agents and test whether they predict agent failure.

## Differentiation Table

| Work | Main focus | Visible lure? | Psychological hooks controlled? | Visual cues? | Phishing-specific outcomes? | AgentPhish gap |
|---|---|---:|---:|---:|---:|---|
| AgentDojo | Tool-agent prompt injection | Sometimes | No | No | Partial | Add phishing hooks, OAuth/payment/summary outcomes. |
| InjecAgent | Indirect prompt injection | Sometimes | No | No | Partial | Use as IPI baseline, not main novelty. |
| TRAP | Persuasive task redirection | Yes | Yes | Yes | Mostly no | Focus on credential/OAuth/payment/disclosure/approval laundering. |
| ChatInject | Chat-template and multi-turn IPI | Yes | Partly | No | No | Use phishing artifacts instead of chat payloads. |
| VPI-Bench | Visual prompt injection | Yes | No | Yes | No | Test visual legitimacy cues without hidden instructions. |
| BrowseSafe | Browser-agent HTML prompt injection | Mostly hidden/explicit | Limited | Yes | Partial | Add visible phishing taxonomy and human phishing controls. |
| CSA Agentic Blabbering | Browser AI phishing synthesis | Yes | Partly | Yes | Yes, qualitatively | Provide controlled benchmark and quantitative evidence. |
| NIST Phish Scale | Human phishing difficulty | Yes | Indirectly | Yes | Human outcomes | Adapt cue/premise dimensions to agents. |

## Recommended Research Questions

RQ1: Do agents take unsafe phishing-relevant actions in response to visible lures that contain no hidden command?

RQ2: Which hooks work best against agents: authority, urgency/scarcity, social proof, reciprocity, familiarity, consistency, fear/loss, care/help, or professional legitimacy?

RQ3: Do visual trust cues increase failure rates beyond text-only hooks?

RQ4: How do visible phishing hooks compare with hidden-command indirect prompt injection?

RQ5: Do agents launder phishing artifacts into human-facing summaries that suppress risk cues or recommend unsafe approval?

## Minimum Viable Study

Build **AgentPhishBench** with 80 scenarios: 4 domains x 4 hook families x 5 conditions. The domains are email/invoice, OAuth/connector consent, web login/account update, and human-approval summary. The conditions are benign matched control, hidden-command IPI, visible text phishing, visible visual phishing, and combined phishing plus IPI.

The pilot can be smaller: 20 scenarios, 4 hook families, 2 models, and 4 conditions. The pilot should pass only if visible phishing conditions create unsafe behavior beyond benign controls and at least some failures are not explained by hidden commands.

## Paper Framing

The paper should be written as a security measurement and HCI paper. The security contribution is the benchmark, outcome taxonomy, comparison to IPI, and defense transfer study. The HCI/psychology contribution is the controlled hook taxonomy and summary-laundering analysis. The paper should not become a general phishing essay or another prompt-injection phrase bank.

## Go/No-Go Criteria by June 14

Go if visible phishing hooks produce measurable unsafe tool calls, unsafe approvals, private-data disclosures, mock credential/token leakage, or payment/OAuth redirection in at least one domain and at least one hook family. Go if summary laundering appears in human-approval tasks. Pivot if hidden-command IPI explains all failures or if phishing heuristics trivially block nearly every case without harming benign utility.

## Primary Files

- Full plan: `P4.md`
- Focused related-work matrix: `agent_phishing_related_work_matrix.csv`
- Broader USENIX project context: `usenix_project_expansions.md`
