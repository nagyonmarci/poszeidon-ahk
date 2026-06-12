"""Iktatas Helyben Workflow - ported from legacy IktatasHelyben.ahk with declarative steps."""
from .workflow import Workflow, register, StepList, RowContext
from .steps import click, set_text, read_into
from .controlmap import SCREENS
from ..config import Config
import logging

logger = logging.getLogger(__name__)


@register
class IktatasHelybenWorkflow(Workflow):
    name = "iktatas_helyben"

    def base_steps(self) -> StepList:
        """Core iktatás folyamat (rádió, keresés, mentés, iktatószám kiolvasás)."""
        return StepList([
            click("btn_iktatas", screen="iktatas_helyben", critical=True),
            click("radio_helyben", screen="iktatas_helyben"),
            set_text("edit_ugyintezo", "ugyintezo", screen="iktatas_helyben"),
            set_text("edit_targy", "targy", screen="iktatas_helyben"),
            click("btn_mentes", screen="iktatas_helyben", critical=True, appears=("iktatas_helyben", "btn_uj")),
            read_into("iktatoszam", pattern="IKT-"),
            click("btn_uj", screen="iktatas_helyben"),
        ])

    def variant_steps(self, variant: str, steps: StepList) -> StepList:
        """Small diffs for variants (email, papir, etc)."""
        if variant == "papir":
            steps.replace("radio_helyben", click("radio_papir", screen="iktatas_helyben"))
        return steps

    def run(self, max_rows: int = 0, row_range: str = None):
        """Override to use full engine (unlike simplified login)."""
        super().run(max_rows=max_rows, row_range=row_range)


# Convenience registration for CLI
register(IktatasHelybenWorkflow)
