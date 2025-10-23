"""
新闻任务调度系统
"""
import asyncio
import time
from datetime import datetime, time as dt_time
from typing import Dict, List, Any, Optional
from enum import Enum

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from config.settings import settings
from config.sources import get_enabled_sources, SourcePriority, SourceType
from crawler.implementations import EnhancedCrawlerFactory
from models.news_item import NewsItem, NewsBatch
from db.news_storage import NewsStorage, SQLAlchemyStorage
from logging_config import logger


class TaskType(Enum):
    """任务类型"""
    HIGH_PRIORITY_CRAWL = "high_priority_crawl"
    MEDIUM_PRIORITY_CRAWL = "medium_priority_crawl"
    LOW_PRIORITY_CRAWL = "low_priority_crawl"
    FULL_CRAWL = "full_crawl"
    HEALTH_CHECK = "health_check"
    CLEANUP = "cleanup"


class NewsScheduler:
    """新闻调度器"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler({
            'apscheduler.job_defaults.coalesce': 'true',
            'apscheduler.job_defaults.max_instances': '3',
            'apscheduler.timezone': 'Asia/Shanghai'
        })
        self.storage = SQLAlchemyStorage()
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_stats: Dict[str, Dict[str, Any]] = {}
        
        self._setup_event_listeners()
        
    def _setup_event_listeners(self):
        """设置事件监听器"""
        self.scheduler.add_listener(
            self._on_job_executed,
            EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
        )
        
    def _on_job_executed(self, event):
        """任务执行回调"""
        job_id = event.job_id
        if event.exception:
            logger.error(f"调度任务 {job_id} 执行失败: {event.exception}")
        else:
            logger.debug(f"调度任务 {job_id} 执行完成")
            
    async def crawl_high_priority_sources(self):
        """爬取高优先级源"""
        logger.info("开始爬取高优先级新闻源")
        sources = {k: v for k, v in get_enabled_sources().items() 
                  if v["priority"] == SourcePriority.HIGH}
        await self._crawl_sources(sources, TaskType.HIGH_PRIORITY_CRAWL)
        
    async def crawl_medium_priority_sources(self):
        """爬取中优先级源"""
        logger.info("开始爬取中优先级新闻源")
        sources = {k: v for k, v in get_enabled_sources().items() 
                  if v["priority"] == SourcePriority.MEDIUM}
        await self._crawl_sources(sources, TaskType.MEDIUM_PRIORITY_CRAWL)
        
    async def crawl_low_priority_sources(self):
        """爬取低优先级源"""
        logger.info("开始爬取低优先级新闻源")
        sources = {k: v for k, v in get_enabled_sources().items() 
                  if v["priority"] == SourcePriority.LOW}
        await self._crawl_sources(sources, TaskType.LOW_PRIORITY_CRAWL)
        
    async def crawl_all_sources(self):
        """爬取所有源"""
        logger.info("开始全量爬取所有新闻源")
        sources = get_enabled_sources()
        await self._crawl_sources(sources, TaskType.FULL_CRAWL)
        
    async def _crawl_sources(self, sources: Dict[str, Dict], task_type: TaskType):
        """爬取指定源"""
        task_id = f"{task_type.value}_{int(time.time())}"
        
        try:
            # 记录任务开始
            self.task_stats[task_id] = {
                "type": task_type.value,
                "start_time": datetime.now(),
                "source_count": len(sources),
                "success_count": 0,
                "error_count": 0,
                "total_items": 0
            }
            
            # 并发爬取所有源
            results = {}
            for source_name, source_config in sources.items():
                try:
                    crawler = EnhancedCrawlerFactory.create_crawler(source_name, source_config)
                    async with crawler:
                        items = await crawler.crawl()
                        results[source_name] = items
                        self.task_stats[task_id]["success_count"] += 1
                        self.task_stats[task_id]["total_items"] += len(items)
                        logger.info(f"源 {source_name} 爬取成功，获取 {len(items)} 条新闻")
                        
                except Exception as e:
                    self.task_stats[task_id]["error_count"] += 1
                    logger.error(f"源 {source_name} 爬取失败: {e}")
                    results[source_name] = []
            
            # 保存到数据库
            saved_count = 0
            for source_name, items in results.items():
                if items:
                    batch = NewsBatch(
                        source=source_name,
                        items=items,
                        total_count=len(items),
                        success_count=len(items),
                        error_count=0,
                        crawl_time=datetime.now()
                    )
                    saved = await self.storage.save_batch(batch)
                    if saved:
                        saved_count += len(items)
            
            # 更新任务统计
            self.task_stats[task_id]["end_time"] = datetime.now()
            self.task_stats[task_id]["saved_count"] = saved_count
            
            logger.info(f"任务 {task_id} 完成: 成功 {self.task_stats[task_id]['success_count']} 个源, "
                       f"错误 {self.task_stats[task_id]['error_count']} 个源, "
                       f"获取 {self.task_stats[task_id]['total_items']} 条新闻, "
                       f"保存 {saved_count} 条新闻")
                       
        except Exception as e:
            logger.error(f"任务 {task_id} 执行失败: {e}")
            if task_id in self.task_stats:
                self.task_stats[task_id]["end_time"] = datetime.now()
                self.task_stats[task_id]["error"] = str(e)
                
    async def health_check(self):
        """健康检查"""
        logger.info("执行系统健康检查")
        
        # 检查数据库连接
        db_ok = await self.storage.health_check()
        
        # 检查源状态
        sources = get_enabled_sources()
        source_status = {}
        
        for source_name, source_config in sources.items():
            try:
                crawler = EnhancedCrawlerFactory.create_crawler(source_name, source_config)
                stats = crawler.get_stats()
                source_status[source_name] = {
                    "health_score": stats["health_score"],
                    "last_crawl": stats["last_crawl_time"],
                    "enabled": True
                }
            except Exception as e:
                source_status[source_name] = {
                    "health_score": 0,
                    "last_crawl": None,
                    "enabled": True,
                    "error": str(e)
                }
                
        # 记录健康状态
        health_data = {
            "timestamp": datetime.now(),
            "database_healthy": db_ok,
            "sources": source_status,
            "overall_health": db_ok and all(
                status["health_score"] > 0.5 
                for status in source_status.values() 
                if status["enabled"]
            )
        }
        
        logger.info(f"健康检查完成: 数据库 {'正常' if db_ok else '异常'}, "
                   f"源健康度: {sum(1 for s in source_status.values() if s['health_score'] > 0.5)}/{len(source_status)}")
        
        return health_data
        
    async def cleanup_old_data(self):
        """清理旧数据"""
        logger.info("开始清理旧数据")
        
        # 清理30天前的数据
        cutoff_date = datetime.now().replace(
            day=datetime.now().day - 30
        )
        
        deleted_count = await self.storage.delete_old_news(cutoff_date)
        logger.info(f"清理完成: 删除 {deleted_count} 条旧新闻")
        
        return deleted_count
        
    def setup_schedules(self):
        """设置调度任务"""
        
        # 高优先级源 - 每5分钟
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.crawl_high_priority_sources()),
            IntervalTrigger(minutes=settings.QUICK_CHECK_INTERVAL_MINUTES),
            id="high_priority_crawl",
            name="高优先级新闻爬取"
        )
        
        # 中优先级源 - 每30分钟
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.crawl_medium_priority_sources()),
            IntervalTrigger(minutes=settings.CRAWL_INTERVAL_MINUTES),
            id="medium_priority_crawl",
            name="中优先级新闻爬取"
        )
        
        # 低优先级源 - 每2小时
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.crawl_low_priority_sources()),
            IntervalTrigger(hours=2),
            id="low_priority_crawl",
            name="低优先级新闻爬取"
        )
        
        # 全量爬取 - 每天凌晨2点
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.crawl_all_sources()),
            CronTrigger(hour=2, minute=0),
            id="full_crawl",
            name="全量新闻爬取"
        )
        
        # 健康检查 - 每小时
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.health_check()),
            IntervalTrigger(hours=1),
            id="health_check",
            name="系统健康检查"
        )
        
        # 数据清理 - 每天凌晨3点
        self.scheduler.add_job(
            lambda: asyncio.create_task(self.cleanup_old_data()),
            CronTrigger(hour=3, minute=0),
            id="cleanup",
            name="数据清理"
        )
        
        logger.info("调度任务设置完成")
        
    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.setup_schedules()
            self.scheduler.start()
            logger.info("新闻调度器已启动")
            
    def shutdown(self):
        """关闭调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("新闻调度器已关闭")
            
    def get_status(self) -> Dict[str, Any]:
        """获取调度器状态"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': job.next_run_time,
                'trigger': str(job.trigger)
            })
            
        return {
            'running': self.scheduler.running,
            'jobs': jobs,
            'task_stats': self.task_stats
        }


# 全局调度器实例
news_scheduler = NewsScheduler()


async def start_scheduler():
    """启动调度器（异步版本）"""
    news_scheduler.start()
    
    # 立即执行一次健康检查
    await news_scheduler.health_check()
    
    # 立即执行一次高优先级爬取
    await news_scheduler.crawl_high_priority_sources()
    
    return news_scheduler


def stop_scheduler():
    """停止调度器"""
    news_scheduler.shutdown()