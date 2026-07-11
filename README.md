# ADB 手机使用痕迹查看器

通过 ADB 读取 Android 设备的应用使用统计数据，Web 界面展示。

## 功能

- 📊 应用使用时长、打开次数、最后使用时间
- 🕐 时间筛选（今天/昨天/最近7天/本月/自定义日期）
- 🔍 应用搜索
- 📱 最近活动记录
- 📥 导出 CSV 数据
- 🏷️ 常见应用中文名自动识别

## 前提条件

1. **Python 3.8+** 已安装
2. **ADB** 已安装并在 PATH 中
3. 手机已开启 **USB 调试**
4. 手机通过 USB 连接电脑

## 安装

```bash
# 克隆仓库
git clone https://github.com/HiPing-20/adb-usage-tracker.git
cd adb-usage-tracker

# 安装依赖
pip install flask
```

## 使用

```bash
python app.py
```

浏览器访问 http://localhost:5001

**工作流程：**
1. 手机正常使用（不需要一直连电脑）
2. 想查看使用痕迹时，USB 连接电脑
3. 启动程序，浏览器访问即可

> Android 系统会自动记录应用使用统计（UsageStats），存储在手机中。本工具通过 ADB 读取这些历史数据。

## 添加更多应用名映射

编辑 `app.py` 中的 `APP_NAMES` 字典，添加包名 → 中文名的映射：

```python
APP_NAMES = {
    'com.example.app': '应用名称',
    # ...
}
```

## 技术栈

- **后端：** Python + Flask
- **数据源：** Android `dumpsys usagestats`（ADB）
- **前端：** 原生 HTML/CSS/JS

## License

[MIT](LICENSE)