import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import re
import random
import logging
from typing import Dict, List, Optional
from datetime import datetime

class EnhancedDoubanScraper:
    def __init__(self):
        self.base_url = "https://movie.douban.com/top250"
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0'
        ]
        self.movies_data = []
        self.failed_movies = []
        self.start_time = None
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('douban_scraper.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def get_random_headers(self) -> Dict[str, str]:
        """获取随机请求头"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0'
        }
    
    def get_page_content(self, url: str, retries: int = 3) -> Optional[str]:
        """获取页面内容，带重试机制"""
        for attempt in range(retries):
            try:
                headers = self.get_random_headers()
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                
                # 检查是否被重定向到登录页面
                if 'accounts.douban.com' in response.url:
                    self.logger.warning(f"被重定向到登录页面，等待后重试...")
                    time.sleep(10 * (attempt + 1))
                    continue
                
                return response.text
            except requests.RequestException as e:
                self.logger.error(f"请求失败 (尝试 {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 * (attempt + 1))
                else:
                    return None
        return None
    
    def parse_movie_list(self, html: str) -> List[Dict[str, str]]:
        """解析电影列表页面，获取电影基本信息和链接"""
        soup = BeautifulSoup(html, 'html.parser')
        movies = []
        
        movie_items = soup.find_all('div', class_='item')
        
        for item in movie_items:
            try:
                movie_info = {}
                
                # 排名
                rank_element = item.find('em', class_='')
                if rank_element:
                    movie_info['排名'] = rank_element.text.strip()
                
                # 电影链接
                link_element = item.find('a', class_='')
                if link_element:
                    movie_info['链接'] = link_element['href']
                
                # 电影标题
                title_element = item.find('span', class_='title')
                if title_element:
                    movie_info['标题'] = title_element.text.strip()
                
                # 副标题（如果有）
                other_element = item.find('span', class_='other')
                if other_element:
                    movie_info['副标题'] = other_element.text.strip()
                
                # 评分
                rating_element = item.find('span', class_='rating_num')
                if rating_element:
                    movie_info['评分'] = rating_element.text.strip()
                
                # 评价人数
                quote_element = item.find('div', class_='star')
                if quote_element:
                    vote_text = quote_element.get_text()
                    vote_match = re.search(r'(\d+)人评价', vote_text)
                    if vote_match:
                        movie_info['评价人数'] = vote_match.group(1)
                
                # 引用语
                quote_element = item.find('span', class_='inq')
                if quote_element:
                    movie_info['引用语'] = quote_element.text.strip()
                
                movies.append(movie_info)
                
            except Exception as e:
                self.logger.error(f"解析电影列表项时出错: {e}")
                continue
        
        return movies
    
    def parse_movie_details(self, html: str, url: str, basic_info: Dict) -> Dict:
        """解析电影详情页"""
        soup = BeautifulSoup(html, 'html.parser')
        movie_data = basic_info.copy()
        movie_data['电影链接'] = url
        movie_data['爬取时间'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            # 电影名称（完整名称）
            title_element = soup.find('h1', class_='title')
            if title_element:
                name_element = title_element.find('span', property='v:itemreviewed')
                if name_element:
                    movie_data['电影名称'] = name_element.text.strip()
            
            # 基本信息区域
            info_section = soup.find('div', id='info')
            if info_section:
                info_text = info_section.get_text()
                
                # 导演
                director_match = re.search(r'导演:\s*([^\n]+)', info_text)
                if director_match:
                    directors = [d.strip() for d in director_match.group(1).split('/')]
                    movie_data['导演'] = ' / '.join(directors[:3])  # 最多取3个导演
                
                # 主演
                actor_match = re.search(r'主演:\s*([^\n]+)', info_text)
                if actor_match:
                    actors = [a.strip() for a in actor_match.group(1).split('/')]
                    movie_data['主演'] = ' / '.join(actors[:5])  # 最多取5个主演
                
                # 上映年份
                year_element = soup.find('span', class_='year')
                if year_element:
                    movie_data['上映年份'] = year_element.text.strip('()')
                
                # 制片国家/地区
                country_match = re.search(r'制片国家/地区:\s*([^\n]+)', info_text)
                if country_match:
                    countries = [c.strip() for c in country_match.group(1).split('/')]
                    movie_data['制片国家/地区'] = ' / '.join(countries)
                
                # 电影类型
                genre_elements = soup.find_all('span', property='v:genre')
                genres = [genre.text.strip() for genre in genre_elements]
                movie_data['电影类型'] = ' / '.join(genres)
                
                # 片长
                duration_element = soup.find('span', property='v:runtime')
                if duration_element:
                    movie_data['片长'] = duration_element.text.strip()
                
                # 又名
                aka_match = re.search(r'又名:\s*([^\n]+)', info_text)
                if aka_match:
                    movie_data['又名'] = aka_match.group(1).strip()
                
                # IMDb链接
                imdb_element = info_section.find('a', href=re.compile(r'imdb.com'))
                if imdb_element:
                    movie_data['IMDb链接'] = imdb_element['href']
            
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
            
            # 短评和影评数量
            comment_section = soup.find('div', id='comments-section')
            if comment_section:
                # 短评数量
                comments_link = comment_section.find('a', href=re.compile(r'comments'))
                if comments_link:
                    comments_text = comments_link.text
                    comments_match = re.search(r'(\d+)', comments_text)
                    if comments_match:
                        movie_data['短评数量'] = comments_match.group(1)
                
                # 影评数量
                reviews_link = comment_section.find('a', href=re.compile(r'reviews'))
                if reviews_link:
                    reviews_text = reviews_link.text
                    reviews_match = re.search(r'(\d+)', reviews_text)
                    if reviews_match:
                        movie_data['影评数量'] = reviews_match.group(1)
            
            # 剧情简介
            summary_element = soup.find('span', property='v:summary')
            if summary_element:
                summary = summary_element.get_text().strip()
                # 限制简介长度
                if len(summary) > 500:
                    summary = summary[:500] + "..."
                movie_data['剧情简介'] = summary
            
            # 标签
            tag_elements = soup.find_all('a', class_='tags-body')
            if tag_elements:
                tags = [tag.text.strip() for tag in tag_elements]
                movie_data['标签'] = ' / '.join(tags[:10])  # 最多取10个标签
            
        except Exception as e:
            self.logger.error(f"解析电影详情时出错: {e}")
            movie_data['错误信息'] = str(e)
        
        return movie_data
    
    def scrape_top250(self, max_movies: int = 250) -> List[Dict]:
        """爬取豆瓣Top250电影"""
        self.start_time = datetime.now()
        self.logger.info(f"开始爬取豆瓣电影Top250，目标数量: {max_movies}")
        
        movies_scraped = 0
        
        # 豆瓣Top250有10页，每页25部电影
        for page in range(0, min(max_movies, 250), 25):
            page_num = page // 25 + 1
            url = f"{self.base_url}?start={page}&filter="
            
            self.logger.info(f"正在爬取第 {page_num} 页...")
            
            html = self.get_page_content(url)
            if not html:
                self.logger.error(f"第 {page_num} 页爬取失败，跳过")
                continue
            
            # 获取该页所有电影的基本信息
            basic_movies_info = self.parse_movie_list(html)
            
            # 爬取每部电影的详情
            for i, basic_info in enumerate(basic_movies_info, 1):
                movie_num = page + i
                if movie_num > max_movies:
                    break
                
                movie_url = basic_info.get('链接', '')
                if not movie_url:
                    continue
                
                self.logger.info(f"  正在爬取第 {movie_num} 部电影: {basic_info.get('标题', '未知')}")
                
                movie_html = self.get_page_content(movie_url)
                if movie_html:
                    movie_data = self.parse_movie_details(movie_html, movie_url, basic_info)
                    self.movies_data.append(movie_data)
                    movies_scraped += 1
                    
                    # 随机延迟，避免被反爬虫
                    delay = random.uniform(1, 3)
                    time.sleep(delay)
                else:
                    self.logger.error(f"    电影详情页爬取失败: {movie_url}")
                    self.failed_movies.append({
                        '排名': basic_info.get('排名', '未知'),
                        '标题': basic_info.get('标题', '未知'),
                        '链接': movie_url
                    })
                
                # 每爬取5部电影后额外延迟
                if movies_scraped % 5 == 0:
                    time.sleep(random.uniform(2, 4))
            
            # 每页之间添加延迟
            page_delay = random.uniform(3, 6)
            time.sleep(page_delay)
        
        end_time = datetime.now()
        duration = end_time - self.start_time
        
        self.logger.info(f"爬取完成！")
        self.logger.info(f"成功爬取: {movies_scraped} 部电影")
        self.logger.info(f"失败数量: {len(self.failed_movies)} 部电影")
        self.logger.info(f"总耗时: {duration}")
        
        return self.movies_data
    
    def save_to_json(self, filename: str = 'douban_top250_enhanced.json'):
        """保存数据到JSON文件"""
        try:
            output_data = {
                'metadata': {
                    '爬取时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    '电影总数': len(self.movies_data),
                    '失败数量': len(self.failed_movies),
                    '总耗时': str(datetime.now() - self.start_time) if self.start_time else '未知'
                },
                'movies': self.movies_data,
                'failed_movies': self.failed_movies
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"数据已保存到 {filename}")
        except Exception as e:
            self.logger.error(f"保存JSON文件时出错: {e}")
    
    def save_to_csv(self, filename: str = 'douban_top250_enhanced.csv'):
        """保存数据到CSV文件"""
        if not self.movies_data:
            self.logger.warning("没有数据可保存")
            return
        
        try:
            # 获取所有可能的字段
            all_fields = set()
            for movie in self.movies_data:
                all_fields.update(movie.keys())
            
            # 按指定顺序排列字段
            fieldnames = [
                '排名', '电影名称', '标题', '副标题', '导演', '主演', '上映年份', 
                '制片国家/地区', '电影类型', '片长', '又名', '评分', '评价人数',
                '5星占比', '4星占比', '3星占比', '2星占比', '1星占比',
                '短评数量', '影评数量', '引用语', '剧情简介', '标签', 'IMDb链接',
                '电影链接', '爬取时间'
            ]
            
            # 确保包含所有字段
            for field in all_fields:
                if field not in fieldnames:
                    fieldnames.append(field)
            
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.movies_data)
            
            self.logger.info(f"数据已保存到 {filename}")
        except Exception as e:
            self.logger.error(f"保存CSV文件时出错: {e}")
    
    def generate_report(self):
        """生成数据报告"""
        if not self.movies_data:
            self.logger.warning("没有数据可生成报告")
            return
        
        self.logger.info("\n=== 豆瓣电影Top250 数据报告 ===")
        self.logger.info(f"总电影数量: {len(self.movies_data)}")
        self.logger.info(f"失败数量: {len(self.failed_movies)}")
        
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
            max_rating = max(ratings)
            min_rating = min(ratings)
            self.logger.info(f"平均评分: {avg_rating:.2f}")
            self.logger.info(f"最高评分: {max_rating}")
            self.logger.info(f"最低评分: {min_rating}")
        
        # 统计电影类型
        genre_count = {}
        for movie in self.movies_data:
            if '电影类型' in movie and movie['电影类型']:
                genres = movie['电影类型'].split(' / ')
                for genre in genres:
                    genre_count[genre] = genre_count.get(genre, 0) + 1
        
        if genre_count:
            self.logger.info("\n主要电影类型分布:")
            sorted_genres = sorted(genre_count.items(), key=lambda x: x[1], reverse=True)
            for genre, count in sorted_genres[:10]:
                percentage = (count / len(self.movies_data)) * 100
                self.logger.info(f"  {genre}: {count}部 ({percentage:.1f}%)")
        
        # 统计制片国家/地区
        country_count = {}
        for movie in self.movies_data:
            if '制片国家/地区' in movie and movie['制片国家/地区']:
                countries = movie['制片国家/地区'].split(' / ')
                for country in countries:
                    country_count[country] = country_count.get(country, 0) + 1
        
        if country_count:
            self.logger.info("\n主要制片国家/地区分布:")
            sorted_countries = sorted(country_count.items(), key=lambda x: x[1], reverse=True)
            for country, count in sorted_countries[:10]:
                percentage = (count / len(self.movies_data)) * 100
                self.logger.info(f"  {country}: {count}部 ({percentage:.1f}%)")
        
        # 显示前10部电影
        self.logger.info("\n前10部电影:")
        for i, movie in enumerate(self.movies_data[:10], 1):
            title = movie.get('电影名称', movie.get('标题', '未知'))
            rating = movie.get('评分', '未知')
            director = movie.get('导演', '未知')
            self.logger.info(f"{i}. {title} (评分: {rating}, 导演: {director})")
        
        # 显示失败的电影
        if self.failed_movies:
            self.logger.info(f"\n爬取失败的电影 ({len(self.failed_movies)}部):")
            for movie in self.failed_movies[:10]:  # 只显示前10部
                self.logger.info(f"  排名{movie.get('排名', '未知')}: {movie.get('标题', '未知')}")

def main():
    """主函数"""
    scraper = EnhancedDoubanScraper()
    
    # 爬取数据（可以设置最大数量进行测试）
    movies_data = scraper.scrape_top250(max_movies=250)  # 爬取全部250部电影
    
    if movies_data:
        # 保存数据
        scraper.save_to_json()
        scraper.save_to_csv()
        
        # 生成报告
        scraper.generate_report()
        
        scraper.logger.info("\n数据爬取完成！可以查看生成的文件:")
        scraper.logger.info("- douban_top250_enhanced.json (完整数据)")
        scraper.logger.info("- douban_top250_enhanced.csv (表格数据)")
        scraper.logger.info("- douban_scraper.log (运行日志)")
    else:
        self.logger.error("未能获取到任何电影数据")

if __name__ == "__main__":
    main()