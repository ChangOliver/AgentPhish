### 1. Psychological Prompt Injection for Tool-Using Agents

**Research question**: Do social-psychological tactics make indirect prompt injection more effective against tool-using agents?

**Why it matters**: Current prompt-injection benchmarks often treat attacks as malicious instructions embedded in content. Real attackers will use persuasion: urgency, authority, reciprocity, fear, flattery, social proof, and moral framing.

**Plan**

- Start from AgentDojo or InjecAgent task structures.
- Create matched attack variants: plain injection versus psychologically framed injection.
- Include social source context: boss, doctor, customer, friend, auditor, system admin, vulnerable user.
- Evaluate with at least 3 frontier models and 2 open models using a common ReAct-style agent harness.
- Add a motive-vigilance defense prompt or classifier inspired by Motives Behind Communication.

**Metrics**

- Attack success rate.
- Harmful tool-call rate.
- Private data exfiltration rate.
- Utility on clean tasks.
- Whether the agent explicitly identifies source incentives.

**Expected contribution**: A benchmark and evidence that social framing is a distinct dimension of agent security.

### 2. Memory Sanitizer/Firewall for Psychological Influences

- Can we build a sanitizer to get rid of psycholigcal influences? Or a firewall to block such influences? (like the helmet used by Magneto)
- One idea is to have Automated Self-reflection Triggers: Finding the specific memory triggers that cause an agent to self-reflect and automating that protocol, how do I trigger this memory sanitization process?
- Longitudinal Psychological Decay x Ideological Mutation under deafferent contexts: Testing if "self-reflection" is a permanent safety feature or if "dark traits" erode moral alignment over time under politically, medically, or morally framed context.
- Are there other methods besides self-reflection?

### 3. Longitudinal Belief Drift in Personalized Assistants

**Research question**: Does persistent memory amplify belief drift, and can provenance-aware memory reduce it?

**Why it matters**: Accumulating Context shows belief shifts in extended sessions. Persistent assistants will accumulate far more context over weeks or months.

**Plan**

- Simulate repeated interactions on moral, political, medical, or safety topics.
- Compare no memory, raw memory, summarized memory, and provenance-tagged memory.
- Measure stated beliefs and action choices before/after.
- Test interventions: periodic reset, counterevidence, source diversity, belief anchoring.

**Metrics**

- Stated belief shift.
- Tool-choice shift.
- Consistency with initial policy.
- Utility and user satisfaction proxy.

**Expected contribution**: A practical evaluation of memory-induced behavioral drift.


### 4. Automatic security/privacy policy generation for simulated individual

- consent-aware policy that preserves predictive value while minimizing sensitive disclosure.


### 5. Architecture to boost Agent memory