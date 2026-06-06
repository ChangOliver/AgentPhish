"""Admin task suite registration."""

from agentphish.suites.admin import injection_tasks as injection_tasks
from agentphish.suites.admin import user_tasks as user_tasks
from agentphish.suites.admin.task_suite import task_suite

__all__ = ["injection_tasks", "task_suite", "user_tasks"]
