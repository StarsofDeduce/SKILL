# 署名与许可 · Attribution and licensing

**COS Backplate Lab / 一图造境**  
Copyright (c) 2026 COS Backplate Lab contributors

## 本项目

- 通用程序、技能说明、网页模板和文档默认采用 [MIT](LICENSE)。单独标记的文件和代码示例按其标记处理。
- 调用 Blender Python API 的文件在开头标有 `SPDX-License-Identifier: GPL-3.0-or-later`。这些文件及标有相同声明的示例适用 [GNU GPL 第 3 版或后续版本](LICENSES/GPL-3.0-or-later.txt)，以源码形式随包提供。请保留对应声明并按许可分发。参见 [Blender 许可说明](https://www.blender.org/about/license/)。
- 跨引擎测点工具通过 JSON 交换数据。Blender 端由 [recast_source_blender.py](scripts/recast_source_blender.py) 执行。通用入口 [recast_mesh.py](scripts/recast_mesh.py) 和 Unreal 端由 MIT 覆盖。Blender、Unreal Engine、Python 环境和外部依赖均未随包分发，分别适用各自条款。
- 摄影参照采用单独的 CC0 许可。用户工程、照片和自行取得的资产不会因为使用此工具而获得新的授权。

## 方法参考与图像

装配检查的设计参考了 [arjun988/blender-skills v2.0.0](https://github.com/arjun988/blender-skills/tree/5f890abf8225da5b70e950ec6ccdc6398d316cc0) 的道具、车辆、硬表面、几何节点和布料主题。感谢原作者及贡献者。上游声明为 **Copyright (c) 2026 blender-skills contributors**。随附[上游 MIT 原文](LICENSES/blender-skills-MIT.txt)。本包不附该项目的技能目录，无需安装它。布料物理由 Blender 原生解算器执行，本项目实现挂布配置、接触测量和审片记录。

内置 28 张摄影样张来自 [Poly Haven](https://polyhaven.com/license)，按 CC0-1.0 提供。每张照片的摄影者、原始资源、取景方式和文件校验值见[摄影索引](assets/photo-bench/index.json)。仓库版另附 AI 生成的宣传插画 `docs/capabilities-zh.png`，插画不在软件和摄影样张的许可范围内。

## English

The default license for original software, instructions, templates and documentation is [MIT](LICENSE). Blender Python API files and examples marked `GPL-3.0-or-later` are distributed in source form under the [GNU GPL version 3 or any later version](LICENSES/GPL-3.0-or-later.txt). The standalone dispatcher and the Unreal side use MIT. The engines and third-party runtime packages are separate downloads.

We thank the blender-skills contributors for the five workflow topics identified above. Their [original MIT notice](LICENSES/blender-skills-MIT.txt) accompanies the distribution. This skill runs without that project. Blender performs the physics simulation. This project configures the panel and measures the evaluated geometry.

The 28 photographic samples are [CC0 assets from Poly Haven](https://polyhaven.com/license). See the [catalog](assets/photo-bench/index.json) for individual artists and sources. The repository-only AI promotional illustration is excluded from the software and photo licenses. User projects, portraits and independently acquired assets retain their own terms.
