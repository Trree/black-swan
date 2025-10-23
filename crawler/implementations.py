"""
具体爬虫实现
"""
import re
import time
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

import feedparser
from bs4 import BeautifulSoup

from crawler.base_crawler import APICrawler, WebCrawler, CustomCrawler
from models.news_item import NewsItem, create_news_item
from config.sources import SourceType


class Jin10Crawler(APICrawler):
    """金十数据爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取金十数据"""
        try:
            timestamp = int(time.time() * 1000)
            url = f"https://www.jin10.com/flash_newest.js?t={timestamp}"
            raw_data = await self.fetch_url(url)
            
            # 解析JSON数据
            json_str = re.sub(r'^var\s+newest\s*=\s*', '', raw_data)
            json_str = re.sub(r';*$', '', json_str).strip()
            
            import json
            data = json.loads(json_str)
            
            news_items = []
            for item in data:
                item_data = item.get('data', {})
                title_or_content = item_data.get('title') or item_data.get('content')
                if not title_or_content or 5 in (item.get('channel') or []):
                    continue
                    
                # 清理HTML标签
                text = re.sub(r'</?b>', '', title_or_content)
                m = re.match(r'^【([^】]*)】(.*)$', text)
                if m:
                    title, desc = m.group(1), m.group(2)
                else:
                    title, desc = text, None
                    
                # 解析时间
                time_str = item.get("time", "")
                published_at = self.parse_jin10_time(time_str)
                
                news_item = create_news_item(
                    title=title,
                    link=f"https://flash.jin10.com/detail/{item.get('id')}",
                    source=self.source_config["name"],
                    source_type=SourceType.API.value,
                    content=desc,
                    summary=desc,
                    published_at=published_at,
                    language=self.source_config["language"],
                    extra_data={
                        "importance": 1 if item.get("important") else 0,
                        "item_id": item.get("id")
                    }
                )
                news_items.append(news_item)
                
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e
    
    def parse_jin10_time(self, time_str: str) -> datetime:
        """解析金十时间格式"""
        now = datetime.now(timezone(timedelta(hours=8)))
        if re.match(r'^\d{2}:\d{2}:\d{2}$', time_str):
            # 只有时间，今天
            dt = datetime(now.year, now.month, now.day, 
                         *map(int, time_str.split(":")), 
                         tzinfo=now.tzinfo)
        elif re.match(r'^\d{2}-\d{2} \d{2}:\d{2}:\d{2}$', time_str):
            # 月-日 时:分:秒
            m, d, h, mi, s = map(int, re.findall(r'\d+', time_str))
            dt = datetime(now.year, m, d, h, mi, s, tzinfo=now.tzinfo)
        else:
            dt = now
        return dt


class ToutiaoCrawler(APICrawler):
    """今日头条爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取今日头条热榜"""
        try:
            url = "https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"
            data = await self.fetch_json(url)
            
            news_items = []
            for item in data.get("data", []):
                news_item = create_news_item(
                    title=item.get("Title", ""),
                    link=f"https://www.toutiao.com/trending/{item.get('ClusterIdStr')}/",
                    source=self.source_config["name"],
                    source_type=SourceType.API.value,
                    published_at=datetime.now(),
                    language=self.source_config["language"],
                    extra_data={
                        "cluster_id": item.get("ClusterIdStr"),
                        "hot_value": item.get("HotValue")
                    }
                )
                news_items.append(news_item)
                
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e


class WallStreetCrawler(APICrawler):
    """华尔街见闻爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取华尔街见闻"""
        try:
            # 实时资讯
            live_url = "https://api-one.wallstcn.com/apiv1/content/lives?channel=global-channel&limit=30"
            live_data = await self.fetch_json(live_url)
            
            # 新闻资讯
            news_url = "https://api-one.wallstcn.com/apiv1/content/information-flow?channel=global-channel&accept=article&limit=30"
            news_data = await self.fetch_json(news_url)
            
            news_items = []
            
            # 处理实时资讯
            for item in live_data.get('data', {}).get('items', []):
                news_item = create_news_item(
                    title=item.get("title") or item.get("content_text", ""),
                    link=item.get("uri", ""),
                    source=self.source_config["name"],
                    source_type=SourceType.API.value,
                    published_at=datetime.fromtimestamp(item.get("display_time", 0)),
                    language=self.source_config["language"],
                    extra_data={
                        "item_type": "live",
                        "item_id": item.get("id")
                    }
                )
                news_items.append(news_item)
            
            # 处理新闻资讯
            for item in news_data.get('data', {}).get('items', []):
                resource_type = item.get("resource_type")
                resource = item.get("resource", {})
                if resource_type not in ["theme", "ad"] and resource.get("type") != "live" and resource.get("uri"):
                    news_item = create_news_item(
                        title=resource.get("title") or resource.get("content_short", ""),
                        link=resource.get("uri", ""),
                        source=self.source_config["name"],
                        source_type=SourceType.API.value,
                        published_at=datetime.fromtimestamp(resource.get("display_time", 0)),
                        language=self.source_config["language"],
                        extra_data={
                            "item_type": "news",
                            "item_id": resource.get("id")
                        }
                    )
                    news_items.append(news_item)
                    
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e


class FastBullCrawler(WebCrawler):
    """FastBull爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取FastBull快讯"""
        try:
            html = await self.fetch_url(self.source_config["url"])
            soup = BeautifulSoup(html, "html.parser")
            news_list = soup.select(".news-list")
            
            news_items = []
            for el in news_list:
                a = el.select_one(".title_name")
                if a is None:
                    continue
                    
                url = a.get("href")
                title_text = a.get_text()
                
                # 提取标题
                import re
                match = re.search(r"【(.+)】", title_text)
                title = match.group(1) if match else title_text
                
                date = el.get("data-date")
                if url and title and date:
                    news_item = create_news_item(
                        title=title if len(title) >= 4 else title_text,
                        link=self.source_config["url"].split('/cn/')[0] + url,
                        source=self.source_config["name"],
                        source_type=SourceType.WEB.value,
                        published_at=datetime.fromtimestamp(int(date)),
                        language=self.source_config["language"],
                        extra_data={
                            "raw_title": title_text
                        }
                    )
                    news_items.append(news_item)
                    
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e


class GelonghuiCrawler(WebCrawler):
    """格隆汇爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取格隆汇新闻"""
        try:
            html = await self.fetch_url(self.source_config["url"])
            soup = BeautifulSoup(html, "html.parser")
            news_items = []
            
            for el in soup.select(".article-content"):
                a = el.select_one(".detail-right > a")
                time_p = el.find("p", class_="time")
                
                if a:
                    url = a.get("href")
                    title = a.find("h2").get_text(strip=True) if a.find("h2") else ""
                    summary_tag = a.find("summary")
                    description = summary_tag.get_text(strip=True) if summary_tag else None
                    
                    # 解析时间
                    published_at = None
                    if time_p:
                        time_spans = time_p.find_all("span")
                        time_text_str = time_spans[-1].get_text(strip=True) if time_spans else None
                        if time_text_str:
                            published_at = self.parse_relative_time(time_text_str)
                    
                    if url and title:
                        news_item = create_news_item(
                            title=title,
                            link=self.source_config["url"].split('/news/')[0] + url,
                            source=self.source_config["name"],
                            source_type=SourceType.WEB.value,
                            content=description,
                            summary=description,
                            published_at=published_at,
                            language=self.source_config["language"]
                        )
                        news_items.append(news_item)
                        
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e
    
    def parse_relative_time(self, relative_str: str) -> datetime:
        """解析相对时间"""
        from dateparser import parse
        absolute_time = parse(relative_str)
        if absolute_time is None:
            return datetime.now()
        return absolute_time


class ReutersCrawler(CustomCrawler):
    """路透社爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取路透社新闻"""
        # 这里可以实现具体的路透社爬取逻辑
        # 暂时返回空列表
        return []


class FinancialTimesCrawler(CustomCrawler):
    """金融时报爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取金融时报新闻"""
        # 这里可以实现具体的金融时报爬取逻辑
        # 暂时返回空列表
        return []


# 更新爬虫工厂以支持具体实现
class EnhancedCrawlerFactory:
    """增强的爬虫工厂"""
    
    CRAWLER_MAPPING = {
        "jin10": Jin10Crawler,
        "toutiao": ToutiaoCrawler,
        "wallstreetcn": WallStreetCrawler,
        "fastbull": FastBullCrawler,
        "gelonghui": GelonghuiCrawler,
        "reuters": ReutersCrawler,
        "financial_times": FinancialTimesCrawler,
        "wall_street_journal": CustomCrawler,  # 使用基础自定义爬虫
        "cnbc": CustomCrawler,  # 使用基础自定义爬虫
    }
    
    @staticmethod
    def create_crawler(source_name: str, source_config: Dict[str, Any]):
        """创建具体爬虫实例"""
        if source_name in EnhancedCrawlerFactory.CRAWLER_MAPPING:
            crawler_class = EnhancedCrawlerFactory.CRAWLER_MAPPING[source_name]
            return crawler_class(source_name, source_config)
        else:
            # 对于没有具体实现的源，根据类型使用基础爬虫
            from crawler.base_crawler import CrawlerFactory
            return CrawlerFactory.create_crawler(source_name, source_config)