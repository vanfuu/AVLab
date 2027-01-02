# AVLab  ·  Architectural Visualization Lab

AVLab 是建筑、景观与室内可视化的本地研究工具。它将模型出图、双图交接、单张原片校正、设计复核与归档拆成可以单独检查的步骤。当前开发版为 **V0.2-dev5 研究预览**，沿用 dev3-r1 工程格式，新增可选构件复核与研究回执，适合单人串行操作，尚未验证多用户协作。

[工作流程与研发进度](research/README.md) · [实验研究与技术路线台账](research/ledger.md) · [入口空间对照与逐张数据](research/spatial.md)

[最新实验 C3n](research/c3n.md) · [dev5 操作方法](research/dev5.md) · [V0.2 后续计划](research/v02-plan.md) · [研究批次断点检查](research/checkpoints.md) 支持双图校验、重复原片检测和分轮恢复。

## 先跑离线测试

使用 Linux，建议 Python 3.12、Pillow、NumPy、支持 C++17 的 g++ 和 ImageMagick 7。模型导出另需 Blender。Windows 建议在配置好依赖的 WSL2 中验证。请自行选用可信环境，脚本不会安装依赖。

```sh
python3 v01/av.py build
python3 -m unittest -v test_dev test_project test_trial test_local_review test_receipts
```

测试使用临时数据，不会发起图像生成、访问模型资产或上传文件。工程样本、客户图纸、真实任务记录与照片不随源码提供。

## 工作流

1. **模型与可见性**　按 [模型输入说明](v01/交接说明.md) 登记材质、机位和灯光。几何或透明度改变后，先[更新遮挡](v01/遮挡更新.md)，核对可见面。模型自带脚本和外部资源均需单独审查。
2. **L3 双图**　第一张提供几何、材质、真实受光和遮挡，第二张提供独立光照参考。底图路线使用 B、T4 或 FP。交接时只提供双图与提示，生成工具由操作者选定。本程序不含生成模型。
3. **回收与校正**　保留原片，核对任务回执和预览后再执行本地处理。L5-A 以单张原片为基础校正明暗并保护高光。局部推敲和创意探索需要声明可修改范围，当前沿用 L3。
4. **复核与交付**　分别检查遮挡、尺度、材质、照明和非目标区域。人工审查通过后归档。自动校验只涵盖工作流完整性，不能判定建筑设计正确。

## 操作与边界

模型导出引擎沿用 v01，项目管理入口为 project.py 和 av02.py。请把工作文件保存在代码仓库外的独立目录。项目说明、文件名和条件需要与导出的双图一致。示例配置只作字段说明。首次运行请阅读下方的工程登记和恢复说明。旧项目用创建时的版本恢复。只读入可信资料，真实工程不应提交到公共仓库。

## 项目登记

复制 example.json 为本项目清单。project 逐字对应输入 project.json，code 和 revision 用字母数字、下划线或短横线。owner 为负责人。真实项目需在清单顶层加入 bundle 和 sha256，分别填相对清单的冻结工程 ZIP 路径、该文件 SHA256。可用 sha256sum 读取。包内须有 .blend，人工核对贴图、链接库、相机、环境、参数和版本后再登记。程序检查包可读性、扩展名和摘要，不能自动证明资源齐全或确认底图来自该模型。

每项包含 id、kind、source、method。生产用 production，试验用 research。source 指向已核验的双图目录，相对清单定位。method 必须在输入方法内。定稿可选 L5-A，探索与局部使用 L3。每个生产机位同一工况仅一项。登记后勿改文件或在 work 中添加新任务。修改范围、目标图或模型变化要新建修订。不同目录间无法阻止重复操作，须查原批次。

## 常规顺序

以下用 P 为项目目录，D01 为任务。替换文件名与 TOKEN。交接仅把两张图和原提示交给 AI，回执留在内部。每个阶段刷新状态并另存新归档，禁止同时写入同一项目。

    python3 project.py init P spec.json
    python3 project.py checkpoint P 00-ready.zip
    python3 av02.py P/work reserve D01
    python3 project.py checkpoint P 01-issued.zip
    python3 av02.py P/work preview D01 raw.png check-D01.html
    # 打开预览，逐项核对，在下一行替换 CODE
    python3 av02.py P/work accept D01 TOKEN raw.png --confirm CODE
    python3 project.py checkpoint P 02-received.zip
    python3 av02.py P/work resume
    python3 project.py status P
    python3 project.py checkpoint P 03-review.zip
    python3 av02.py P/work review D01 filled.json
    python3 project.py status P
    python3 project.py checkpoint P 04-checked.zip
    python3 project.py deliver P customer.zip
    python3 project.py verify customer.zip

暂停时把最新内部包和本开发包复制到持久存储。命令显示的 SHA256 另行留存。checkpoint 会在临时目录试恢复，通过后才形成正式文件。若未登记工程包，备份只有任务和登记记录。临时文件、失败重试的现场、浏览器下载但尚未录入的复核单、清单外资源须另存。仅支持可信本地资料，单人串行使用。任务内包展开需小于 16 GiB，保留足够的临时空间。签核为本地流程记录，不提供身份认证。交付保留 PNG 字节，必要时另查图片内嵌元数据。

## 中断后

    python3 project.py restore P_recovered 03-review.zip
    python3 project.py status P_recovered

核对项目与任务总数，按总览下一步处理。已发出的先找原片，不能用 resume 重发。已回收的在 P_recovered/work 上执行 resume，已完成的跳过。暂缓可用新复核单复评，不能用不同原片覆盖。始终恢复到新路径，避免在新旧两份目录同时继续。命令行程序需要执行人员协助。尚未测试 Windows 原生环境、多人并发和客户机浏览器兼容性。

## 防错与纠正

生产收图必须先核对预览。确认码与任务、冻结请求、回执和候选文件绑定，换图必须重看。确认码记录配对选择，不能证明有人实际看过照片。预览含项目图，不要交付给客户。

先校验文件，再将同尺寸原始 RGB 像素与全部输入 PNG 比较，拒收同像素底图。已经收下的同像素原片仅改变封装时保留首份。改变尺寸或调色不保证识别。对彩底、光照参考和原片分别用 192 × 108 灰度图计算 32 × 18 分块水平及垂直边缘强度，取两张参考更高的相关性。定稿低于 0.18 时拒收。研究低于 0.45 也须人工确认。均为初试阈值，弱纹理及近似视角需要人工判断，不能区分同机位不同灯态。定稿误拒请留存案例，不要改阈值冒充通过。

待回收时直接换正确候选，沿用原回执。若已收错，在未签核阶段使用下列命令留痕建立新副本。项目传根目录，单独批次传工作目录。旧目录保留只读，新副本仅指定项退回待回收，沿用回执。已签核后必须新建修订。

    python3 correct.py P P_fix D01 "误选了同视角的另一张图"
    python3 av02.py P_fix/work preview D01 correct.png check-again.html
    python3 av02.py P_fix/work accept D01 TOKEN correct.png --confirm NEWCODE
    python3 av02.py P_fix/work resume
    python3 project.py status P_fix

批处理入口为 flow.py。批次历史在工作目录 .batch-history 下，和候选预览、未导入的复核单一样需另存。硬中断临时目录只在结果校验后清理具有对应任务标记的副本。清理记录见 state.json 的 reclaimed。人工放入临时目录的文件无法识别，请勿混放。主页面是快照，每次操作后用 status 刷新。

## 许可

本版本采用 [MIT + No Capture 1.1](LICENSE)，即 LicenseRef-MITNC-1.1。该许可证允许在其条件下查看和使用源码，对部分主体设有限制，并非 OSI 认可的开放源代码许可。条款以 LICENSE 英文原文为准。[许可文本来源](https://github.com/the-shop/mitnc)。依赖工具和用户素材各自保留原许可。
