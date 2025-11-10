#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
豆瓣电影TOP250剧情简介分词分析器
分析剧情简介中的高频词汇并生成可视化图表
"""

import pandas as pd
import jieba
import jieba.analyse
import re
from collections import Counter
import json
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
import numpy as np

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

class PlotSummaryAnalyzer:
    def __init__(self):
        # 加载自定义词典（如果有的话）
        jieba.initialize()
        
        # 设置停用词
        self.stop_words = set([
            '的', '了', '是', '在', '和', '与', '也', '有', '就', '都', '而', '及', '与', '或', '但', '然而',
            '着', '过', '得', '地', '得', '吗', '呢', '吧', '啊', '呀', '哇', '哈', '嘿', '哎', '哦',
            '这', '那', '他', '她', '它', '他们', '她们', '它们', '我们', '你们', '大家', '自己',
            '一个', '一种', '一条', '一部', '一名', '一天', '一年', '一次', '一起', '一直', '一直',
            '被', '把', '给', '让', '使', '对', '对于', '关于', '通过', '经过', '根据', '按照',
            '开始', '结束', '之后', '之前', '当时', '后来', '最后', '最终', '终于', '从此',
            '饰演', '饰', '扮演', '角色', '演员', '表演', '演出', '扮演', '导演', '拍摄', '制作',
            '电影', '影片', '剧情', '故事', '情节', '内容', '简介', '介绍', '描述', '讲述',
            '成为', '变得', '变得', '变得', '变得', '变得', '变得', '变得', '变得', '变得',
            '这样', '那样', '怎么', '什么', '哪里', '何时', '为什么', '如何', '如此', '这么',
            '同时', '同样', '并且', '而且', '还', '又', '再', '更', '最', '很', '非常', '特别',
            '主要', '重要', '关键', '核心', '中心', '焦点', '重点', '亮点', '特色', '特点',
            '生活', '人生', '世界', '社会', '时代', '时期', '年代', '岁月', '时间', '空间'
        ])
    
    def load_data(self, csv_file):
        """加载CSV数据"""
        print(f"正在加载数据：{csv_file}")
        df = pd.read_csv(csv_file, encoding='utf-8')
        print(f"成功加载 {len(df)} 部电影数据")
        return df
    
    def clean_text(self, text):
        """清洗文本"""
        if pd.isna(text):
            return ""
        
        # 移除HTML标签、特殊字符等
        text = re.sub(r'<[^>]+>', '', str(text))
        text = re.sub(r'[\s\u3000]+', ' ', text)
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def extract_keywords(self, text_list, top_k=50):
        """使用jieba提取关键词"""
        print("正在提取关键词...")
        
        # 合并所有文本
        all_text = ' '.join([self.clean_text(text) for text in text_list if text])
        
        # 使用jieba分词
        words = jieba.lcut(all_text)
        
        # 过滤停用词和短词
        filtered_words = [word for word in words 
                         if len(word) >= 2 and word not in self.stop_words]
        
        # 统计词频
        word_freq = Counter(filtered_words)
        
        # 获取高频词
        top_words = word_freq.most_common(top_k)
        
        print(f"提取到 {len(top_words)} 个高频词汇")
        return top_words, word_freq
    
    def analyze_tfidf(self, text_list, top_k=30):
        """使用TF-IDF提取关键词"""
        print("正在使用TF-IDF提取关键词...")
        
        # 清洗文本
        cleaned_texts = [self.clean_text(text) for text in text_list if text]
        
        # 使用jieba的TF-IDF
        keywords = jieba.analyse.extract_tags(
            ' '.join(cleaned_texts), 
            topK=top_k, 
            withWeight=True,
            allowPOS=('n', 'nr', 'ns', 'nt', 'nw', 'nz', 'v', 'vd', 'vn', 'a', 'ad', 'an')
        )
        
        return keywords
    
    def create_visualizations(self, top_words, tfidf_keywords, text_list=None):
        """创建可视化图表"""
        print("正在生成可视化图表...")
        
        # 设置图表样式
        sns.set_style("whitegrid")
        fig = plt.figure(figsize=(20, 15))
        
        # 1. 高频词汇柱状图
        ax1 = plt.subplot(2, 3, 1)
        words, freqs = zip(*top_words[:20]) if top_words else ([], [])
        bars = ax1.barh(range(len(words)), freqs, color=plt.cm.viridis(np.linspace(0, 1, len(words))))
        ax1.set_yticks(range(len(words)))
        ax1.set_yticklabels(words)
        ax1.set_xlabel('出现频次')
        ax1.set_title('豆瓣TOP250电影剧情简介 - 高频词汇TOP20', fontsize=14, fontweight='bold')
        ax1.invert_yaxis()
        
        # 添加数值标签
        for i, (bar, freq) in enumerate(zip(bars, freqs)):
            ax1.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2, 
                    str(freq), ha='left', va='center', fontsize=10)
        
        # 2. TF-IDF关键词柱状图
        ax2 = plt.subplot(2, 3, 2)
        if tfidf_keywords:
            tfidf_words, tfidf_weights = zip(*tfidf_keywords[:20])
            bars2 = ax2.barh(range(len(tfidf_words)), tfidf_weights, 
                            color=plt.cm.plasma(np.linspace(0, 1, len(tfidf_words))))
            ax2.set_yticks(range(len(tfidf_words)))
            ax2.set_yticklabels(tfidf_words)
            ax2.set_xlabel('TF-IDF权重')
            ax2.set_title('TF-IDF关键词权重TOP20', fontsize=14, fontweight='bold')
            ax2.invert_yaxis()
            
            # 添加数值标签
            for i, (bar, weight) in enumerate(zip(bars2, tfidf_weights)):
                ax2.text(bar.get_width() + 0.001, bar.get_y() + bar.get_height()/2, 
                        f'{weight:.3f}', ha='left', va='center', fontsize=9)
        
        # 3. 词频分布饼图
        ax3 = plt.subplot(2, 3, 3)
        if len(top_words) >= 10:
            top10_words = top_words[:10]
            words, freqs = zip(*top10_words)
            colors = plt.cm.Set3(np.linspace(0, 1, len(words)))
            wedges, texts, autotexts = ax3.pie(freqs, labels=words, autopct='%1.1f%%', 
                                              colors=colors, startangle=90)
            ax3.set_title('TOP10高频词汇分布', fontsize=14, fontweight='bold')
            
            # 调整字体大小
            for autotext in autotexts:
                autotext.set_fontsize(10)
                autotext.set_color('white')
                autotext.set_weight('bold')
        
        # 4. 词频趋势图（按排名分组）
        ax4 = plt.subplot(2, 3, 4)
        
        if text_list:
            # 将电影按排名分组，分析不同排名段的词汇特征
            rank_groups = ['Top 1-50', 'Top 51-100', 'Top 101-150', 'Top 151-200', 'Top 201-250']
            group_data = []
            
            for i, group in enumerate(rank_groups):
                start_idx = i * 50
                end_idx = (i + 1) * 50
                group_text = ' '.join([self.clean_text(text) for text in text_list[start_idx:end_idx] if text])
                group_words = jieba.lcut(group_text)
                group_filtered = [word for word in group_words 
                                if len(word) >= 2 and word not in self.stop_words]
                group_freq = Counter(group_filtered)
                
                if group_freq:
                    top_word = group_freq.most_common(1)[0]
                    group_data.append((group, top_word[0], top_word[1]))
            
            if group_data:
                groups, words, freqs = zip(*group_data)
                bars4 = ax4.bar(groups, freqs, color=plt.cm.coolwarm(np.linspace(0, 1, len(groups))))
                ax4.set_ylabel('最高频词汇出现次数')
                ax4.set_title('不同排名段最高频词汇', fontsize=14, fontweight='bold')
                ax4.tick_params(axis='x', rotation=45)
                
                # 添加词汇标签
                for i, (bar, word) in enumerate(zip(bars4, words)):
                    ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
                            word, ha='center', va='bottom', fontsize=10, fontweight='bold')
        else:
            ax4.text(0.5, 0.5, '需要电影数据才能\n生成排名分析', 
                    ha='center', va='center', transform=ax4.transAxes, fontsize=12)
            ax4.set_title('不同排名段最高频词汇', fontsize=14, fontweight='bold')
        
        # 5. 词汇长度分布
        ax5 = plt.subplot(2, 3, 5)
        if top_words:
            word_lengths = [len(word) for word, freq in top_words]
            length_counts = Counter(word_lengths)
            lengths, counts = zip(*sorted(length_counts.items()))
            
            ax5.bar(lengths, counts, color=plt.cm.spring(np.linspace(0, 1, len(lengths))))
            ax5.set_xlabel('词汇长度（字符数）')
            ax5.set_ylabel('词汇数量')
            ax5.set_title('高频词汇长度分布', fontsize=14, fontweight='bold')
            
            # 添加数值标签
            for i, (length, count) in enumerate(zip(lengths, counts)):
                ax5.text(length, count + 0.5, str(count), ha='center', va='bottom', fontsize=10)
        
        # 6. 词云图
        ax6 = plt.subplot(2, 3, 6)
        if top_words:
            # 创建词云数据
            wordcloud_data = dict(top_words[:50])
            
            # 创建词云
            wordcloud = WordCloud(
                width=800, height=600,
                background_color='white',
                font_path='simhei.ttf',
                max_words=50,
                relative_scaling=0.5,
                random_state=42
            ).generate_from_frequencies(wordcloud_data)
            
            ax6.imshow(wordcloud, interpolation='bilinear')
            ax6.axis('off')
            ax6.set_title('剧情简介高频词汇云图', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig('plot_summary_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        print("可视化图表已保存为 'plot_summary_analysis.png'")
        return fig
    
    def save_results(self, top_words, tfidf_keywords, output_file='plot_summary_results.json'):
        """保存分析结果"""
        results = {
            'top_words': top_words,
            'tfidf_keywords': tfidf_keywords,
            'total_words_analyzed': len(top_words),
            'analysis_summary': {
                'most_frequent_word': top_words[0] if top_words else None,
                'highest_tfidf_keyword': tfidf_keywords[0] if tfidf_keywords else None
            }
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"分析结果已保存到 {output_file}")
    
    def print_top_words(self, top_words, limit=30):
        """打印高频词汇"""
        print(f"\n{'='*60}")
        print(f"豆瓣TOP250电影剧情简介 - 高频词汇TOP{limit}")
        print(f"{'='*60}")
        print(f"{'排名':<6}{'词汇':<12}{'频次':<8}{'占比':<10}")
        print(f"{'-'*60}")
        
        total_freq = sum(freq for _, freq in top_words)
        
        for i, (word, freq) in enumerate(top_words[:limit], 1):
            percentage = (freq / total_freq) * 100
            print(f"{i:<6}{word:<12}{freq:<8}{percentage:.2f}%")
        
        print(f"{'='*60}")
    
    def run_analysis(self, csv_file):
        """运行完整分析流程"""
        print("开始分析豆瓣电影TOP250剧情简介...")
        
        # 加载数据
        df = self.load_data(csv_file)
        
        # 提取剧情简介
        plot_summaries = df['剧情简介'].tolist()
        
        # 关键词提取
        top_words, word_freq = self.extract_keywords(plot_summaries, top_k=100)
        
        # TF-IDF分析
        tfidf_keywords = self.analyze_tfidf(plot_summaries, top_k=50)
        
        # 打印结果
        self.print_top_words(top_words, limit=50)
        
        # 生成可视化
        self.create_visualizations(top_words, tfidf_keywords, plot_summaries)
        
        # 保存结果
        self.save_results(top_words, tfidf_keywords)
        
        print("\n分析完成！")
        return top_words, tfidf_keywords

def main():
    analyzer = PlotSummaryAnalyzer()
    
    # 运行分析
    top_words, tfidf_keywords = analyzer.run_analysis('douban_top250_enhanced.csv')
    
    return top_words, tfidf_keywords

if __name__ == "__main__":
    main()