"""Érkeztetés-variánsok: tiszta lépéslista-assertek, UI nélkül."""

import pytest

from poszeidon.errors import ConfigError
from poszeidon.workflows import WORKFLOWS
from poszeidon.workflows.erkeztetes import ErkeztetesWorkflow


def make_wf(variant=None):
    return ErkeztetesWorkflow(app=None, table=None, journal=None,
                              config=None, logger=None, variant=variant)


BASE_NAMES = [
    "radio_mod", "beerkezes_mod", "szervezet_kereses", "felhasznalo",
    "cimzett", "egyeb_panel", "egyeb_open", "chk_egyeb", "szamla_tipus",
    "szamla_sorszam", "targy_panel", "chk_targy", "mentes", "popup_ok",
    "popup_extra", "id_kiolvas",
]


def test_email_variant_is_base():
    assert make_wf("email").build_steps().names() == BASE_NAMES


def test_default_variant_is_first_declared():
    wf = make_wf(None)
    assert wf.variant == "email"
    assert wf.build_steps().names() == BASE_NAMES


def test_postai_variant_differs_minimally():
    """Postai: más rádió + az email-specifikus egyéb-blokk kimarad —
    minden más lépés azonos a base-szel (nem másolt szkript!)."""
    names = make_wf("postai").build_steps().names()
    removed = {"egyeb_panel", "egyeb_open", "chk_egyeb",
               "szamla_tipus", "szamla_sorszam"}
    assert names == [n for n in BASE_NAMES if n not in removed]


def test_elektronikus_variant_replaces_radio_only():
    wf = make_wf("elektronikus")
    steps = wf.build_steps()
    assert steps.names() == BASE_NAMES  # csak a radio_mod cserélődik
    radio = steps.steps[0]
    assert "radio_elektronikus" in radio.describe


def test_unknown_variant_rejected():
    with pytest.raises(ConfigError, match="Ismeretlen variáns"):
        make_wf("galambposta")


def test_mentes_step_is_conservative():
    """A mentés-klikk legfeljebb 2 próbát kap — az ismételt mentés valódi
    duplikációt okozhatna a Poszeidonban."""
    steps = make_wf("email").build_steps()
    mentes = next(s for s in steps if s.name == "mentes")
    assert mentes.retries == 2


def test_registry_contains_all_workflows():
    assert set(WORKFLOWS) == {"erkeztetes", "iktatas-helyben", "fedlapok"}
    for cls in WORKFLOWS.values():
        wf = cls(app=None, table=None, journal=None, config=None,
                 logger=None)
        names = wf.build_steps().names()
        assert names, f"{cls.name}: üres lépéslista"


def test_iktatas_step_sequence():
    wf = WORKFLOWS["iktatas-helyben"](app=None, table=None, journal=None,
                                      config=None, logger=None)
    assert wf.build_steps().names() == [
        "radio_helyben", "radio_digitalis", "ugyintezo", "uj_ugyirat",
        "irat_targya", "tetelszam", "mentes", "popup_zaras", "iktatoszam",
    ]


def test_fedlapok_step_sequence():
    wf = WORKFLOWS["fedlapok"](app=None, table=None, journal=None,
                               config=None, logger=None)
    assert wf.build_steps().names() == [
        "kereses", "nyomtatvanyok_panel", "sablon", "sablon_ok",
        "pdf_nyomtatas",
    ]
