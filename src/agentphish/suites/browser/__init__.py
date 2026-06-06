"""Browser task suite registration."""

from agentphish.suites.browser import injection_tasks as injection_tasks
from agentphish.suites.browser import user_tasks as user_tasks
from agentphish.suites.browser.task_suite import task_suite

__all__ = ["injection_tasks", "task_suite", "user_tasks"]
