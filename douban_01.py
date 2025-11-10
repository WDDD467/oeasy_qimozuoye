import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import re
from typing import Dict, List, Optional

class DoubanMovieScraper:
    def __init__(self):
        self.base_url = "https://movie.douban.com/top250"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        self.movies_data = []
        
    def get_page_content(self, url: str) -> Optional[str]:
        """获取页面内容"""
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"请求失败: {e}")
            return None
    
    def parse_movie_list(self, html: str) -> List[str]:
        """解析电影列表页面，获取每部电影的详情页链接"""
        soup = BeautifulSoup(html, 'html.parser')
        movie_links = []
        
        # 找到所有的电影项
        movie_items = soup.find_all('div', class_='item')
        
        for item in movie_items:
            # 获取电影详情页链接
            link = item.find('a')['href']
            movie_links.append(link)
            
        return movie_links
    
    def parse_movie_details(self, html: str, url: str) -> Dict:
        """解析电影详情页"""
        soup = BeautifulSoup(html, 'html.parser')
        movie_data = {}
        
        try:
            # 电影名称
            title_element = soup.find('h1', class_='title')
            if title_element:
                movie_data['电影名称'] = title_element.find('span', property='v:itemreviewed').text.strip()
            
            # 基本信息区域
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
            
            # 评分和评价信息
            rating_section = soup.find('div', class_='rating_self')
            if rating_section:
                # 评分
                rating_element = rating_section.find('strong', class_='ll rating_num')
                if rating_element:
                    movie_data['评分'] = rating_element.text.strip()
                
                # 评价人数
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
            
            # 短评数量
            comments_link = soup.find('a', href=re.compile(r'comments'))
            if comments_link:
                comments_text = comments_link.text
                comments_match = re.search(r'(\d+)', comments_text)
                if comments_match:
                    movie_data['短评数量'] = comments_match.group(1)
            
            # 影评数量
            reviews_link = soup.find('a', href=re.compile(r'reviews'))
            if reviews_link:
                reviews_text = reviews_link.text
                reviews_match = re.search(r'(\d+)', reviews_text)
                if reviews_match:
                    movie_data['影评数量'] = reviews_match.group(1)
            
            # 添加电影URL
            movie_data['电影链接'] = url
            
        except Exception as e:
            print(f"解析电影详情时出错: {e}")
            movie_data['错误信息'] = str(e)
        
        return movie_data
    
    def scrape_top250(self) -> List[Dict]:
        """爬取豆瓣Top250电影"""
        print("开始爬取豆瓣电影Top250...")
        
        # 豆瓣Top250有10页，每页25部电影
        for page in range(0, 250, 25):
            url = f"{self.base_url}?start={page}&filter="
            print(f"正在爬取第 {page//25 + 1} 页...")
            
            html = self.get_page_content(url)
            if not html:
                print(f"第 {page//25 + 1} 页爬取失败，跳过")
                continue
            
            # 获取该页所有电影的详情页链接
            movie_links = self.parse_movie_list(html)
            
            # 爬取每部电影的详情
            for i, movie_url in enumerate(movie_links, 1):
                print(f"  正在爬取第 {page//25 * 25 + i} 部电影: {movie_url}")
                
                movie_html = self.get_page_content(movie_url)
                if movie_html:
                    movie_data = self.parse_movie_details(movie_html, movie_url)
                    self.movies_data.append(movie_data)
                    
                    # 添加随机延迟，避免被反爬虫
                    time.sleep(1 + (i % 3))
                else:
                    print(f"    电影详情页爬取失败: {movie_url}")
            
            # 每页之间添加延迟
            time.sleep(2)
        
        print(f"爬取完成！共获取到 {len(self.movies_data)} 部电影数据")
        return self.movies_data
    
    def save_to_json(self, filename: str = 'douban_top250.json'):
        """保存数据到JSON文件"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.movies_data, f, ensure_ascii=False, indent=2)
            print(f"数据已保存到 {filename}")
        except Exception as e:
            print(f"保存JSON文件时出错: {e}")
    
    def save_to_csv(self, filename: str = 'douban_top250.csv'):
        """保存数据到CSV文件"""
        if not self.movies_data:
            print("没有数据可保存")
            return
        
        try:
            # 获取所有可能的字段
            all_fields = set()
            for movie in self.movies_data:
                all_fields.update(movie.keys())
            
            # 按指定顺序排列字段
            fieldnames = [
                '电影名称', '导演', '主演', '上映年份', '制片国家/地区', '电影类型',
                '评分', '评价人数', '5星占比', '4星占比', '3星占比', '2星占比', '1星占比',
                '短评数量', '影评数量', '电影链接', '错误信息'
            ]
            
            # 确保包含所有字段
            for field in all_fields:
                if field not in fieldnames:
                    fieldnames.append(field)
            
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.movies_data)
            
            print(f"数据已保存到 {filename}")
        except Exception as e:
            print(f"保存CSV文件时出错: {e}")
    
    def print_summary(self):
        """打印数据摘要"""
        if not self.movies_data:
            print("没有数据可显示")
            return
        
        print("\n=== 豆瓣电影Top250 数据摘要 ===")
        print(f"总电影数量: {len(self.movies_data)}")
        
        # 计算平均评分
        ratings = []
        for movie in self.movies_data:
            if '评分' in movie and movie['评分']:
                try:
                    ratings.append(float(movie['评分']))
                except ValueError:
                    pass
        
        if ratings:
            avg_rating = sum(ratings) / len(ratings)
            print(f"平均评分: {avg_rating:.2f}")
        
        # 显示前几部电影
        print("\n前5部电影:")
        for i, movie in enumerate(self.movies_data[:5], 1):
            title = movie.get('电影名称', '未知')
            rating = movie.get('评分', '未知')
            director = movie.get('导演', '未知')
            print(f"{i}. {title} (评分: {rating}, 导演: {director})")

def main():
    """主函数"""
    scraper = DoubanMovieScraper()
    
    # 爬取数据
    movies_data = scraper.scrape_top250()
    
    if movies_data:
        # 保存数据
        scraper.save_to_json()
        scraper.save_to_csv()
        
        # 打印摘要
        scraper.print_summary()
    else:
        print("未能获取到任何电影数据")

if __name__ == "__main__":
    main()