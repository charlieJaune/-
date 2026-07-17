# -*- coding: utf-8 -*-
"""
Created on Fri Jul 17 08:58:34 2026

@author: 毛开心1
"""
# -*- coding: utf-8 -*-
"""
第5章数据清洗、去重、日期格式化、舆情评分系统
基于已爬取的东方财富新闻表 eastmoney_news
"""

import pymysql
import re
import time
from datetime import datetime

# ---------- MySQL 配置（与之前一致）----------
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',          
    'database': 'tushare_news',   
    'charset': 'utf8mb4'
}
# --------------------------------------------

# 1. 连接数据库
conn = pymysql.connect(**MYSQL_CONFIG)
cursor = conn.cursor()

# 2. 检查并添加 score 列（如果不存在）
cursor.execute("""
    SELECT COUNT(*) FROM information_schema.columns 
    WHERE table_schema = 'tushare_news' AND table_name = 'eastmoney_news' AND column_name = 'score'
""")
if cursor.fetchone()[0] == 0:
    cursor.execute("ALTER TABLE eastmoney_news ADD COLUMN score INT DEFAULT 100")
    print("✅ 已添加 score 列（默认100）")
conn.commit()

# 3. 读取所有记录（按 id 升序，方便后续更新）
cursor.execute("SELECT id, title, pub_time, content FROM eastmoney_news ORDER BY id")
rows = cursor.fetchall()
print(f"📊 共读取 {len(rows)} 条记录")

# 4. 定义负面词列表（可根据需要扩充）
negative_keywords = ['违约', '诉讼', '兑付', '风险', '下跌', '亏损', '停牌', '跌停', '负面', '质疑', '调查', '处罚', '罚款']

# 5. 数据清洗与评分
update_sql = "UPDATE eastmoney_news SET pub_time = %s, score = %s WHERE id = %s"
update_data = []

for row in rows:
    id_, title, pub_time, content = row
    new_pub_time = pub_time
    score = 100  # 初始分

    # ----- 5.1 日期格式化 -----
    # 尝试多种格式
    try:
        # 如果是 "2019-04-13" 或 "2019-04-13 18:28" 等
        if re.match(r'\d{4}-\d{2}-\d{2}', pub_time):
            new_pub_time = pub_time[:10]  # 只取前10位
        # 如果是 "2019年04月13日"
        elif re.match(r'\d{4}年\d{2}月\d{2}日', pub_time):
            new_pub_time = pub_time.replace('年', '-').replace('月', '-').replace('日', '')
        # 如果是 "04月13日" 或 "4小时前" 等，统一替换为今天
        elif '小时' in pub_time or '分钟' in pub_time or '秒' in pub_time:
            new_pub_time = time.strftime("%Y-%m-%d")
        else:
            # 其他情况，尝试提取其中的 yyyy-mm-dd
            match = re.search(r'(\d{4}-\d{2}-\d{2})', pub_time)
            if match:
                new_pub_time = match.group(1)
            else:
                new_pub_time = time.strftime("%Y-%m-%d")  # 保底
    except:
        new_pub_time = time.strftime("%Y-%m-%d")

    # ----- 5.2 舆情评分（根据标题和内容）-----
    # 合并标题和内容（内容可能很长，只取前500字符加速，但为了准确可以全量）
    combined = (title or '') + ' ' + (content or '')  # content 可能为 None
    for kw in negative_keywords:
        if kw in combined:
            score -= 5  # 每出现一个负面词扣5分
    # 保证评分不低于0（实际可以为负，但设个下限）
    if score < 0:
        score = 0

    # 收集更新数据
    update_data.append((new_pub_time, score, id_))

# 6. 批量更新数据库
if update_data:
    cursor.executemany(update_sql, update_data)
    conn.commit()
    print(f"✅ 成功更新 {len(update_data)} 条记录的日期和评分")

# 7. 去重（保留最新的一条，这里按标题去重，保留 id 最大的那条）
print("🔄 开始去重...")
# 查询重复标题的最小id（保留最大id）
cursor.execute("""
    SELECT title, MAX(id) as keep_id
    FROM eastmoney_news
    GROUP BY title
    HAVING COUNT(*) > 1
""")
duplicates = cursor.fetchall()
if duplicates:
    delete_count = 0
    for title, keep_id in duplicates:
        # 删除除了 keep_id 之外的其他相同标题的记录
        cursor.execute("DELETE FROM eastmoney_news WHERE title = %s AND id != %s", (title, keep_id))
        delete_count += cursor.rowcount
    conn.commit()
    print(f"🗑️ 去重完成，共删除 {delete_count} 条重复记录")
else:
    print("✅ 没有重复标题")

# 8. 关闭连接
cursor.close()
conn.close()
print("🎉 数据清洗、评分与去重全部完成！")