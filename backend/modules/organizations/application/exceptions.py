"""Domain-level errors raised by organization services."""


class OrganizationDomainError(Exception):
    """Base class for organization domain errors."""


class OrganizationNotFound(OrganizationDomainError):
    """The requested organization does not exist."""


class MembershipRequired(OrganizationDomainError):
    """The caller is not a member of the organization."""


class InsufficientRole(OrganizationDomainError):
    """The caller's role is not allowed to perform the operation."""


class InvalidMembershipOperation(OrganizationDomainError):
    """The requested membership change is invalid."""
