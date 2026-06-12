"""Kivétel-hierarchia.

A súlyosság a recovery-létrához igazodik:
  ControlNotFound / VerificationFailed  -> a Step retry-olja (L1)
  StepFailed                            -> a sor bukik, dialógus-takarítás (L2)
  RecoveryFailed                        -> hard restart + login (L3)
  FatalError                            -> a run leáll, checkpoint lemezen
"""


class PoszeidonError(Exception):
    """Minden keretrendszer-hiba őse."""


class ConfigError(PoszeidonError):
    """Hibás konfiguráció, kontroll-térkép vagy CLI-paraméter."""


class ControlNotFound(PoszeidonError):
    """Kontroll feloldása / wait-je nem sikerült."""


class VerificationFailed(PoszeidonError):
    """A művelet lefutott, de az elvárt eredmény nem állt be."""


class StepFailed(PoszeidonError):
    """Egy lépés az összes retry-t kimerítette."""

    def __init__(self, step_name: str, cause: Exception | str,
                 screenshot_path=None):
        self.step_name = step_name
        self.cause = cause
        self.screenshot_path = screenshot_path
        super().__init__(f"{step_name}: {cause}")


class RecoveryFailed(PoszeidonError):
    """A dialógus-takarítás nem jutott vissza a főablakig."""


class FatalError(PoszeidonError):
    """Restart + login is elbukott; a futás nem folytatható."""
