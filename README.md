# 清水河校园 · 秋日漫游

电子科技大学清水河校区的三维观光模型。可以从银杏大道出发，步行穿过西湖木栈桥，飞到钟楼上方看日落，或在图书馆与餐厅观察校园生活。使用 **Unreal Engine 5.5.4** 和 **Blender 4.5.3** 制作。

![漫游实机画面，黄昏的西湖与钟楼](docs/images/clock.jpg)

## 下载 1.4.0

| 下载 | 大小 | 使用方式 |
| --- | ---: | --- |
| [Windows 漫游版](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.4.0/Qingshuihe-Campus-Win64-1.4.0.zip) | 580.4 MiB | 解压后打开 Windows 文件夹中的「清水河漫游.exe」 |
| [Blender 与 UE5 完整工程](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.4.0/Qingshuihe-Campus-Creator-1.4.0.zip) | 964.3 MiB | 含校园总场景、角色、FBX 原件和 UE 5.5.4 编辑器模块 |
| [离线画廊](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.4.0/Qingshuihe-Campus-Gallery-1.4.0.zip) | 81.7 MiB | 解压后打开「预览」里的「画廊.html」或「实景核对.html」 |

[全部发布文件](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/tag/v1.4.0) · [SHA-256 校验值](SHA256SUMS.txt) · [详细操作](使用说明.md)

在 Windows 上运行时，请先完整解压 Win64 压缩包，再打开 **Windows / 清水河漫游.exe**。如果启动器无法使用，可直接运行同目录的 QingCampus.exe。独立版无需启动 Epic 或虚幻编辑器。

| 银杏大道 | 西湖木栈桥 |
| --- | --- |
| ![林荫道上的行人](docs/images/walkers.jpg) | ![黄昏时的木栈桥](docs/images/westwalk.jpg) |
| **主楼夜景** | **运动中心** |
| ![主楼旗台与花篱](docs/images/flagcourt.jpg) | ![体育馆和田径场](docs/images/sports.jpg) |
| **图书馆阅览区** | **西湖浅滩** |
| ![图书馆内的读者](docs/images/commons.jpg) | ![荷丛中的白鹭](docs/images/egret.jpg) |

## 校园漫游

| 操作 | 按键 |
| --- | --- |
| 移动、转向、下降和上升 | WASD、鼠标、Q 和 E |
| 慢行、巡游、加速 | Z、X、C |
| 暂停、修改设置、退出确认 | Esc |
| 导览 67 个地点、按键帮助 | M、H |
| 进入阅览区、两间研讨室、宿舍、餐厅 | F1 至 F5 |
| 自由视角下切换白昼、黄昏和夜晚 | F6、F7、F8 |
| 以原创角色「潮生」飞行 | V、B、N |
| 返回银杏大道、截图、退出确认 | Home、F9、F10 |

| 校园导览 | 漫游设置 |
| --- | --- |
| ![地图与地点预览](docs/images/map.png) | ![速度、亮度与人群](docs/images/settings.png) |

### 这一版有什么变化

- 依据 [20 张公开实景照片](照片核对/清水河校区20张照片核对.md) 复查地图和外观。[逐项修补记录](照片核对/1.4修补对照.md) 列出改动、保留项和待核位置。
- 新建或细化体育馆曲面屋盖、两处田径场、西湖木桥、红光右支渠、银杏大道桥下水面、主楼旗台、时间广场、图书馆前庭和湿地。
- 58 条行走路线，八种造型，四种动作。常规档安排 174 人行走、18 人驻足、16 人就座。路人总量可在 0、70、208、300 四档间调整，按距离显示。
- 新增 20 处机位。离线画廊含 201 张固定机位图及三张飞行图。按 J 筛选新增机位，按 C 比较时段。

## 从源文件继续制作

本仓库包含 UE5 项目、C++ 源码、原生关卡和材质、导航数据、导入与核验脚本、启动器源码和美术预览。完整 FBX、Blender 场景与编译好的 Windows 编辑器模块随 **Creator** 发布包提供。直接下载 GitHub 自动生成的 Source code 压缩包只会取得仓库内容。

1. 需要直接编辑时，解压 Creator，打开根目录下的校园总场景或 UE5/QingCampus.uproject。
2. 从仓库编译时，使用 UE 5.5 的 Windows C++ 工具链生成工程文件并编译 QingCampusEditor 的 Development Editor 目标。地图位于 UE5/Content/Qing/Maps，使用 Day、Dusk 或 Night。
3. 要重新导入模型时，先从同版 Creator 解压对应的 SourceAssets 与 Characters 原件。[创作工程说明](UE5/创作说明.md) 列出了坐标约定、动画和验证步骤。

[运行检查](UE5/Validation/Runtime_1.4.json) · [Blender 检查](UE5/Validation/Complete14.json) · [照片与建模范围](照片参考与建模范围.md)

## 模型范围

本项目是校园观光场景。重点建筑内提供门厅、楼层和样板空间。室内连接、建筑高度、跑道分道、植被与夜景布灯含艺术推定，不能用于实地导航或工程测量。照片核对页给出来源链接和观察记录，未打包外部摄影原图。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
