# 离线底图重绘

在包含 NumPy、Shapely 2 和 Pillow 的 Python 环境运行 `python generate_map.py`。脚本从本目录读取场景轮廓、铺装、树位及田径场模型数据，并从工程内读取校园地图和外围林带。

输出在 UE5/Saved/Atlas，包含一张 2048 像素总图、256 张 1024 像素分块和生成记录。确认总图和分块无误后，再把 plan.png 与整个 PlanTiles 目录复制到 Content/CampusData 及离线预览目录。更新游戏内地图需要重新打包。

底图遵循 OpenStreetMap 数据授权。见 SourceAssets/Mapping/campus.osm 和工程内《照片参考与建模范围.md》。地名绘制在游戏 QingUI.cpp 和离线地图页面的 labels 数组中，坐标单位为场景米，向上为北。平面图不表达楼层。
