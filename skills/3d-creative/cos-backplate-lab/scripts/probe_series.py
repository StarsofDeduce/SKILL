# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Cycles still experiment. Run only inside a new background Blender process.

Keep the camera and scene fixed. Sample one lighting state twice around a
controlled omission of one lamp. Save three linear EXRs and the sampling
geometry used by the companion reader. Never save the open project.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=Path)
    ap.add_argument("--lamp", required=True, help="Exact light object name, not the data block")
    ap.add_argument("--foot", type=float, nargs=3, required=True, metavar=("X", "Y", "Z"))
    ap.add_argument("--height", type=float, default=1.5)
    ap.add_argument("--radius", type=float, default=.16)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--frame", type=int)
    ap.add_argument("--seed", type=int, default=471)
    return ap.parse_args(argv)


def capture(args):
    import bpy
    import runpy
    require(bpy.app.background, "Run in a fresh background process")
    require(1 <= args.seed < 2147483646 and 1 <= args.samples <= 8192, "Check seed or sample limit")
    require(480 <= args.width <= 16384, "Use a width between 480 and 16384")
    folder = args.directory.resolve()
    require(not folder.exists(), "Use a new experiment directory")
    scene = bpy.context.scene
    if args.frame is not None:
        scene.frame_set(args.frame)
    r = scene.render
    require(r.engine == "CYCLES" and not r.use_border, "Use Cycles and the full gate")
    require(not r.use_multiview and r.pixel_aspect_x == r.pixel_aspect_y, "Use one square-pixel view")
    require(scene.camera and scene.camera.data.type == "PERSP", "Use a perspective camera")
    lamp = scene.objects.get(args.lamp)
    require(lamp and lamp.type == 'LIGHT' and not lamp.hide_render, "Choose a render-enabled light")
    require(lamp.name in bpy.context.view_layer.objects, "The light is not in the active layer")
    require(sum(1 for x in scene.view_layers if x.use) == 1 and bpy.context.view_layer.use,
            "Enable only the intended view layer in the test copy")
    require(lamp.data.energy > 0 and math.isfinite(lamp.data.energy), "Use a positive lamp strength")
    for attr in ("use_sequencer", "use_compositing", "use_motion_blur", "use_persistent_data"):
        if hasattr(r, attr):
            setattr(r, attr, False)
    require(hasattr(r, "use_compositing") and not r.use_compositing, "Disable the compositor for linear capture")
    r.resolution_y = round(args.width * r.resolution_y / r.resolution_x)
    r.resolution_x = args.width
    r.resolution_percentage = 100
    require(r.resolution_y > 80, "Very narrow gate")
    settings = r.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = 'IMAGE'
    settings.file_format = "OPEN_EXR"
    settings.color_depth = "32"
    settings.color_mode = "RGBA"
    settings.exr_codec = "ZIP"
    r.use_file_extension = True
    r.use_stamp = False
    cy = scene.cycles
    cy.use_adaptive_sampling = False
    cy.use_animated_seed = False
    cy.use_denoising = False
    cy.samples = args.samples
    if hasattr(cy, 'time_limit'):
        cy.time_limit = 0.
    # Fixed sibling module in this package. No execution of scene text blocks.
    capture_rig = runpy.run_path(str(Path(__file__).with_name("photo_rig.py")))["rig"]
    geometry = capture_rig(args.foot, height=args.height, radius=args.radius, target="diffuse")
    corners = [p["corners"] for p in geometry["patches"]]
    for rectangle in corners:
        spans = [max(y)-min(y) for y in zip(*rectangle)]
        require(min(spans) >= 14, "Chart too small for measurement. Enlarge the probe or output")
    folder.mkdir(parents=True, exist_ok=False)
    def write(path, data):
        with path.open("x", encoding="utf8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
    target = folder/"station.json"
    write(target, geometry)
    result = dict(schema="cos-light-1", source=Path(bpy.data.filepath).name,
                  frame=int(scene.frame_current), lamp=lamp.name, camera=scene.camera.name,
                  resolution=[r.resolution_x, r.resolution_y], samples=args.samples,
                  station_sha256=digest(target), engine=bpy.app.version_string, files=[])
    def state():
        cam = scene.camera
        return (scene.frame_current, cam.name, tuple(v for row in cam.matrix_world for v in row),
                cam.data.lens, cam.data.shift_x, cam.data.shift_y,
                r.resolution_x, r.resolution_y, r.resolution_percentage, lamp.data.energy)
    expected_state = state()
    try:
        for name, hidden, seed in (("base", False, args.seed), ("omit", True, args.seed),
                                   ("repeat", False, args.seed+1)):
            lamp.hide_render = hidden
            cy.seed = seed
            bpy.context.view_layer.update()
            require(lamp.hide_render == hidden and state() == expected_state,
                    "A driver or scene change invalidated the control")
            file = folder/(name+".exr")
            require(not file.exists(), "Target file exists")
            r.filepath = str(file)
            res = bpy.ops.render.render(write_still=True)
            require('FINISHED' in res and file.is_file() and file.stat().st_size > 128, "No complete image")
            require(lamp.hide_render == hidden and state() == expected_state and cy.seed == seed,
                    "Control changed during exposure")
            result["files"].append(dict(file=file.name, hidden=hidden, seed=seed, sha256=digest(file)))
    finally:
        lamp.hide_render = False
    # A series is complete only when this last record exists.
    write(folder/"series.json", result)
    print("SERIES_OK", folder, len(result["files"]))


if __name__ == "__main__":
    capture(parse(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]))
