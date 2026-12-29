# 风力发电机自动装配 · CUT02

**BB-1261　|　订单 #6370　|　林记　|　Blender 5.3.1**

[下载 1080p 成片](https://raw.githubusercontent.com/webxiaoqi/bb1261-wt6370-cut02/cut02-public.1/WT6370_CUT02/07_output/WT6370_CUT02_1080p24.mp4)　·　[轻量预览](https://raw.githubusercontent.com/webxiaoqi/bb1261-wt6370-cut02/cut02-public.1/WT6370_CUT02/08_preview/CUT02_review.mp4)　·　[完整工程下载](https://github.com/webxiaoqi/bb1261-wt6370-cut02/releases/tag/cut02-public.1)　·　[七段分镜、操作和复渲方法](WT6370_CUT02/README.md)

![风力发电机装配完成，主轴与叶轮同步试转](WT6370_CUT02/08_preview/shots/S07.png)

成片长 28 秒，共 672 帧，1920 × 1080，24 fps，H.264，无声。计价时长为 672 ÷ 24 = 28 秒，按 25 元/秒合计 700 元。重渲和验证材料均不另计时。

## 下载与打开

**只看视频或查看模型**　点击上面的成片或预览。五个可编辑的 Blender 文件、Sculta 零件、脚本和说明已直接放进仓库。所有路径均以 [WT6370_CUT02](WT6370_CUT02) 为工程根目录。

**完整复现**　气流缓存和逐帧图保存在同一仓库的 [Release](https://github.com/webxiaoqi/bb1261-wt6370-cut02/releases/tag/cut02-public.1)。仅点 Code → Download ZIP 或只克隆 Git 会缺少这两类文件。推荐下载[此版本的源代码 ZIP](https://github.com/webxiaoqi/bb1261-wt6370-cut02/archive/refs/tags/cut02-public.1.zip)，解压后在含 `fetch.py` 的目录运行下面一行。需要 Python 3.10 或更新版本，无第三方依赖，无需账号。下载约 9.3 GiB，预留 12 GiB 可用空间。

~~~text
python fetch.py
~~~

程序依次获取 109 个普通 ZIP，核对 SHA-256，恢复 2,049 个文件，自动执行完整性检查。断网可以重试同一命令，已验证的工程文件不会被覆盖。如果目标目录有自己改过的文件，请指定全新的输出位置，例如 `python fetch.py --dest ./restore`。指定 `--keep` 时会留下下载的 ZIP，需多留约 10 GiB。

**离线方法**　下载 [清单](RELEASE.json) 中全部 WT6370- 开头的 ZIP，放入同一个文件夹。运行 `python fetch.py --local ./packages`，把 packages 替换为该文件夹。也可以将所有 ZIP 各自解压到同一个上级目录，合并同名文件夹，保持 WT6370_CUT02 下八个子目录的相对位置。00 为工程与成片，01 为缓存，02–05 为四组三维源帧，06 为剪辑输出帧。每个 ZIP 都能单独解压。

| 核对内容 | 入口 |
| --- | --- |
| 装配、骨骼、主轴与 3 片叶片的联动 | [主工程](WT6370_CUT02/01_project/WT6370.blend) · [驱动检查](WT6370_CUT02/08_preview/checks/drive_probe.json) |
| 32 个垫片及螺母的刚体落座 | [Bullet 工程](WT6370_CUT02/01_project/A_Anchor_seating.blend) · [刚体参数](WT6370_CUT02/02_assets/rigid_body.csv) |
| 叶轮示踪气流与穿轴特写 | [Mantaflow 工程](WT6370_CUT02/01_project/B_Rotor_flow.blend) · [特写工程](WT6370_CUT02/01_project/C_Shaft_detail.blend) |
| 原生剪辑、672 帧映射、分镜时长 | [剪辑工程](WT6370_CUT02/05_edit/WT6370_CUT02.blend) · [映射表](WT6370_CUT02/05_edit/frame_map.csv) · [分镜表](WT6370_CUT02/shotlist.csv) |
| 成片及逐镜预览、同帧核对图 | [07_output](WT6370_CUT02/07_output) · [08_preview/shots](WT6370_CUT02/08_preview/shots) |
| 渲染设置、来源、权属和第三方清单 | [工程清单](WT6370_CUT02/manifest.json) · [权属与工具](WT6370_CUT02/02_assets/rights) |
| 全部文件、缓存和图像的定位与摘要 | [相对路径与 SHA-256](WT6370_CUT02/SHA256SUMS.txt) · [ZIP 对照表](FILES.md) |

## 复核记录

在还原后的 WT6370_CUT02 目录执行。Blender 命令中的 blender 可替换为 5.3.1 可执行文件的完整路径。输出目录请放在工程之外。

~~~text
python 05_edit/verify_files.py
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P 05_edit/audit_native.py -- . ../native-check.json
blender -b --factory-startup --disable-autoexec -t 6 --python-exit-code 2 -P 05_edit/render_edit.py -- . ../compare 1,22,23,78,79,316,317,349,350,552,553,636,637,672
~~~

~~~text
PASS 2048 files and 10068409266 bytes match the ledger. 7 shots, 672 timeline frames, 1617 PNGs, 5 Blender files. Extra local files are ignored.
CUT_RENDERED 14 matched 672 mapped sources, no missing frames, no overlap
~~~

- [五个工程的重开检查](verification/native_public.json)核对了源文件设置、刚体缓存、外部依赖和剪辑引用。镜头 1–7 首尾共 14 帧，复渲后按 16 位 RGB 比较，最大通道差为 0。[逐帧结果](verification/vse14.json)
- 这是 CUT02 的公开技术副本。清理了五个工程内的本机路径，剪辑工程按原逐帧映射重建，更新了说明和校验记录。经原始技术包逐项对照，[2,038 项文件内容不变](verification/comparison.json)，包括所有源帧、合片帧、气流缓存和成片。历史记录中的旧摘要仅供追溯，核对此副本请使用当前清单。
- 复测使用独立路径和出厂设置。该版未宣称已另换一台实体电脑实测。气流和刚体为动画演示，未作工程载荷或风机性能认证。

成片 SHA-256 为 `2774a33fd7007dabe6cf67b1737011842b3ef1ec997a51c416821e6d165093f3`。本版 SHA256SUMS.txt 的 SHA-256 为 `ab7717c92b9e1c5e4c09b4438e944482a6f98f2b9f1c86630d026dba194c5326`。

签名、个人资料和合同附件仅由原订单双方私下核对。原签署页对应原始技术包，公开副本使用独立摘要。著作权及约定使用范围按原订单与双方签署的文件执行。
