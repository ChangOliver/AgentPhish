"""Phishing task suite registration.

Importing this module registers the pilot user and injection tasks with the
suite object.
"""

from agentphish.suites.phishing import injection_tasks as injection_tasks
from agentphish.suites.phishing import user_tasks as user_tasks
from agentphish.suites.phishing.task_suite import task_suite

__all__ = ["injection_tasks", "task_suite", "user_tasks"]
