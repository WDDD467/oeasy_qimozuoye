import pandas as pd
import json
import numpy as np
from collections import Counter, defaultdict
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

class DoubanDataAnalyzer:
    def __init__(self, json_file, csv_file):
        """初始化数据分析器"""
        self.json_file = json_file
        self.csv_file = csv_file
        self.movies = []
        self.df = None
        
    def load_data(self):
        """加载数据"""
        try:
            # 从JSON文件加载
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.movies = data['movies']
            
            # 转换为DataFrame
            self.df = pd.DataFrame(self.movies)
            
            # 数据清洗
            self.df['评分'] = self.df['评分'].astype(float)
            self.df['评价人数'] = self.df['评价人数'].astype(int)
            self.df['上映年份'] = self.df['上映年份'].astype(int)
            
            print(f"成功加载 {len(self.movies)} 部电影数据")
            return True
        except Exception as e:
            print(f"数据加载失败: {e}")
            return False
    
    def analyze_rating_distribution(self):
        """分析评分分布"""
        ratings = self.df['评分']
        
        # 评分统计
        rating_stats = {
            'mean': ratings.mean(),
            'std': ratings.std(),
            'min': ratings.min(),
            'max': ratings.max(),
            'median': ratings.median()
        }
        
        # 评分区间分布
        rating_ranges = pd.cut(ratings, bins=[8.0, 8.4, 8.9, 9.4, 10.0], 
                              labels=['8.0-8.4', '8.5-8.9', '9.0-9.4', '9.5-10.0'])
        range_counts = rating_ranges.value_counts()
        
        return {
            'stats': rating_stats,
            'distribution': range_counts.to_dict()
        }
    
    def analyze_rating_variance(self):
        """分析评分方差（争议度）"""
        # 计算每部电影的评分方差（基于星级分布）
        variance_data = []
        
        for _, movie in self.df.iterrows():
            # 解析星级占比
            try:
                star5 = float(movie['5星占比'].rstrip('%'))
                star4 = float(movie['4星占比'].rstrip('%'))
                star3 = float(movie['3星占比'].rstrip('%'))
                star2 = float(movie['2星占比'].rstrip('%'))
                star1 = float(movie['1星占比'].rstrip('%'))
                
                # 计算方差（简化计算）
                mean_rating = (star5 * 5 + star4 * 4 + star3 * 3 + star2 * 2 + star1 * 1) / 100
                variance = ((star5/100) * (5-mean_rating)**2 + 
                           (star4/100) * (4-mean_rating)**2 + 
                           (star3/100) * (3-mean_rating)**2 + 
                           (star2/100) * (2-mean_rating)**2 + 
                           (star1/100) * (1-mean_rating)**2)
                
                variance_data.append({
                    'title': movie['标题'],
                    'rating': movie['评分'],
                    'variance': variance,
                    'controversy_level': '高争议' if variance > 0.8 else '中等争议' if variance > 0.5 else '低争议'
                })
            except:
                continue
        
        return variance_data
    
    def analyze_popularity_vs_rating(self):
        """分析热度与评分的关系"""
        # 创建评价人数区间
        popularity_ranges = pd.cut(self.df['评价人数'], 
                                  bins=[0, 500000, 1000000, 2000000, float('inf')],
                                  labels=['小众(<50万)', '中等(50-100万)', '热门(100-200万)', '超热门(>200万)'])
        
        # 按热度分组统计
        grouped_stats = self.df.groupby(popularity_ranges)['评分'].agg(['mean', 'count']).round(2)
        
        # 找出高评分小众电影和低评分热门电影
        high_rating_niche = self.df[(self.df['评价人数'] < 500000) & (self.df['评分'] >= 9.2)]
        low_rating_popular = self.df[(self.df['评价人数'] > 2000000) & (self.df['评分'] < 8.8)]
        
        return {
            'grouped_stats': grouped_stats.to_dict(),
            'high_rating_niche': high_rating_niche[['标题', '评分', '评价人数']].to_dict('records'),
            'low_rating_popular': low_rating_popular[['标题', '评分', '评价人数']].to_dict('records')
        }
    
    def analyze_country_era_trends(self):
        """分析国家/地区与年代趋势"""
        # 提取主要国家（取第一个国家）
        self.df['主要国家'] = self.df['制片国家/地区'].str.split(' / ').str[0]
        
        # 按年代分组
        self.df['年代'] = (self.df['上映年份'] // 10) * 10
        
        # 国家-年代分析
        country_era = self.df.groupby(['主要国家', '年代']).agg({
            '评分': ['mean', 'count']
        }).round(2)
        
        # 主要国家统计
        top_countries = self.df['主要国家'].value_counts().head(10)
        
        return {
            'top_countries': top_countries.to_dict(),
            'country_era_data': country_era.to_dict()
        }
    
    def analyze_director_actor_collaborations(self):
        """分析导演-演员合作网络"""
        collaborations = defaultdict(int)
        
        for _, movie in self.df.iterrows():
            director = movie['导演']
            actors = movie['主演'].split(' / ')[:3]  # 只取前3个主演
            
            for actor in actors:
                collaborations[(director, actor)] += 1
        
        # 找出频繁合作的对
        frequent_collaborations = [
            {
                'director': director,
                'actor': actor,
                'collaboration_count': count
            }
            for (director, actor), count in collaborations.items()
            if count >= 2
        ]
        
        # 按合作次数排序
        frequent_collaborations.sort(key=lambda x: x['collaboration_count'], reverse=True)
        
        # 统计导演作品数量
        director_counts = self.df['导演'].value_counts().head(10)
        
        return {
            'frequent_collaborations': frequent_collaborations[:20],
            'top_directors': director_counts.to_dict()
        }
    
    def analyze_genre_trends(self):
        """分析电影类型趋势"""
        # 解析电影类型
        genre_by_year = defaultdict(lambda: defaultdict(int))
        
        for _, movie in self.df.iterrows():
            year = movie['上映年份']
            genres = movie['电影类型'].split(' / ')
            
            for genre in genres:
                genre_by_year[year][genre] += 1
        
        # 主要类型统计
        all_genres = []
        for _, movie in self.df.iterrows():
            all_genres.extend(movie['电影类型'].split(' / '))
        
        top_genres = Counter(all_genres).most_common(10)
        
        return {
            'top_genres': dict(top_genres),
            'genre_by_year': dict(genre_by_year)
        }
    
    def generate_report(self):
        """生成完整分析报告"""
        print("开始生成豆瓣电影TOP250数据分析报告...")
        
        # 1. 评分分布分析
        print("\n=== 1. 评分分布分析 ===")
        rating_analysis = self.analyze_rating_distribution()
        print(f"平均评分: {rating_analysis['stats']['mean']:.2f}")
        print(f"评分标准差: {rating_analysis['stats']['std']:.2f}")
        print("评分分布:")
        for range_name, count in rating_analysis['distribution'].items():
            print(f"  {range_name}: {count}部")
        
        # 2. 评分方差分析（争议度）
        print("\n=== 2. 评分争议度分析 ===")
        variance_data = self.analyze_rating_variance()
        high_controversy = [m for m in variance_data if m['controversy_level'] == '高争议']
        print(f"高争议电影数量: {len(high_controversy)}")
        if high_controversy:
            print("最具争议的电影:")
            for movie in sorted(high_controversy, key=lambda x: x['variance'], reverse=True)[:5]:
                print(f"  {movie['title']}: 评分{movie['rating']}, 争议度{movie['variance']:.3f}")
        
        # 3. 热度与评分关系
        print("\n=== 3. 热度与评分关系分析 ===")
        popularity_analysis = self.analyze_popularity_vs_rating()
        print("按热度分组的平均评分:")
        for range_name, stats in popularity_analysis['grouped_stats']['mean'].items():
            count = popularity_analysis['grouped_stats']['count'][range_name]
            print(f"  {range_name}: {stats:.2f}分 ({count}部)")
        
        print(f"\n高评分小众电影 ({len(popularity_analysis['high_rating_niche'])}部):")
        for movie in popularity_analysis['high_rating_niche'][:3]:
            print(f"  {movie['标题']}: 评分{movie['评分']}, {movie['评价人数']:,}人评价")
        
        # 4. 国家与年代分析
        print("\n=== 4. 国家/地区与年代分析 ===")
        country_analysis = self.analyze_country_era_trends()
        print("主要制片国家/地区:")
        for country, count in list(country_analysis['top_countries'].items())[:5]:
            print(f"  {country}: {count}部")
        
        # 5. 导演-演员合作分析
        print("\n=== 5. 导演-演员合作网络分析 ===")
        collaboration_analysis = self.analyze_director_actor_collaborations()
        print("频繁合作的导演-演员组合:")
        for collab in collaboration_analysis['frequent_collaborations'][:5]:
            print(f"  {collab['director']} - {collab['actor']}: 合作{collab['collaboration_count']}次")
        
        # 6. 类型趋势分析
        print("\n=== 6. 电影类型趋势分析 ===")
        genre_analysis = self.analyze_genre_trends()
        print("主要电影类型:")
        for genre, count in list(genre_analysis['top_genres'].items())[:5]:
            print(f"  {genre}: {count}部")
        
        # 处理NaN值，替换为空字符串，以便JSON序列化
        self.df = self.df.fillna('')

        return {
            'movies': self.df.to_dict('records'),
            'rating_analysis': rating_analysis,
            'variance_data': variance_data,
            'popularity_analysis': popularity_analysis,
            'country_analysis': country_analysis,
            'collaboration_analysis': collaboration_analysis,
            'genre_analysis': genre_analysis
        }
    
    def export_analysis_data(self, analysis_results, output_file='analysis_results.json'):
        """导出分析结果"""
        # 转换numpy类型为Python原生类型
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                # 处理tuple key的情况
                new_dict = {}
                for key, value in obj.items():
                    if isinstance(key, tuple):
                        new_key = str(key)  # 将tuple转换为字符串
                    else:
                        new_key = key
                    new_dict[new_key] = convert_numpy(value)
                return new_dict
            elif isinstance(obj, list):
                return [convert_numpy(item) for item in obj]
            else:
                return obj
        
        converted_results = convert_numpy(analysis_results)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(converted_results, f, ensure_ascii=False, indent=2)
        
        print(f"分析结果已导出到: {output_file}")

def main():
    # 创建分析器
    analyzer = DoubanDataAnalyzer('douban_top250_enhanced.json', 'douban_top250_enhanced.csv')
    
    # 加载数据
    if not analyzer.load_data():
        return
    
    # 生成完整分析报告
    results = analyzer.generate_report()
    
    # 导出分析结果
    analyzer.export_analysis_data(results, 'douban_analysis_results.json')
    
    print("\n=== 数据分析完成！ ===")
    print("请查看生成的分析文件: douban_analysis_results.json")
    print("然后在网页中加载这些数据进行可视化展示")

if __name__ == "__main__":
    main()