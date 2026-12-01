"""AI path loss fields of the General page (general.ia_path_loss, see manual_ia.md)."""
import importlib.util

import yaml


def _ia_on(win, **values):
    """Turn the AI mode on with the given field values."""
    win.ia_enabled.set(True)
    for k, v in values.items():
        getattr(win, k).set(v)


def test_off_adds_no_block(win):
    """With the mode off the YAML has no ia_path_loss block (unchanged scenarios)."""
    from core.yaml_builder import build_yaml_structure
    win.ia_enabled.set(False)
    assert "ia_path_loss" not in build_yaml_structure(win)["general"]


def test_on_writes_a_block_the_engine_reads(win, tmp_path):
    """The block written by the GUI loads in the engine with the same values."""
    from core.yaml_builder import build_yaml_structure
    from sharc.parameters.parameters import Parameters
    _ia_on(win, ia_train_snapshots="700", ia_apply_to="system", ia_audit_every="50",
           ia_ensemble_size="1", ia_absolute_position=True, ia_hidden_units="128",
           ia_only_if_faster=False, ia_pretrained_dir=str(tmp_path))
    try:
        y = build_yaml_structure(win)
    finally:
        win.ia_enabled.set(False)
    block = y["general"]["ia_path_loss"]
    assert block == {"enabled": True, "train_snapshots": 700, "apply_to": "system",
                     "only_if_faster": False, "audit_every": 50, "ensemble_size": 1,
                     "absolute_position": True, "hidden_units": 128, "report_figures": True,
                     "pretrained_dir": str(tmp_path)}
    f = tmp_path / "s.yaml"
    f.write_text(yaml.safe_dump(y), encoding="utf-8")
    p = Parameters()
    p.set_file_name(str(f))
    p.read_params()
    c = p.general.ia_path_loss
    assert c.enabled and c.train_snapshots == 700 and c.apply_to == "system" and c.hidden_units == 128
    assert c.absolute_position and not c.only_if_faster and c.pretrained_dir == str(tmp_path)


def test_bad_numbers_fall_back_to_defaults(win):
    """Non-numeric fields do not break the YAML: the defaults are used."""
    from core.yaml_builder import build_yaml_structure
    _ia_on(win, ia_train_snapshots="abc", ia_apply_to="everything", ia_ensemble_size="")
    try:
        block = build_yaml_structure(win)["general"]["ia_path_loss"]
    finally:
        win.ia_enabled.set(False)
        win.ia_train_snapshots.set("1000")
        win.ia_apply_to.set("both")
        win.ia_ensemble_size.set("3")
    assert block["train_snapshots"] == 1000 and block["apply_to"] == "both" and block["ensemble_size"] == 3


def test_fields_follow_the_checkbox(win):
    """The AI fields are enabled only while the mode is on; the PyTorch note matches the install."""
    tab = win.tab_general
    tab.cb_ia.setChecked(True)
    assert all(w.isEnabled() for w in tab._ia_fields)
    tab.cb_ia.setChecked(False)
    assert not any(w.isEnabled() for w in tab._ia_fields)
    assert tab.lbl_ia_torch.isHidden() == (importlib.util.find_spec("torch") is not None)


def test_project_keeps_the_ai_fields(win):
    """A .sharc project captures the AI fields with the rest of the state."""
    from core import project_state
    win.ia_train_snapshots.set("2500")
    try:
        state = project_state.capture(win)
    finally:
        win.ia_train_snapshots.set("1000")
    flat = {k: v for group in state.get("vars", state).values() if isinstance(group, dict)
            for k, v in group.items()}
    assert flat.get("ia_train_snapshots") == "2500"
