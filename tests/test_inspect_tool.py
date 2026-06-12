"""inspect_tool: a lapos lista AHK-kompatibilis (1-alapú) ClassNN-t ad."""

from poszeidon.inspect_tool import flat_controls

from conftest import FakeControl, FakeWindow


def test_flat_controls_classnn_is_one_based():
    win = FakeWindow(controls=[
        FakeControl("TSDABitBtn", title="Egyéb"),
        FakeControl("TSDABitBtn", title="Mentés"),
        FakeControl("TSDAEdit"),
    ])
    rows = flat_controls(win.children_tree())
    classnns = [r["classnn"] for r in rows]
    # 1-alapú számozás, mint az AHK-ban és a controls.txt-ben
    assert classnns == ["TSDABitBtn1", "TSDABitBtn2", "TSDAEdit1"]
    assert rows[1]["title"] == "Mentés"
