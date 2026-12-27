"""Verify the cloth panel reads both earlier and current measurement records offline."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import assembly_metrics
import detail_ui


def main():
    plan = json.loads((ROOT / "templates/assembly.json").read_text(encoding="utf-8"))
    cloth, = (row for row in assembly_metrics.validate(plan) if row["kind"] == "cloth")
    assert {"object", "collider", "pin_group", "drop_mm", "sink_mm", "pin_mm"} <= cloth.keys()
    measures = dict(max_pin_shift_mm=0.025, drop_mm=1000, deep_samples=0,
                    full_weight_pins=4, samples=45, worst_violation_mm=0)
    row = dict(kind="cloth", id="帘布 <A>", issues=[], measured=measures)
    report = dict(frame=17, checks=[row])
    old = detail_ui.assembly_panel(report)
    assert "0.025 mm" in old and "1000.00 mm" in old and "最大压入" not in old
    assert "帘布 &lt;A&gt;" in old and "<A>" not in old
    measures.update(max_sink_mm=0.125, section_samples=12)
    now = detail_ui.assembly_panel(report)
    assert "0.125 mm" in now and "12 点" in now and "0.025 mm" in now
    row["issues"] = ["not-measured"]
    row.pop("measured")
    failed = detail_ui.assembly_panel(report)
    assert "待复查" in failed and "挂点偏移" not in failed
    assert detail_ui.assembly_panel(None) == ""
    print("CLOTH_REPORT_OK legacy, section samples, escaped names, unmeasured, no plan")


if __name__ == "__main__":
    main()
