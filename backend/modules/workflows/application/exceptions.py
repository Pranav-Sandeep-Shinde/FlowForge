"""Domain-level errors raised by workflow services."""


class WorkflowDomainError(Exception):
    """Base class for workflow domain errors."""


class WorkflowNotFound(WorkflowDomainError):
    """The requested workflow does not exist or is not in this organization."""


class WorkflowAccessDenied(WorkflowDomainError):
    """The caller is not allowed to perform this workflow action."""


class InvalidWorkflowOperation(WorkflowDomainError):
    """The requested workflow change is invalid."""
