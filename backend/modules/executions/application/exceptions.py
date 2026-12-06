class ExecutionDomainError(Exception):
    pass


class ExecutionNotFound(ExecutionDomainError):
    pass


class ExecutionAccessDenied(ExecutionDomainError):
    pass


class InvalidExecutionRequest(ExecutionDomainError):
    pass
