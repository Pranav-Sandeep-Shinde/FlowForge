"""Translate workflow domain errors into DRF API errors."""

from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from modules.organizations.application.exceptions import (
    InsufficientRole,
    MembershipRequired,
    OrganizationNotFound,
)
from modules.workflows.application.exceptions import (
    InvalidWorkflowOperation,
    WorkflowAccessDenied,
    WorkflowDomainError,
    WorkflowNotFound,
)


def translate_domain_error(exc):
    if isinstance(exc, (WorkflowNotFound, OrganizationNotFound)):
        return NotFound("Not found.")
    if isinstance(exc, (WorkflowAccessDenied, MembershipRequired, InsufficientRole)):
        return PermissionDenied(str(exc))
    if isinstance(exc, InvalidWorkflowOperation):
        return ValidationError({"detail": str(exc)})
    if isinstance(exc, WorkflowDomainError):
        return ValidationError({"detail": str(exc)})
    return None
