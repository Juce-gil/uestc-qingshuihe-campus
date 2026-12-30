# 清水河校园 · 秋日漫游

电子科技大学清水河校区的三维观光模型。可以从银杏大道出发，步行穿过西湖木栈桥，飞到钟楼上方看日落，或在图书馆与餐厅观察校园生活。使用 **Unreal Engine 5.5.4** 和 **Blender 4.5.3** 制作。

![漫游实机画面，黄昏的西湖与钟楼](docs/images/clock.jpg)

## 下载 1.5.0

| 下载 | 大小 | 解压后使用 |
| --- | ---: | --- |
| [Windows 漫游版](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.5.0/Qingshuihe-Campus-Win64-1.5.0.zip) | 635.5 MiB | 打开 Windows 文件夹中的「清水河漫游.exe」 |
| [Blender 与 UE5 完整工程](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.5.0/Qingshuihe-Campus-Creator-1.5.0.zip) | 1108.6 MiB | 含校园总场景、角色、FBX 原件和 UE 5.5.4 编辑器模块 |
| [离线画廊](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.5.0/Qingshuihe-Campus-Gallery-1.5.0.zip) | 115.6 MiB | 打开「预览」中的「校园地图.html」或「画廊.html」 |
| [SHA-256 校验清单](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/download/v1.5.0/SHA256SUMS.txt) | 304 B | 校验上述三个文件 |

[全部发布文件](https://github.com/Juce-gil/uestc-qingshuihe-campus/releases/tag/v1.5.0) · [详细操作](使用说明.md)

想直接玩，请完整解压 Win64 压缩包后运行 **Windows / 清水河漫游.exe**。若启动器无法使用，也可运行同目录的 QingCampus.exe。独立版无需安装编辑器。

## 1.5 更新

- 按 **M** 打开导览，滚轮可放大到 **32 倍**。修复了高清地图在高倍率下出现的拼接细线。图上可以拖动、展开重叠的地点、收藏常去的视点。
- 按 **C** 找到自己，按 **X** 找到所选视点。定位时至少放大到 8 倍，已经放得更大时保留倍率。按 **Enter** 才会移动人物。
- 新增西湖天鹅浮舍、雏鸟、银杏落叶、校园展陈和室内日常等 15 个机位。启动器中按 **U** 或 **I** 直接挑选新景。
- 三个时段共有 82 个固定机位、246 张实机预览和 3 张飞行图。离线地图与画廊可以互相跳转。

已在解压后的 Windows 版复测三个时段的所有地点。高清地图在五种窗口尺寸下通过接缝检查，C 和 X 在 8、16、32 倍下均通过定位测试。

![银杏大道 32 倍地图](docs/images/atlas.png)

| 西湖雏鸟 | 水岸展廊 |
| --- | --- |
| ![黑天鹅和雏鸟](docs/images/fledglings.jpg) | ![水岸展廊](docs/images/lakegallery.jpg) |
| **无线电小展厅** | **模型工作室** |
| ![展厅](docs/images/museum.jpg) | ![模型工作台](docs/images/modeldesk.jpg) |

## 校园漫游

| 操作 | 按键 |
| --- | --- |
| 移动、转向、下降和上升 | WASD、鼠标、Q 和 E |
| 慢行、巡游、加速 | Z、X、C |
| 暂停、修改设置、退出确认 | Esc |
| 导览 82 个地点、按键帮助 | M、H |
| 进入阅览区、两间研讨室、宿舍、餐厅 | F1 至 F5 |
| 自由视角下切换白昼、黄昏和夜晚 | F6、F7、F8 |
| 以原创角色「潮生」飞行 | V、B、N |
| 返回银杏大道、截图、退出确认 | Home、F9、F10 |

| 校园导览 | 漫游设置 |
| --- | --- |
| ![地图与地点预览](docs/images/map.png) | ![速度、亮度与人群](docs/images/settings.png) |

## 从源文件继续制作

本仓库包含 UE5 项目、C++ 源码、原生关卡和材质、导航数据、导入与核验脚本、启动器源码和美术预览。完整 FBX、Blender 场景与编译好的 Windows 编辑器模块随 **Creator** 发布包提供。直接下载 GitHub 自动生成的 Source code 压缩包只会取得仓库内容。

1. 需要直接编辑时，解压 Creator，打开根目录下的校园总场景或 UE5/QingCampus.uproject。
2. 从仓库编译时，使用 UE 5.5 的 Windows C++ 工具链生成工程文件并编译 QingCampusEditor 的 Development Editor 目标。地图位于 UE5/Content/Qing/Maps，使用 Day、Dusk 或 Night。
3. 要重新导入模型时，先从同版 Creator 解压对应的 SourceAssets 与 Characters 原件。[创作工程说明](UE5/创作说明.md) 列出了坐标约定、动画和验证步骤。

[地图回归记录](UE5/Validation/MapRegression15.json) · [运行检查](UE5/Validation/Runtime_1.5.json) · [Blender 检查](UE5/Validation/Blender15Check.json) · [照片与建模范围](照片参考与建模范围.md)

## 模型范围

本项目是校园观光场景。重点建筑内提供门厅、楼层和样板空间。室内连接、建筑高度、跑道分道、植被与夜景布灯含艺术推定，不能用于实地导航或工程测量。照片核对页给出来源链接和观察记录，未打包外部摄影原图。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
