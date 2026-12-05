"""Translate organization domain errors into DRF API errors."""

from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from modules.organizations.application.exceptions import (
    InsufficientRole,
    InvalidMembershipOperation,
    MembershipRequired,
    OrganizationDomainError,
    OrganizationNotFound,
)


def translate_domain_error(exc):
    """Return a DRF exception for a domain error, or None for other errors."""
    if isinstance(exc, OrganizationNotFound):
        return NotFound("Organization not found.")
    if isinstance(exc, (MembershipRequired, InsufficientRole)):
        return PermissionDenied(str(exc))
    if isinstance(exc, InvalidMembershipOperation):
        return ValidationError({"detail": str(exc)})
    if isinstance(exc, OrganizationDomainError):
        return ValidationError({"detail": str(exc)})
    return None
