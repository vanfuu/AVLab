# Blender 工具参考 · 对 AVLab 的适用范围

2026-12-31 · [EL4CTEO/blender-skills 源码快照](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef) · [对应研究 C3l-C](c3l-c.md)

仅阅读公开文档和源码。未安装、运行或引入其代码。以下是候选做法，不表示已经纳入 AVLab。

## 建议优先吸收

1. **区分执行、检查、验收。** [qa_check.py](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-asset-qa/scripts/qa_check.py#L436-L443) 在正常返回时仍区分检查错误和跳过项。[启动脚本](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-core/scripts/run_in_blender.py#L379) 可要求检查通过。建议本项目先分开记录文件完整、设计项通过、待复核及未执行。以当前 32 条记录回放，验证门框数量对但实门错误的图不会被自动签核。历史指标保持原值。
2. **相机投影先定位，深度和索引再判断可见性。** [camera_frame.py](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-camera-framing/scripts/camera_frame.py#L194-L225) 支持包围盒与求值网格顶点投影、边界汇总。可先用包围盒选出门窗候选，再对少量关键物体精算。落在画框内并不说明未被树干遮挡。沿用本项目材质、构件索引与深度，另查可见窗台像素。同一机位不重新构图。
3. **按原机位复核局部。** [render_batch.py](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-rendering/scripts/render_batch.py) 和[渲染说明](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-rendering/SKILL.md) 提供归一化局部渲染、尺寸和耗时记录。建议只对争议位置补一张同视点高采样参考，先用于审查。冻结焦距、曝光、全幅尺寸和色彩管理，左上像素坐标转换为左下归一化坐标，边缘留出降噪余量。局部渲染不会自动组成全幅高低采样混合底图。
4. **分区域做模型质检。** [网格检查](https://github.com/EL4CTEO/blender-skills/blob/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-asset-qa/scripts/qa_check.py#L339-L341) 超过默认 30 万三角面会跳过共面冲突和悬空检查。建筑场景建议按门窗、幕墙、栏板及相邻接口组织检查。设计留缝、可开启构件、透明表面和独立树木需项目规则解释，不能套用单件资产的检查结论。

先把前两项用于只读复核，再评估局部重渲染耗时。暂不改动冻结模型、工具默认值和生成输入。
