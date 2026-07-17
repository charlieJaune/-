# -*- coding: utf-8 -*-
"""
Created on Fri Jul 17 11:14:24 2026

@author: 毛开心1
"""
# -*- coding: utf-8 -*-
"""
抓取 Tushare 东方财富资讯数据（仅当前页面）
要求：已登录，从首页点击“资讯数据” -> 点击“东方财富”，抓取当前页所有可见新闻
同时保存到 MySQL 数据库
"""

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager
import time
import os
import re
from datetime import datetime
import pandas as pd
import pymysql
from sqlalchemy import create_engine  # 可选，用 pandas 的 to_sql 需要

# ---------- 配置 ----------
EDGE_USER_DATA_DIR = r"C:\Users\毛开心1\AppData\Local\Microsoft\Edge"  # 请确认
TARGET_URL = "https://tushare.pro/"
SAVE_DIR = r"C:\Users\毛开心1\Desktop\github"
PAGE_WAIT = 3

# MySQL 配置（请根据你的实际账号修改）
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'tushare_news',  # 数据库名，如果不存在需要先创建
    'charset': 'utf8mb4'
}
# ------------------------

class TushareSpider:
    def __init__(self):
        self.driver = None
        self.wait = None
        self.data = []  # 存储字典列表

    def setup_driver(self):
        options = Options()
        options.add_argument(f"--user-data-dir={EDGE_USER_DATA_DIR}")
        options.add_argument("--start-maximized")
        service = Service(EdgeChromiumDriverManager().install())
        self.driver = webdriver.Edge(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 20)

    def login_check(self):
        """访问首页并检查登录状态"""
        self.driver.get(TARGET_URL)
        try:
            login_btn = self.wait.until(EC.presence_of_element_located((By.ID, "login-user-btn")))
            phone = login_btn.find_element(By.TAG_NAME, "span").text.strip()
            print(f"✅ 已登录账号: {phone}")
        except Exception as e:
            print("❌ 未检测到登录状态，请手动登录后重试。")
            raise

    def navigate_to_eastmoney(self):
        """导航到东方财富资讯板块"""
        try:
            news_menu = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'资讯数据')]"))
            )
            news_menu.click()
            print("✅ 已点击「资讯数据」")
            time.sleep(PAGE_WAIT)

            eastmoney_link = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//span[@class='source_name']/a[contains(text(),'东方财富')]"))
            )
            eastmoney_link.click()
            print("✅ 已点击「东方财富」")
            time.sleep(PAGE_WAIT)

            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".none_class.news_item")))
            print("✅ 新闻列表加载完成")
        except Exception as e:
            print(f"❌ 导航失败: {e}")
            raise

    def fetch_articles(self):
        """抓取当前页面所有新闻条目"""
        articles = []
        try:
            container = self.driver.find_element(By.CSS_SELECTOR, "#main_content .news_data.cur")
            items = container.find_elements(By.CSS_SELECTOR, ".none_class.news_item")
            for item in items:
                try:
                    time_elem = item.find_element(By.CSS_SELECTOR, ".news_datetime")
                    pub_time = time_elem.text.strip()

                    content_elem = item.find_element(By.CSS_SELECTOR, ".news_content")
                    full_text = content_elem.text.strip()

                    title_match = re.search(r'【(.*?)】', full_text)
                    if title_match:
                        title = title_match.group(1)
                        summary = full_text
                    else:
                        title = full_text[:30] + ("..." if len(full_text) > 30 else "")
                        summary = full_text

                    articles.append({
                        "title": title,
                        "pub_time": pub_time,
                        "content": summary
                    })
                except Exception:
                    continue
        except Exception as e:
            print(f"抓取数据时出错: {e}")
        return articles

    def collect(self):
        print("📰 抓取当前页面新闻...")
        articles = self.fetch_articles()
        if articles:
            self.data = articles
            print(f"✅ 共抓取 {len(articles)} 条新闻")
        else:
            print("⚠️ 未抓取到任何新闻")

    # ---------- 新增：保存到 MySQL ----------
    def save_to_mysql(self):
        """将数据保存到 MySQL 数据库，若表不存在则自动创建"""
        if not self.data:
            print("❌ 没有数据可保存到 MySQL。")
            return

        # 连接数据库
        try:
            conn = pymysql.connect(**MYSQL_CONFIG)
            cursor = conn.cursor()
        except Exception as e:
            print(f"❌ 连接 MySQL 失败: {e}")
            return

        
        # 插入数据（批量插入）
        insert_sql = """
        INSERT INTO eastmoney_news (title, pub_time, content)
        VALUES (%s, %s, %s)
        """
        values = [(item['title'], item['pub_time'], item['content']) for item in self.data]
        try:
            cursor.executemany(insert_sql, values)
            conn.commit()
            print(f"✅ 成功插入 {cursor.rowcount} 条记录到 MySQL")
        except Exception as e:
            print(f"❌ 插入数据失败: {e}")
            conn.rollback()
        finally:
            cursor.close()
            conn.close()

    # ---------- 可选：同时保存 Excel ----------
    def save_to_excel(self):
        if not self.data:
            print("❌ 没有数据可保存。")
            return
        os.makedirs(SAVE_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"eastmoney_news_{timestamp}.xlsx"
        filepath = os.path.join(SAVE_DIR, filename)

        df = pd.DataFrame(self.data)
        df.to_excel(filepath, index=False, engine='openpyxl')
        print(f"💾 数据已保存至: {filepath}")

    def run(self):
        try:
            self.setup_driver()
            self.login_check()
            self.navigate_to_eastmoney()
            self.collect()
            self.save_to_mysql()      # 存入 MySQL
            # self.save_to_excel()    # 如果还需要 Excel，取消注释
        except Exception as e:
            print(f"❌ 运行出错: {e}")
        finally:
            input("按 Enter 键关闭浏览器...")
            self.driver.quit()

if __name__ == "__main__":
    spider = TushareSpider()
    spider.run()