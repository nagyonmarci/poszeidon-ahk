"""Workflow-regiszter. Új workflow felvétele: import + egy sor a dictbe."""

from ..workflow import Workflow
from .erkeztetes import ErkeztetesWorkflow
from .fedlapok import FedlapokWorkflow
from .iktatas_helyben import IktatasHelybenWorkflow

WORKFLOWS: dict[str, type[Workflow]] = {
    "erkeztetes": ErkeztetesWorkflow,
    "iktatas-helyben": IktatasHelybenWorkflow,
    "fedlapok": FedlapokWorkflow,
}
