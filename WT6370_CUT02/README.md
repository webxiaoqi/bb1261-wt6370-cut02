# 风力发电机自动装配

> 本目录是 CUT02 的公开技术副本。仅下载 Git 仓库会缺少帧序列和气流缓存。完整复现请在仓库上级说明指定的位置运行 fetch.py，或解压同一 Release 内的全部 ZIP 到同一目录。签署文件不在公开材料内。

**林记　·　BB-1261　·　6370　·　CUT02**  
[观看 1080p 成片](07_output/WT6370_CUT02_1080p24.mp4)　·　[低码率预览](08_preview/CUT02_review.mp4)　·　[打开剪辑工程](05_edit/WT6370_CUT02.blend)　·　[分镜表](shotlist.csv)　·　[逐帧来源](05_edit/frame_map.csv)

成片 28 秒，1920 × 1080，24 帧/秒，共 672 帧，无声。解压整个文件夹，保留目录之间的相对位置。使用 Blender 5.3.1。要看装配机构和运动曲线，先开 [WT6370.blend](01_project/WT6370.blend)。要看成片剪辑，打开 [WT6370_CUT02.blend](05_edit/WT6370_CUT02.blend)，按 Home 查看整条时间线。直接查看或渲染工程无需安装插件或自动执行脚本。

## 从成片定位到三维工程

四个三维文件各有一台带关键帧的相机。装配全程保留一条连续运动的相机路径，剪辑使用其中四段，另外插入地脚接触、穿轴特写、叶轮气流三段。剪辑工程有七段、六个切点。下表帧号从 1 开始，包含首尾。

| 段 | 成片帧 | 动作与三维源帧 | 核对画面 |
| --- | --- | --- | --- |
| 01 | 1–22 | 底板沿螺杆下落。装配 1–22 | [小样](08_preview/shots/S01.mp4) · [联系表](08_preview/shots/S01.png) · [复渲](08_preview/shots/S01_check.png) |
| 02 | 23–78 | 16 个垫片与 16 只螺母依次落座。刚体 4、6、…、114 | [小样](08_preview/shots/S02.mp4) · [联系表](08_preview/shots/S02.png) · [复渲](08_preview/shots/S02_check.png) |
| 03 | 79–316 | 沿塔段上移，机舱、发电机、齿轮箱与支承装入。装配 79–316 | [小样](08_preview/shots/S03.mp4) · [联系表](08_preview/shots/S03.png) · [复渲](08_preview/shots/S03_check.png) |
| 04 | 317–349 | 主轴穿入支承。穿轴特写 317–349 | [小样](08_preview/shots/S04.mp4) · [联系表](08_preview/shots/S04.png) · [复渲](08_preview/shots/S04_check.png) |
| 05 | 350–552 | 机舱闭合，轮毂、叶根、叶片和整流罩到位。装配 350–552 | [小样](08_preview/shots/S05.mp4) · [联系表](08_preview/shots/S05.png) · [复渲](08_preview/shots/S05_check.png) |
| 06 | 553–636 | 示踪气体经过转动的叶轮。气流 1–84 | [小样](08_preview/shots/S06.mp4) · [联系表](08_preview/shots/S06.png) · [复渲](08_preview/shots/S06_check.png) |
| 07 | 637–672 | 回到整机，主轴与风轮同步转动。装配 637–672 | [小样](08_preview/shots/S07.mp4) · [联系表](08_preview/shots/S07.png) · [复渲](08_preview/shots/S07_check.png) |

每张联系表依次列出首、中、尾三帧。同帧复渲图上排来自完整合片，下排是另开 Blender 后重渲的相同三帧。对应的无损图可在 04_render/edit/S01 至 S07 逐帧查看。文件名沿用全片帧号。七段合计 499 帧装配、56 帧刚体、33 帧轴特写、84 帧气流。

## 分辨率和剪辑方法

四组三维源图和合片图均为 1920 × 1080 的 RGB 16 位 PNG。装配使用既有的原生 1080p 序列。地脚、气流和穿轴段都由三维场景重新出图。三维工程使用 Cycles、AgX 和 Medium High Contrast。剪辑工程按 sRGB 读取显示图，以 Standard 输出，关闭抖动与代理。所有图像条带的缩放为 1，平移为 0。只有低码率预览、联系表和检查用示意图缩小了尺寸。

| 工程 | 逐帧目录 | 完整源范围 | Cycles 采样 |
| --- | --- | --- | --- |
| [连续装配](01_project/WT6370.blend) | 04_render/shot_01 | 1–672 | 16 |
| [地脚落座](01_project/A_Anchor_seating.blend) | 04_render/A | 1–120 | 12 |
| [叶轮气流](01_project/B_Rotor_flow.blend) | 04_render/B | 1–120 | 10 |
| [穿轴特写](01_project/C_Shaft_detail.blend) | 04_render/shaft | 317–349 | 16 |

特写工程沿用装配机构与同一时段的运镜，在 2880 × 1620 的画幅上设置渲染区域。像素横向范围为 [0, 1920)，纵向为 [270, 1350)。保持“渲染区域”和“裁切到渲染区域”开启，按 F12 可从三维几何直接得到 1920 × 1080 的特写。第 02 段将偶数帧按两倍速度剪入，完整源图保留原速。第 06 段的转角与装配源的第 553–636 帧逐帧对应。

## 原生工程和缓存

**装配**　[WT6370.blend](01_project/WT6370.blend) 保留完整的连续相机路径、60 个装配节点、DRIVE 骨及主轴和轮毂驱动。控制曲线保持零件顺序与轴向配合。几何配合的测量数据在 [轴孔接触表](08_preview/checks/R05/contact.csv)、[角度表](08_preview/checks/R05/rotation.csv)、[剖面图](08_preview/checks/R05/shaft_section.png)。这些是几何量。碰撞解算范围见下方刚体工程。

**刚体**　[A_Anchor_seating.blend](01_project/A_Anchor_seating.blend) 使用 Bullet。底板和 16 根导向螺杆为被动件，32 个活动件各使用 6 个简化承压面。导向滑轨只约束侧移和转动，竖向没有终点或电机。重力加速度约 9.81 米/秒²，每帧 32 子步，求解器 48 次迭代。刚体世界在工程内保存 1–120 帧缓存。第 107 帧起所有接触间隙绝对值小于 0.05 毫米，成片包含第 108、110、112、114 帧。演示垂直落座，未模拟螺纹和预紧力。[参数](02_assets/rigid_body.csv) · [导轨](02_assets/A_sliders.csv) · [撤去底板试验](08_preview/checks/A_counterfactual.csv) · [重算结果](08_preview/checks/A_rebake.json)

**气流**　[B_Rotor_flow.blend](01_project/B_Rotor_flow.blend) 使用 Mantaflow 气体域，112 × 112 × 112 网格、七条入口、三片运动叶片、整流罩以及机舱和塔筒的简化边界。相对路径 03_cache/air 中包含 120 个 OpenVDB 和 120 个对应配置。上游用青色，下游用琥珀色，色彩只区分位置。给定叶轮运动影响气流，没有反向求解扭矩和功率。仅关闭叶片和整流罩碰撞，保留机舱和塔筒，得到一组对照。气流第 60 帧即合片第 612 帧，有 208,619 个体素的绝对密度差大于 0.0001。[气体参数](02_assets/fluid.csv) · [逐帧转角](02_assets/source_motion.csv) · [离线对照](08_preview/checks/气流对照.html) · [120 帧对照表](08_preview/checks/B_comparison.csv)

## 传动骨在哪里，怎样复核

在装配场景 WT6370.blend 或气流场景 B_Rotor_flow.blend 的大纲视图搜索 RIG | Drive。切换姿态模式，选中唯一的根骨 DRIVE。在曲线编辑器中打开动作 RIG | DriveAction，查看 Y 欧拉旋转。此骨无父骨，旋转模式 XYZ，位置、缩放、X 与 Z 旋转均锁定。刚性机械零件由对象层级与驱动器带动，无蒙皮形变。地脚场景的活动件由刚体求解，不使用传动骨。

- 骨骼局部 Y 旋转只用一条贝塞尔曲线。装配源第 552、600、672 帧的设计值依次为 0°、86.25°、345°。气流源对应第 0、48、120 帧。第 0 帧是起始边界关键帧，气体缓存与画面从第 1 帧开始。
- 两个原生 AVERAGE 驱动器均以 SINGLE_PROP 读取 pose.bones["DRIVE"].rotation_euler[1]。一路由 Main drive 带动 Drive shaft。另一路由 Rotor carrier 带动 Hub core、Spinner 和 Pitch axis 1–3，每个变桨轴下各有一片 Aerofoil。
- 用出厂偏好打开装配源与气流源，分别读取 121 帧和 120 帧。两路驱动角相对控制骨的最大差值小于 0.00000006 弧度。两工程对应的 120 个转子角逐帧一致。
- 独立测试仅在内存里暂时停用该旋转曲线，将装配源第 600 帧和气流源第 48 帧的骨角从约 86.25° 调到 96.25°。两个工程各检查 11 个对象，包含主轴、轮毂、三个变桨轴和三片叶片。每个对象世界姿态均改变约 10°，最大角度误差小于 0.00011°。测试结束不保存工程，未重新烘焙或替换气流缓存。实际调整转角后需要重算气流并重渲相关帧，剪辑不会自行替换源图。

[骨骼与对象复核](08_preview/checks/drive_probe.json) · [逐帧角度](08_preview/checks/drive_motion.csv) · [复测脚本](05_edit/audit_drive.py)

~~~text
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P 05_edit/audit_drive.py -- . ../drive-test
~~~

原始模拟和对照试验的物理设置保留。此次提高的是相机出图分辨率，气体网格和时间步长均保持原值。已核对 120 帧气体密度数据，并在新副本中清除刚体缓存重算，3,840 条位置记录一致。[求解与复查范围](08_preview/checks/simulation_check.json) · [来源文件校验](02_assets/original_files.csv)

## 怎样复查交付图

1. 在 [逐帧表](05_edit/frame_map.csv) 中按成片帧号找到对应场景、源帧号、输入文件和输出文件。打开场景，输入源帧号，按 F12，可检查三维渲染。修改后先更新对应的源图，再输出剪辑。改动转子轨迹、碰撞边界或求解参数时要重新烘焙。
2. 本机独立目录重建时，只复制五份 .blend、120 份气体 OpenVDB 和 120 份配置。起始目录没有 PNG 或视频。先从装配场景渲染第 11、197、451、654 帧，从刚体、特写、气流场景分别渲染第 58、333、42 帧，再让剪辑工程只读取这七张新图，输出合片的第 11、50、197、333、451、594、654 帧。[重建记录](08_preview/checks/clean_run.json) 中，七张三维源图和七张合片图的 16 位 RGB 像素均与对应序列一致。这项复核在同一台制作机完成，未在第二台实体电脑上复测本版。
3. 重开剪辑工程复渲每段首、中、尾，共 21 帧，逐帧 RGB16 比对一致。[同帧记录](08_preview/checks/seven_sections.json) · [工程设置](08_preview/checks/project_check.json)。另将 672 帧合片 PNG 与对应的三维源图逐通道比对，所有通道的最大绝对差为 1 级，16 位通道满值为 65535。[逐帧记录](08_preview/checks/edit_match.csv) · [合片检查](08_preview/checks/edit_match.json)
4. 成片使用 H.264、BT.709、恒定 24 帧/秒。FFmpeg 仅用于媒体编码和检查，工程无外部剪辑软件、第三方字体或声音依赖。[视频检查](08_preview/checks/edit_media.json) · [编码清单](08_preview/checks/encoding.json)

### 可选的命令行复测

以下命令均以本目录为起点。先在副本中操作，给每项测试指定新的输出路径。可将 blender 替换为本机可执行文件位置。查看成片和工程时不必执行命令。

~~~text
python 05_edit/verify_files.py
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P 05_edit/audit_native.py -- . ../native-check.json
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -t 8 -P 05_edit/replay_from_scenes.py -- . ../review-seven
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P 05_edit/render_native.py -- . ../source-check A:58,shaft:333,B:42,R:654
blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P 05_edit/render_edit.py -- . ../edit-check 22,23,78,79,316,317,349,350,552,553,636,637
python 05_edit/encode.py ../encoded
~~~

第一条只需 Python 3.10 以上和标准库。最后一条还需 FFmpeg 和 ffprobe。render_edit.py 的帧号参数换成 all 可按分镜导出完整序列。Blender 交互界面直接渲染视频剪辑时默认路径为 //../04_render/edit/f_。命令行脚本按段建立 S01–S07 子目录。在 Blender 中编辑后请指定新的输出目录，避免已有的图被跳过。

若要重烘焙，可运行 01_project/recipes/rebake.py，参数依次为当前根目录、工程外的全新目录以及 A 或 B。重算气流对照时在 B 后另加 --control。01_project/recipes 中保留了早期创建仿真的脚本，它们包含当时的预览分辨率。set_native_output.py 记录本版相机与分辨率设置。复渲本版时直接使用随附的 .blend 和 render_native.py 即可。

[创作与权属](02_assets/rights/创作与权属.md)　·　[三维与剪辑来源](02_assets/sources.csv)　·　[工程及授权清单](manifest.json)　·　[文件校验值](SHA256SUMS.txt)

签署附件和签收记录单独核对。原版签署页仅适用于其原有范围，本目录没有嵌入个人签名。
