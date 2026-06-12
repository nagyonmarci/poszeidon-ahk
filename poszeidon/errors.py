"""Core errors for the Poszeidon framework."""
class PoszeidonError(Exception):
    """Base error for all Poszeidon automation errors."""
    pass


class ControlNotFound(PoszeidonError):
    """Raised when a control cannot be found."""
    pass


class VerificationFailed(PoszeidonError):
    """Raised when a verification step fails after retries."""
    pass


class StepFailed(PoszeidonError):
    """Raised when a Step fails after all retries and recovery."""
    pass


class RecoveryFailed(PoszeidonError):
    """Raised when recovery actions fail."""
    pass


class FatalError(PoszeidonError):
    """Unrecoverable error - stops the entire run."""
    pass


class ConfigError(PoszeidonError):
    """Configuration or control map error."""
    pass
