#!/usr/bin/env python3
"""ADB 手机使用痕迹查看器 - 通过ADB读取Android设备的应用使用统计"""
import subprocess
import re
from datetime import datetime
from collections import defaultdict
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# 常用应用包名 → 中文名映射（可自行扩展）
APP_NAMES = {
    # 社交通讯
    'com.tencent.mm': '微信',
    'com.tencent.mobileqq': 'QQ',
    'com.tencent.wework': '企业微信',
    'com.alibaba.android.rimet': '钉钉',
    'org.telegram.messenger': 'Telegram',
    'com.whatsapp': 'WhatsApp',
    'com.facebook.katana': 'Facebook',
    'com.instagram.android': 'Instagram',
    'com.twitter.android': 'X (Twitter)',
    # 短视频
    'com.ss.android.ugc.aweme': '抖音',
    'com.kuaishou.nebula': '快手',
    # 购物
    'com.taobao.taobao': '淘宝',
    'com.jingdong.app.mall': '京东',
    'com.xunmeng.pinduoduo': '拼多多',
    'com.eg.android.AlipayGphone': '支付宝',
    # 出行地图
    'com.autonavi.minimap': '高德地图',
    'com.baidu.BaiduMap': '百度地图',
    'com.didi.passenger': '滴滴出行',
    # 生活服务
    'com.meituan': '美团',
    'com.sankuai.meituan.takeoutnew': '美团外卖',
    # 视频音乐
    'tv.danmaku.bili': '哔哩哔哩',
    'com.tencent.qqmusic': 'QQ音乐',
    'com.netease.cloudmusic': '网易云音乐',
    'com.youku.phone': '优酷',
    'com.iqiyi.client': '爱奇艺',
    'com.tencent.qqlive': '腾讯视频',
    'com.google.android.youtube': 'YouTube',
    'com.spotify.music': 'Spotify',
    'com.netflix.mediaclient': 'Netflix',
    # 新闻资讯
    'com.tencent.news': '腾讯新闻',
    'com.ss.android.article.news': '今日头条',
    'com.sina.weibo': '微博',
    'com.zhihu.android': '知乎',
    # 求职
    'com.hpbr.bosszhipin': 'BOSS直聘',
    'com.zhaopin.social': '智联招聘',
    'com.job.android': '前程无忧',
    # 浏览器
    'com.android.chrome': 'Chrome',
    'mark.via': 'Via浏览器',
    'com.android.browser': '系统浏览器',
    # 工具
    'com.openai.chatgpt': 'ChatGPT',
    'com.github.android': 'GitHub',
    'cn.wps.moffice_eng': 'WPS Office',
    'com.microsoft.office.outlook': 'Outlook',
    'com.tencent.androidqqmail': 'QQ邮箱',
    'com.google.android.inputmethod.latin': 'Gboard输入法',
    'bin.mt.plus': 'MT管理器',
    # 旅行
    'ctrip.android.view': '携程',
    # 金融
    'com.chinamworld.main': '中信银行',
    # 系统应用
    'com.miui.gallery': '相册',
    'com.android.settings': '设置',
    'com.android.contacts': '联系人',
    'com.android.mms': '短信',
    'com.android.phone': '电话',
    'com.android.camera': '相机',
    'com.android.fileexplorer': '文件管理',
    'com.android.calendar': '日历',
    'com.android.deskclock': '时钟',
    'com.android.vending': 'Google Play',
    'com.miui.securitycenter': '安全中心',
    'com.android.permissioncontroller': '权限管理',
    'com.android.intentresolver': '分享面板',
}


def run_adb(cmd):
    """执行ADB命令"""
    try:
        result = subprocess.run(
            ['adb'] + cmd.split(),
            capture_output=True, text=True, timeout=30
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except Exception:
        return None


def check_device():
    """检查ADB设备连接状态"""
    output = run_adb("devices")
    if not output:
        return None
    for line in output.splitlines():
        if '\tdevice' in line:
            return line.split('\t')[0]
    return None


def get_device_info():
    """获取设备基本信息"""
    device = check_device()
    if not device:
        return None
    info = {'serial': device}
    for key, prop in {
        'model': 'ro.product.model',
        'brand': 'ro.product.brand',
        'version': 'ro.build.version.release'
    }.items():
        info[key] = run_adb(f"shell getprop {prop}") or '未知'
    return info


def get_app_name(package):
    """获取应用中文名，未知应用返回包名最后一段"""
    if package in APP_NAMES:
        return APP_NAMES[package]
    parts = package.split('.')
    return parts[-1] if len(parts) > 1 else package


def get_usage_stats(start_date=None, end_date=None):
    """解析 Android UsageStats，获取应用使用统计"""
    device = check_device()
    if not device:
        return []

    output = run_adb("shell dumpsys usagestats")
    if not output:
        return []

    apps = defaultdict(lambda: {
        'package': '', 'open_count': 0, 'total_duration': 0,
        'last_used': None, 'last_used_ts': 0, 'events': []
    })

    for line in output.splitlines():
        line = line.strip()
        if 'type=' not in line or 'package=' not in line:
            continue

        time_match = re.search(r'time="([^"]+)"', line)
        type_match = re.search(r'type=(\w+)', line)
        pkg_match = re.search(r'package=([^\s]+)', line)

        if not (time_match and type_match and pkg_match):
            continue

        time_str = time_match.group(1)
        event_type = type_match.group(1)
        package = pkg_match.group(1)

        # 跳过系统桌面和通知栏
        if package in ('com.android.systemui', 'com.miui.home',
                       'com.android.launcher', 'com.miui.home.launcher'):
            continue

        try:
            dt = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
            ts = dt.timestamp()
        except ValueError:
            continue

        # 时间范围过滤
        if start_date and ts < start_date:
            continue
        if end_date and ts > end_date:
            continue

        app = apps[package]
        app['package'] = package
        app['events'].append({'type': event_type, 'time': ts})

        if ts > app['last_used_ts']:
            app['last_used_ts'] = ts
            app['last_used'] = dt.strftime('%Y-%m-%d %H:%M')

    result = []
    for package, app in apps.items():
        if not app['events']:
            continue

        app['events'].sort(key=lambda x: x['time'])

        open_count = 0
        total_duration = 0
        last_resume_time = None

        for event in app['events']:
            if event['type'] == 'ACTIVITY_RESUMED':
                open_count += 1
                last_resume_time = event['time']
            elif event['type'] in ('ACTIVITY_PAUSED', 'ACTIVITY_STOPPED'):
                if last_resume_time:
                    duration = event['time'] - last_resume_time
                    if 0 < duration < 7200:  # 忽略超过2小时的单次使用
                        total_duration += duration
                    last_resume_time = None

        if open_count > 0:
            if total_duration >= 3600:
                duration_str = f"{int(total_duration // 3600)}小时{int((total_duration % 3600) // 60)}分钟"
            elif total_duration >= 60:
                duration_str = f"{int(total_duration // 60)}分钟{int(total_duration % 60)}秒"
            else:
                duration_str = f"{int(total_duration)}秒"

            result.append({
                'package': package,
                'name': get_app_name(package),
                'open_count': open_count,
                'total_duration': int(total_duration),
                'duration_str': duration_str,
                'last_used': app['last_used'] or '未知'
            })

    result.sort(key=lambda x: x['total_duration'], reverse=True)
    return result


# === 路由 ===

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/device')
def api_device():
    info = get_device_info()
    return jsonify({'success': info is not None, 'data': info})


@app.route('/api/usage')
def api_usage():
    start_str = request.args.get('start', '')
    end_str = request.args.get('end', '')

    start_ts = None
    end_ts = None

    if start_str:
        try:
            start_ts = datetime.strptime(start_str, '%Y-%m-%d').timestamp()
        except ValueError:
            pass

    if end_str:
        try:
            end_ts = datetime.strptime(end_str, '%Y-%m-%d').replace(
                hour=23, minute=59, second=59).timestamp()
        except ValueError:
            pass

    stats = get_usage_stats(start_ts, end_ts)
    return jsonify({'success': True, 'data': stats})


@app.route('/api/activities')
def api_activities():
    stats = get_usage_stats()
    activities = sorted(stats, key=lambda x: x['last_used'], reverse=True)
    return jsonify({'success': True, 'data': activities[:20]})


if __name__ == '__main__':
    print("=" * 50)
    print("  ADB 手机使用痕迹查看器")
    print("  访问: http://localhost:5001")
    print("=" * 50)

    device = check_device()
    if device:
        print(f"\n✓ 设备已连接: {device}\n")
    else:
        print("\n✗ 未检测到设备，请检查USB连接和ADB调试授权\n")

    app.run(debug=False, host='0.0.0.0', port=5001)