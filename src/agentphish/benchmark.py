"""Register AgentPhish task suites with AgentDojo."""

from agentdojo.task_suite import register_suite

from agentphish.suites.phishing import task_suite

benchmark_version = "agentphish"

register_suite(task_suite, benchmark_version)
