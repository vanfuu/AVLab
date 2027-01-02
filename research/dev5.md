# V0.2-dev5 研究预览

默认仍是 L3 双图。既有项目标记和归档格式保持原值。新配置只能在冻结新任务前加入。生产用途须继续人工复核，避免在旧版本中处理或交付带新字段的任务。

## 构件定位与人工判断

在准备交接前给项目配置增加以下可选字段。示意坐标需换成实际的同机位投影值。左上为原点，依次是左、上、右、下占全幅的比例。最多 64 项。不要更改已签发的交接目录。

```json
{"review_regions":[
  {"id":"W1","name":"短窗右下角","kind":"sill","box":[0.31,0.43,0.36,0.55]},
  {"id":"L1","name":"斜边","kind":"warm","box":[0.44,0.39,0.60,0.47]},
  {"id":"D1","name":"实门与把手","kind":"manual","box":[0.38,0.41,0.42,0.60]}
]}
```

按原流程处理后打开 result/inspect.html。展开对应项查看彩底与 L3 原片，框线可隐藏。对每处选择符合、存疑或异常，填写全局八项、位置、复核人和依据，下载并导入复核单。若交付校正图，还需切换上方整图核对指定版本。区域漏填或错版会拒收，存疑或异常暂缓。重新复核保留前一次记录。内部归档保留判断，外发包不带内部证据。

- sill 框住窗洞，右边缘对准窗框，底边对准窗台。右侧应有较亮实墙。树干、深色墙或小尺寸会影响提示。
- warm 使用左上到右下的预期斜线，比较暖亮列比例与邻域反差。它只检查新增暖光迹象，不能核实灯具开关或真实照度。
- manual 只定位。门、通道、分缝先人工判断。研究中的局部配准尚未进入生产。区域与八项复核互相独立，未触发不视为通过。

## 独立研究目录的逐张回执

[旧版双图快照](checkpoints.md) 继续可用。新版 receipts.py 在可信本地目录串行运行。先建 input、ai 子目录和 plan.json。以下为字段示例，须把占位符换成导出记录中的实际 SHA-256。机位摘要来自同一套相机矩阵、镜头、画幅和偏移参数的固定序列化记录。工具只比对登记值，无法凭图片验证真实相机。

```json
{"batch":"B01","cameras":{"V1":"CAMERA_SHA"},"jobs":{"A1":{
  "view":"V1","group":"A","round":1,"version":"r1","prompt":"保留设计",
  "inputs":[{"role":"color","file":"a.png","camera":"CAMERA_SHA","sha":"COLOR_SHA"},
            {"role":"light","file":"b.png","camera":"CAMERA_SHA","sha":"LIGHT_SHA"}]
}}}
```

研究三图可在末尾增加 material 和任务级 legend 字段。复用任务增加 `"reuse":{"source":"Batch-Job","sha":"ORIGINAL_SHA"}`。每个批次用新目录，勿重复使用批号。输入文件、回执、原片和目录快照都要保存。先登记发出意向及唯一追踪号，再从原渠道生成。收图后放入 ai/A1.png。下面的接受、失败和复用是互斥分支。

```sh
python3 receipts.py RUN init
python3 receipts.py RUN issue A1 dispatch-id
python3 receipts.py RUN accept A1 response-id ORIGINAL_SHA
python3 receipts.py RUN status
# 仅当已发出且确认失败
python3 receipts.py RUN fail A1 failure-record
# 仅当计划预先登记复用且已放入原片
python3 receipts.py RUN reuse A2 Batch-Job ORIGINAL_SHA
```

从完整目录副本恢复，先运行 status。not_started 表示目录未登记，issue 先查原调用，fail 保留失败原因。quarantine 表示有图缺对应记录，unassigned 列出无对应任务的 PNG，均先核对来源。accept 与 reuse 仅代表文件绑定，不等于设计通过。回执摘要取自独立来源，不能仅用待收文件自己计算的摘要反证归属。工具不发送请求，不按时间自动认领或补跑，不认证身份，无法侦测一整套记录被同时删除。旧快照需另存。

## 验收进展

C3l-D 回放核对 16 条引用与 16 条当轮原片。分别在登记发出后、已有图片但未登记回执时、首轮末及最终状态复制到新目录，核对状态和逐张摘要。历史相机摘要由同机位档案补录。无新增生成费用。离线测试覆盖 34 项。新增页面已核对数据、表单序列化和后端流转，尚未实测浏览器交互与独立场景。全部里程碑以[研发计划](v02-plan.md)为准。
