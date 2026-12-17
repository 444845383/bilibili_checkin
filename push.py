import requests
from datetime import datetime, timedelta, timezone
from loguru import logger

def format_level_text(user_info):
    """格式化等级信息: Lv.X（当前经验/升级经验）；满级显示 Lv.X（当前经验，已满级）；
    无等级数据返回 None"""
    level_info = (user_info or {}).get('level_info') or {}
    current_level = level_info.get('current_level')
    if current_level is None:
        return None
    current_exp = level_info.get('current_exp', 0)
    next_exp = level_info.get('next_exp', 0)
    try:
        current_exp, next_exp = int(current_exp or 0), int(next_exp or 0)
    except (TypeError, ValueError):
        current_exp = int(current_exp or 0); next_exp = 0
    if next_exp > current_exp:
        return f"Lv.{current_level}（{current_exp}/{next_exp}）"
    if int(current_level) >= 6:
        return f"Lv.{current_level}（{current_exp}，已满级）"
    return f"Lv.{current_level}（{current_exp}）"

def format_push_message(all_results):
    content = ["### Bilibili 任务报告\n"]
    
    for result in all_results:
        user_info = result.get('user_info')
        if user_info:
            account_name = user_info.get('uname') or f"账号 {result['account_index']}"
            content.append(f"--- \n#### 账号: {account_name}")
        else:
            account_name = f"账号 {result['account_index']}"
            content.append(f"--- \n#### {account_name}")

        for name, (success, message) in result['tasks'].items():
            status_icon = "✅" if success else "❌"
            reason = f" - {message}" if message else ""
            content.append(f"- **{name}**: {status_icon}{reason}")
            
        if user_info:
            level_text = format_level_text(user_info)
            if level_text:
                content.append(f"- **当前等级**: {level_text}")
            content.append(f"- **硬币余额**: {user_info.get('money', '未知')}")
    
    beijing_time = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
    content.append(f"\n> 报告时间: {beijing_time}")
    
    return "\n".join(content)

def send_to_pushplus(token, title, content):
    url = "http://www.pushplus.plus/send"
    data = {"token": token, "title": title, "content": content, "template": "markdown"}
    try:
        res = requests.post(url, json=data)
        if res.json().get('code') == 200:
            logger.info('PushPlus 推送成功！')
        else:
            logger.error(f'PushPlus 推送失败: {res.json().get("msg", "未知错误")}')
    except Exception as e:
        logger.error(f'PushPlus 推送异常: {e}')