# -*- coding: utf-8 -*-
"""
Created on Wed Jul 15 22:28:58 2026

@author: 毛开心1
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

# 模拟浏览器
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36'}

def get_external_links(url):
    """获取页面上所有外链（不含当前域名）"""
    resp = requests.get(url, headers=HEADERS)
    if resp.status_code != 200:
        print('请求失败')
        return []

    soup = BeautifulSoup(resp.text, 'html.parser')
    # 提取当前域名，用于判断外链
    domain = urlparse(url).netloc   # 比如 'news.sina.com.cn'

    external_links = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        # 跳过空链接或javascript链接
        if not href or href.startswith('javascript:'):
            continue
        # 解析链接
        parsed = urlparse(href)
        # 如果链接没有netloc，说明是相对路径，补全成绝对路径
        if not parsed.netloc:
            # 用当前url补全
            full_url = requests.compat.urljoin(url, href)
            parsed = urlparse(full_url)
            netloc = parsed.netloc
        else:
            netloc = parsed.netloc
        # 如果netloc不等于当前域名，且不是新浪子域名（比如sina.com.cn），就当作外链
        if netloc and netloc != domain and 'sina.com.cn' not in netloc:
            external_links.append(href if parsed.netloc else full_url)
    # 去重
    return list(set(external_links))

if __name__ == '__main__':
    start_url = 'https://news.sina.com.cn/'
    links = get_external_links(start_url)
    print(f'发现 {len(links)} 个外链：')
    for link in links[:20]:   # 只打印前20个，以免刷屏
        print(link)
