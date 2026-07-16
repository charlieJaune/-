# -*- coding: utf-8 -*-
"""
Created on Thu Jul 16 15:28:30 2026

@author: 毛开心1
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

# ---------- 配置区域 ----------
# 1. 你的 Edge 用户数据目录（务必替换成你的真实路径）
EDGE_USER_DATA_DIR = r"C:\Users\毛开心1\AppData\Local\Microsoft\Edge" 
# 注意：Selenium 加载配置时，通常指向 "User Data" 这一级，不要带 "Default"，除非你明确知道自己在做什么
# 如果报错，可以尝试改回带 Default 的路径，或者使用 --profile-directory=Default 参数

# 2. 你要访问的目标页面
TARGET_URL = "https://tushare.pro/" 

# 3. 【新增】你希望保存页面的指定文件夹路径
SAVE_PATH = r"C:\Users\毛开心1\Desktop\github" 
# -----------------------------

def setup_driver():
    """初始化浏览器驱动"""
    edge_options = Options()
    # 关键：指定用户数据目录以复用登录状态
    edge_options.add_argument(f"--user-data-dir={EDGE_USER_DATA_DIR}")
    
    # 自动下载并启动 Edge 驱动
    service = Service(EdgeChromiumDriverManager().install())
    driver = webdriver.Edge(service=service, options=edge_options)
    return driver

def check_login_and_save(driver, url, save_path):
    """打开网页，检查登录状态，并保存源码"""
    print(f"🚀 正在启动浏览器访问: {url}")
    driver.get(url)
    
    try:
        # 等待页面加载，这里我们尝试寻找那个特定的登录按钮 ID
        # 显式等待最多 10 秒，直到找到 id="login-user-btn" 的元素
        login_btn = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "login-user-btn"))
        )
        
        print("✅ 发现登录状态栏！正在解析信息...")
        
        # 1. 获取头像链接 (img 标签的 src)
        avatar_img = login_btn.find_element(By.TAG_NAME, "img")
        avatar_src = avatar_img.get_attribute("src")
        
        # 2. 获取脱敏手机号 (span 标签的文本)
        phone_span = login_btn.find_element(By.TAG_NAME, "span")
        phone_text = phone_span.text.strip()
        
        print(f"👤 当前登录账号: {phone_text}")
        print(f"🖼️ 头像地址: {avatar_src}")
        
        # 3. 保存页面源码到指定文件
        if not os.path.exists(save_path):
            os.makedirs(save_path)
            print(f"📂 文件夹不存在，已自动创建: {save_path}")
            
        # 生成文件名，用手机号做文件名方便区分（去除星号防止文件系统报错，或者保留看需求）
        safe_filename = f"{phone_text.replace('*', '')}_page.html"
        file_path = os.path.join(save_path, safe_filename)
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
            
        print(f"💾 页面源码已保存到: {file_path}")

    except Exception as e:
        print(f"❌ 未检测到登录状态或发生错误: {e}")
        print("提示：请检查是否已登录，或者 EDGE_USER_DATA_DIR 路径是否正确。")

if __name__ == "__main__":
    driver = setup_driver()
    try:
        check_login_and_save(driver, TARGET_URL, SAVE_PATH)
        # input("按回车键退出浏览器...") # 如果想看完结果再关闭，取消这行注释
    finally:
        driver.quit()