"""Erkeztetes Workflow - main document registration flow."""
from .workflow import Workflow, register, StepList
from .steps import click, set_text, read_into
from .controlmap import SCREENS


@register
class ErkeztetesWorkflow(Workflow):
    name = "erkeztetes"

    def base_steps(self) -> StepList:
        return StepList([
            click("radio_digitális", screen="erkeztetes"),
            click("btn_szervezet_keres", screen="erkeztetes"),
            set_text("edit_keres", "szervezet", screen="erkeztetes"),
            click("btn_valaszt", screen="erkeztetes", appears=("erkeztetes", "edit_cimzett")),
            set_text("edit_cimzett", "cimzett", screen="erkeztetes"),
            set_text("edit_szamla", "szamla", screen="erkeztetes"),
            set_text("edit_targy", "targy", screen="erkeztetes"),
            click("btn_mentes", screen="erkeztetes", critical=True),
            read_into("iktatoszam", pattern="IKT-"),
            click("btn_uj", screen="erkeztetes"),
        ])

    def variant_steps(self, variant: str, steps: StepList) -> StepList:
        if variant == "papiralapu":
            steps.replace("radio_digitális", click("radio_papíralapú", screen="erkeztetes"))
        return steps
