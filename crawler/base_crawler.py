"""
爬虫基类
"""
import asyncio
import hashlib
import time
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config.settings import settings
from models.news_item import NewsItem, create_news_item
from config.sources import SourceType


class BaseCrawler(ABC):
    """爬虫基类"""
    
    def __init__(self, source_name: str, source_config: Dict[str, Any]):
        self.source_name = source_name
        self.source_config = source_config
        self.session: Optional[aiohttp.ClientSession] = None
        self.last_crawl_time: Optional[datetime] = None
        self.error_count = 0
        self.success_count = 0
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={
                'User-Agent': settings.USER_AGENT,
            },
            timeout=aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            
    def generate_id(self, title: str, link: str) -> str:
        """生成新闻ID"""
        content = f"{self.source_name}_{title}_{link}"
        return hashlib.md5(content.encode()).hexdigest()
    
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(aiohttp.ClientError)
    )
    async def fetch_url(self, url: str, params: Optional[Dict] = None) -> str:
        """获取URL内容"""
        if not self.session:
            raise RuntimeError("Session not initialized")
            
        async with self.session.get(url, params=params) as response:
            response.raise_for_status()
            return await response.text()
            
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(aiohttp.ClientError)
    )
    async def fetch_json(self, url: str, params: Optional[Dict] = None) -> Any:
        """获取JSON数据"""
        if not self.session:
            raise RuntimeError("Session not initialized")
            
        async with self.session.get(url, params=params) as response:
            response.raise_for_status()
            return await response.json()
    
    @abstractmethod
    async def crawl(self) -> List[NewsItem]:
        """爬取新闻数据"""
        pass
        
    def get_source_info(self) -> Dict[str, Any]:
        """获取源信息"""
        return {
            "name": self.source_name,
            "type": self.source_config["type"].value,
            "url": self.source_config["url"],
            "priority": self.source_config["priority"].value,
            "language": self.source_config["language"]
        }
        
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "source": self.source_name,
            "last_crawl_time": self.last_crawl_time,
            "error_count": self.error_count,
            "success_count": self.success_count,
            "health_score": self.calculate_health_score()
        }
        
    def calculate_health_score(self) -> float:
        """计算健康分数"""
        total_attempts = self.error_count + self.success_count
        if total_attempts == 0:
            return 1.0
        return self.success_count / total_attempts


class RSSCrawler(BaseCrawler):
    """RSS爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取RSS新闻"""
        import feedparser
        
        try:
            rss_content = await self.fetch_url(self.source_config["url"])
            feed = feedparser.parse(rss_content)
            
            news_items = []
            for entry in feed.entries:
                # 解析发布时间
                published_at = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    published_at = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    published_at = datetime(*entry.updated_parsed[:6])
                    
                # 获取内容
                content = None
                if hasattr(entry, 'content'):
                    content = entry.content[0].value if entry.content else None
                elif hasattr(entry, 'summary'):
                    content = entry.summary
                elif hasattr(entry, 'description'):
                    content = entry.description
                    
                news_item = create_news_item(
                    title=entry.title,
                    link=entry.link,
                    source=self.source_config["name"],
                    source_type=SourceType.RSS.value,
                    content=content,
                    summary=getattr(entry, 'summary', None),
                    published_at=published_at,
                    author=getattr(entry, 'author', None),
                    language=self.source_config["language"]
                )
                news_items.append(news_item)
                
            self.success_count += 1
            self.last_crawl_time = datetime.now()
            return news_items
            
        except Exception as e:
            self.error_count += 1
            raise e


class APICrawler(BaseCrawler):
    """API爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取API新闻"""
        # 具体的API解析逻辑在子类中实现
        raise NotImplementedError("APICrawler must implement crawl method")


class WebCrawler(BaseCrawler):
    """网页爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取网页新闻"""
        # 具体的网页解析逻辑在子类中实现
        raise NotImplementedError("WebCrawler must implement crawl method")


class CustomCrawler(BaseCrawler):
    """自定义爬虫"""
    
    async def crawl(self) -> List[NewsItem]:
        """爬取自定新闻"""
        # 具体的自定义解析逻辑在子类中实现
        raise NotImplementedError("CustomCrawler must implement crawl method")


# 爬虫工厂
class CrawlerFactory:
    """爬虫工厂类"""
    
    @staticmethod
    def create_crawler(source_name: str, source_config: Dict[str, Any]) -> BaseCrawler:
        """创建爬虫实例"""
        crawler_type = source_config["type"]
        
        if crawler_type == SourceType.RSS:
            return RSSCrawler(source_name, source_config)
        elif crawler_type == SourceType.API:
            return APICrawler(source_name, source_config)
        elif crawler_type == SourceType.WEB:
            return WebCrawler(source_name, source_config)
        elif crawler_type == SourceType.CUSTOM:
            return CustomCrawler(source_name, source_config)
        else:
            raise ValueError(f"Unknown crawler type: {crawler_type}")


# 工具函数
async def crawl_single_source(source_name: str, source_config: Dict[str, Any]) -> List[NewsItem]:
    """爬取单个源"""
    crawler = CrawlerFactory.create_crawler(source_name, source_config)
    async with crawler:
        return await crawler.crawl()


async def crawl_multiple_sources(sources: Dict[str, Dict[str, Any]]) -> Dict[str, List[NewsItem]]:
    """并发爬取多个源"""
    tasks = []
    source_names = []
    
    for source_name, source_config in sources.items():
        if source_config["enabled"]:
            tasks.append(crawl_single_source(source_name, source_config))
            source_names.append(source_name)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 处理结果
    final_results = {}
    for source_name, result in zip(source_names, results):
        if isinstance(result, Exception):
            print(f"Error crawling {source_name}: {result}")
            final_results[source_name] = []
        else:
            final_results[source_name] = result
            
    return final_results