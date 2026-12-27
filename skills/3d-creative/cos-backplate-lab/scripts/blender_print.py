# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Direct Blender PNG export for background workers. Requires no additional add-on."""
from pathlib import Path
import tempfile
from print_density import PPI, check, new_output, require


def render_png(bpy, scene, destination):
    """Render once, retain scene-linear values and set *buffer* density before encoding.

    Render Result can ignore the resolution setter in background mode. A fresh
    float image made from a lossless EXR accepts it. Never write an intermediate
    PNG with Blender's default print density. Let Blender apply its own display
    transform and alpha conversion exactly once.
    """
    path = Path(destination)
    render = scene.render
    settings = render.image_settings
    require(settings.file_format == 'PNG' and path.suffix.lower() == '.png', 'Expected PNG target')
    require(not path.exists(), 'Choose a fresh PNG destination')
    mode, depth, codec = settings.color_mode, settings.color_depth, settings.exr_codec
    require(mode in ('RGB', 'RGBA') and depth in ('8', '16'), 'Unsupported PNG setup')
    require('FINISHED' in bpy.ops.render.render(write_still=False), 'Cycles render failed')
    result = next((im for im in bpy.data.images if im.type == 'RENDER_RESULT'), None)
    require(result is not None, 'No Render Result')
    with tempfile.TemporaryDirectory(prefix='cos-linear-', dir=bpy.app.tempdir) as scratch:
        linear = Path(scratch) / 'view.exr'
        try:
            settings.file_format = 'OPEN_EXR'
            settings.color_mode = 'RGBA'
            settings.color_depth = '32'
            settings.exr_codec = 'ZIP'
            result.save_render(filepath=str(linear), scene=scene)
        finally:
            settings.exr_codec = codec
            settings.file_format = 'PNG'
            settings.color_depth = depth
            settings.color_mode = mode
        image = bpy.data.images.load(str(linear), check_existing=False)
        try:
            require(image.is_float and min(image.size) > 0, 'Invalid linear image')
            image.resolution = (PPI / 0.0254,) * 2
            require(all(abs(v * 0.0254 - PPI) < .001 for v in image.resolution),
                    'Blender did not accept the requested image density')
            with new_output(path) as pending:
                image.save_render(filepath=str(pending), scene=scene)
                meta = check(pending)
                require(meta['bits'] == int(depth) and meta['size'] == list(image.size),
                        'Unexpected PNG size or depth')
        finally:
            bpy.data.images.remove(image)
    print('COS_PNG_NATIVE', PPI, 'PPI', path.name, flush=True)
    return meta
