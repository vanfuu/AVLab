# 研究批次断点检查 · V0.2-dev4

跨轮次恢复前，先查找已发出、已收回和已校正的记录。此命令只检查私有研究目录，不会生成图片、发送请求或改动生产项目。建议用 Python 3.12 与 Pillow。根目录的 trial.py 独立运行，和冻结工程内可能存在的同名脚本用途不同。

## 第一次使用

在仓库外准备一个独立目录。将双图保存到 input。将任务写入 requests.json，键为唯一编号，值包含按交接顺序排列的两个文件名 images、逐一对应的 SHA-256 数组 sha 和非空提示 prompt。文件名只用英文字母、数字、短横线、下划线和点。登记后保持计划内容与编码不变。

发出请求时记录 logs/编号.utc，遇到失败保留 logs/编号.fail。原片放 ai/编号.png，校正图放 final/编号.png。检查前结束写入。保留每一轮快照和对应图像，快照本身无法恢复丢失的图片。

```sh
python3 trial.py /private/run --save /private/run/before.json
python3 trial.py /private/run --previous /private/run/before.json --save /private/run/after.json
python3 trial.py /private/restored --previous /private/restored/after.json
```

| 状态 | 如何处理 |
| --- | --- |
| no_receipt | 未见回执。先查生成平台记录，避免重复发出。 |
| check_dispatch | 有发出记录，先找返回的原片。 |
| inspect_failure | 查失败记录。补跑单独登记。 |
| post_required | 已有原片，可继续校正。 |
| review_required | 原片和同尺寸校正图均在，交给人工检查。 |

提供上次快照可检查请求或已记录图像是否变动。发现输入摘要不符、原片缺失、重复 RGB、校正图缺配对或尺寸不符会中止。不同任务复用同一张原片的历史对照应在研究表中引用来源，不在新增样本目录中复制。快照以新文件保存，目标路径必须不存在，所在文件系统需支持硬链接。

仅适用于可信的本地单人目录。快照记录文件和像素摘要，不认证身份，不能识别相近视角的错图、错误灯态或同尺寸的错误校正。它不检查归档是否包含完整工程和外部依赖。生产任务继续走 [项目登记和收图流程](../README.md)。
