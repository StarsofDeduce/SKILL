# COS Backplate Lab

[简体中文](README.md) · [Setup](#setup) · [Example](#example) · [Print output](#print-output) · [Changes](CHANGELOG.md)

**Build an editable 3D environment for a real cosplay photograph.** Give Codex a reference image, a written brief, or an existing Blender project. Leave the model out of the render, reserve space for the pose, and separate the foreground elements that should overlap the costume.

The workflow covers camera matching, scene assembly, material wear, Cycles lighting, optional UE5 retakes, and an offline review page. Most of the field guides and the review interface are in Simplified Chinese.

## Curtain and tablecloth checks in v1.2.1

The new cloth module measures individual support groups, vertical drop and sampled penetration. It probes separate cuts where a thin or forked fitting crosses a face. Blender still runs the physics simulation. Existing `build.hang(...)` calls and `.blend.fit.json` plans remain valid. Run the measured check again for new depth readings. One frame cannot certify an entire simulation.

From the skill folder, run the following test in a fresh Blender process. It creates a small test panel, advances through frame 12 and prints `CLOTH_FIT_OK` on success.

~~~sh
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python tests/cloth_blender.py
~~~

## Assembly checks in v1.2

For a saved copy such as `room.blend`, place a project-specific `room.blend.fit.json` beside it. Adapt the [example](templates/assembly.json) to the shot. The [assembly guide](references/22-assembly.md) covers mating surfaces, shaft alignment, hard-surface topology, repeated modules and curtain samples. The optional builder can create a row with reserved openings, add a measured bevel, or set up a pinned cloth test on a copy. None of the builders runs during inspection.

Declared checks run before region capture and are verified again before a final render. Previous projects without a plan keep their original workflow. Results describe measured geometry in one frame. The separate photographic review still determines release.

## Independent review in v1.1

Use a fresh, isolated visual agent who did not build the scene. Give that agent only the anonymous packet. It records observations and defect levels against three separate photographic references for light, material response and depth. The builder cannot approve a shot by filling in numbers. The 28 offline [photo references](assets/photo-bench/gallery.html) comprise 12 flat camera photographs and 16 perspective views from photographed panoramas. The [catalog](assets/photo-bench/index.json) lists provenance and hashes. [Poly Haven CC0 asset terms](https://polyhaven.com/license) cover those photographs.

Before formal rendering, every region, item and part needs a valid signed review. Each output needs a separate full-frame review, followed by review of its native 4 × 4 crops. Penalties are 0.2, 0.6, 1.2 and 3.0 points by severity. A single view caps a criterion at 9.5. A genuinely separate corroborating view and a reason can raise the ceiling to 10. Every required criterion and weighted total must meet 9.0 or the higher agreed threshold.

**Prerequisite for approval** — System OpenSSH with SSHSIG support and a trusted review supervisor on a separate account or device. The supervisor registers a dedicated public verification key on the checking host. Never share the private key with either agent. Without an authorized signer, evidence capture and review remain available while formal production and final approval stay pending. Run `python -B scripts/blind.py doctor` to check readiness. Read the [setup and handoff guide](references/blind-review.md) before starting. No automatic upload or hosted reviewer is included.

## Setup

1. Unzip the release. If you downloaded the repository, rename the extracted directory to `cos-backplate-lab`.
2. Put the complete folder under `.agents/skills/` in one project, or under `$CODEX_HOME/skills/` for your user. The final path should end in `cos-backplate-lab/SKILL.md`. Keep the two HTML templates in `assets/`.
3. Open the project in Codex and select `$cos-backplate-lab`. If needed, reopen Codex after checking the directory structure.

Use Blender 5.3 for the primary workflow. UE 5.8 is optional and requires a real level, a camera, a Level Sequence and a saved Movie Render Queue job. The package contains no proprietary assets, cloud credits, 3D generators or modeling applications. Start with local assets. If needed, find licensed material through [PBRMAX](https://www.pbrmax.cn/discover?lan=zh-CN) or another provider. Tripo and Hunyuan 3D are optional external services.

### Try the tools offline

From the folder containing `SKILL.md`, run these commands with Python 3.11 or newer. They work without a GPU or a 3D editor. Signature tests require system OpenSSH and use disposable test credentials.

~~~sh
python -B -X utf8 tools/check.py
python -B -X utf8 scripts/shot_plan.py templates/one-photo.json
python -B -X utf8 scripts/review_page.py init ../station-v01 --name Station --edition V01 --shot Main
~~~

The calibration example uses annotated lines and returns a 35 mm lens estimate. Open `../station-v01/Station_审片.html`. This first page lists outstanding evidence. Use a new output folder for a second run.

For the image tools, create a separate 64-bit Python 3.12 environment. On Windows PowerShell use the following commands.

~~~powershell
python -m venv ../cos-image-env
$img = "../cos-image-env/Scripts/python.exe"
& $img -m pip install -r requirements.txt
& $img -m pip check
& $img -B -X utf8 tools/check.py --full
~~~

On macOS or Linux, use `python3 -m venv ../cos-image-env` and call `../cos-image-env/bin/python` for the three commands that follow. The full suite runs twelve groups of tests. The image stack has been checked on Windows.

## Example

Attach your reference and send this to Codex.

~~~text
$cos-backplate-lab Build a rainy train platform from the attached reference.
Deliver an empty 7680 × 4320 background. Keep the camera low.
Reserve the right third for a model measuring 172 cm in shoes, plus 12 cm of headwear.
Keep loose rain and the railing on separate foreground layers.
Use Blender only. Deliver the review page, editable scene, 300 PPI final image,
clean plate and layered PSD.
~~~

For an existing scene, request a new version with a locked camera and supply the earlier frame for comparison. If you want a UE5 retake, supply the actual UE project and request a second render at the same camera position.

## What gets checked

- **Before the full frame** the renderer captures 16 independent overlapping regions. Review placement, geometry, surfaces and wear for each region and identifiable prop. Every rating must reach 9.0 out of 10. Correct the scene and repeat failed checks.
- **At handoff** the workflow checks the actual full-size files again in a 4 × 4 layout. Open the local review page to inspect details at 1×, 2× or 4×, compare revisions, check proposed foot and head positions, and inspect masks.
- **Scoring** depends on a reviewer inspecting the evidence. The tools verify signatures, evidence, measurements and deductions. Passing the tests does not guarantee an artistic score.

Use `python -B -X utf8 scripts/gpu_render.py probe ../device-test` to test Cycles on a new device. Set `--blender` if Blender is outside PATH. Auto mode prefers confirmed hardware ray tracing, then a standard GPU and finally CPU rendering. Check the actual frame's `gpu.json`. UE5 checks its own rendering path.

## Print output

The Blender writer sets the image buffer density before PNG encoding. The PSD writer includes horizontal and vertical resolution records. Use the following commands to make a new print copy of an existing image and inspect it. Keep both filenames in the same format. The exporter accepts PNG and PSD and refuses to overwrite an existing destination.

~~~sh
python -B -X utf8 scripts/print_density.py export ../shot/display.png ../shot/final_300ppi.png
python -B -X utf8 scripts/print_density.py check ../shot/final_300ppi.png
~~~

A 7680 × 4320 image at 300 PPI prints at about 65.02 × 36.58 cm. The pixel dimensions stay unchanged. A PNG may report 299.9994 PPI because its density is stored in integer pixels per metre. Keep the original linear EXR when preparing a display PNG.

## Sharing a project

The review HTML references its surrounding files. Keep the entire delivery directory together and outside the public repository. Before sharing a bug report, remove client photographs, licensed assets, absolute paths, device identifiers and credentials.

## License and credits

The default is [MIT](LICENSE). Blender API files and examples tagged GPL use [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt). Photo samples retain CC0 terms and artist credits. See [notices and attributions](NOTICE.md) for the scope and acknowledgements.

[Skill instructions](SKILL.md) · [Tool reference](references/08-tools.md) · [Delivery checks](references/16-delivery.md) · [Print workflow](references/21-print.md)
