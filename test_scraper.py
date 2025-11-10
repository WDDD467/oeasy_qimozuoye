import requests
from bs4 import BeautifulSoup
import json
import re
import time

def test_single_movie():
    """测试爬取单部电影信息"""
    url = "https://movie.douban.com/subject/1292052/"  # 肖申克的救赎
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        print(f"正在测试爬取: {url}")
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        movie_data = {}
        
        # 电影名称
        title_element = soup.find('h1', class_='title')
        if title_element:
            movie_data['电影名称'] = title_element.find('span', property='v:itemreviewed').text.strip()
        
        # 基本信息
        info_section = soup.find('div', id='info')
        if info_section:
            info_text = info_section.get_text()
            
            # 导演
            director_match = re.search(r'导演:\s*([^\n]+)', info_text)
            if director_match:
                movie_data['导演'] = director_match.group(1).strip()
            
            # 主演
            actor_match = re.search(r'主演:\s*([^\n]+)', info_text)
            if actor_match:
                movie_data['主演'] = actor_match.group(1).strip()
            
            # 上映年份
            year_element = soup.find('span', class_='year')
            if year_element:
                movie_data['上映年份'] = year_element.text.strip('()')
            
            # 制片国家/地区
            country_match = re.search(r'制片国家/地区:\s*([^\n]+)', info_text)
            if country_match:
                movie_data['制片国家/地区'] = country_match.group(1).strip()
            
            # 电影类型
            genre_elements = soup.find_all('span', property='v:genre')
            genres = [genre.text.strip() for genre in genre_elements]
            movie_data['电影类型'] = '/'.join(genres)
        
        # 评分信息
        rating_section = soup.find('div', class_='rating_self')
        if rating_section:
            rating_element = rating_section.find('strong', class_='ll rating_num')
            if rating_element:
                movie_data['评分'] = rating_element.text.strip()
            
            votes_element = soup.find('span', property='v:votes')
            if votes_element:
                movie_data['评价人数'] = votes_element.text.strip()
        
        # 各星级评分占比
        rating_bars = soup.find_all('span', class_='rating_per')
        if rating_bars and len(rating_bars) >= 5:
            movie_data['5星占比'] = rating_bars[0].text.strip()
            movie_data['4星占比'] = rating_bars[1].text.strip()
            movie_data['3星占比'] = rating_bars[2].text.strip()
            movie_data['2星占比'] = rating_bars[3].text.strip()
            movie_data['1星占比'] = rating_bars[4].text.strip()
        
        print("测试爬取成功！")
        print("电影信息:")
        for key, value in movie_data.items():
            print(f"  {key}: {value}")
        
        return movie_data
        
    except Exception as e:
        print(f"测试失败: {e}")
        return None

def test_top250_page():
    """测试爬取Top250列表页面"""
    url = "https://movie.douban.com/top250?start=0&filter="
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        print(f"\n正在测试爬取Top250列表页面: {url}")
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 找到电影项
        movie_items = soup.find_all('div', class_='item')
        print(f"找到 {len(movie_items)} 部电影")
        
        # 获取前3部电影的链接和标题
        for i, item in enumerate(movie_items[:3], 1):
            link = item.find('a')['href']
            title_element = item.find('span', class_='title')
            title = title_element.text.strip() if title_element else "未知"
            print(f"  {i}. {title} - {link}")
        
        return True
        
    except Exception as e:
        print(f"测试失败: {e}")
        return False

if __name__ == "__main__":
    print("=== 豆瓣电影爬虫测试程序 ===")
    
    # 测试列表页面
    list_success = test_top250_page()
    
    # 测试单部电影详情
    movie_success = test_single_movie()
    
    print("\n=== 测试结果 ===")
    print(f"列表页面测试: {'通过' if list_success else '失败'}")
    print(f"电影详情测试: {'通过' if movie_success else '失败'}")
    
    if list_success and movie_success:
        print("\n所有测试通过！可以运行完整的爬虫程序了。")
        print("运行命令: python douban_01.py")
    else:
        print("\n测试未通过，请检查网络连接和代码。")