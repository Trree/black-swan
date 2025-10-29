"""
RSS聚合系统主入口点
重构版本 - 统一管理和展示多源新闻数据
"""
import asyncio
import uvicorn
from contextlib import asynccontextmanager

from fastapi import FastAPI

from config.settings import settings
from api.main import app as api_app
from scheduler.news_scheduler import news_scheduler
from db.news_storage import news_storage
from logging_config import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info(f" {settings.APP_NAME} v{settings.APP_VERSION} 正在启动...")
    
    # 初始化数据库连接
    db_healthy = news_storage.health_check()
    if not db_healthy:
        logger.error("数据库连接失败")
    else:
        logger.info("数据库连接正常")
    
    # 启动调度器
    news_scheduler.start()
    logger.info("任务调度器已启动")
    
    # 立即执行一次健康检查和初始爬取
    try:
        news_scheduler.health_check()
        logger.info("系统健康检查完成")
        
        # 异步执行初始爬取，不阻塞启动
        asyncio.create_task(news_scheduler.run_immediate_crawl())
        logger.info("初始爬取任务已启动")
    except Exception as e:
        logger.error(f"初始检查失败: {e}")
    
    yield
    
    # 关闭时
    logger.info("应用正在关闭...")
    news_scheduler.shutdown()
    logger.info("任务调度器已关闭")


# 创建主应用
app = FastAPI(
    title=settings.APP_NAME,
    description="重构版RSS聚合和新闻监控系统",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 挂载API路由
app.mount("/api", api_app)

# 添加根路由
@app.get("/")
async def root():
    """系统根路径"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "endpoints": {
            "api_docs": "/docs",
            "api_redoc": "/redoc",
            "health_check": "/api/health",
            "news": "/api/news",
            "sources": "/api/sources",
            "scheduler": "/api/scheduler/status",
            "rss_news": "/rss",
            "rss_latest": "/rss/latest",
            "rss_sources": "/rss/sources",
            "rss_by_source": "/rss/source/{source_name}",
            "rss_latest_by_source": "/rss/source/{source_name}/latest"
        }
    }


@app.get("/health")
async def health():
    """健康检查端点"""
    db_healthy = news_storage.health_check()
    scheduler_running = news_scheduler.scheduler.running
    
    return {
        "status": "healthy" if db_healthy and scheduler_running else "unhealthy",
        "database": "healthy" if db_healthy else "unhealthy",
        "scheduler": "running" if scheduler_running else "stopped",
        "timestamp": "running"
    }


@app.get("/rss")
async def get_rss_news(
    limit: int = 600,
    hours: int = 24,
    sources: str = None
):
    """获取RSS新闻数据"""
    from datetime import datetime, timedelta
    from models.news_item import NewsQuery
    
    # 构建查询条件
    query = NewsQuery(
        limit=limit,
        offset=0,
        start_date=datetime.now() - timedelta(hours=hours),
        sources=sources.split(",") if sources else None
    )
    
    response = news_storage.query_news(query)
    
    # 转换为简单的RSS格式
    rss_data = {
        "status": "success" if response.success else "error",
        "count": len(response.data),
        "total": response.total,
        "news": []
    }
    
    for item in response.data:
        rss_data["news"].append({
            "id": item.id,
            "title": item.title,
            "source": item.source,
            "link": item.link,
            "published_at": item.published_at.isoformat() if item.published_at else None,
            "summary": item.summary or item.content[:200] + "..." if item.content else "",
            "category": item.category.value if item.category else "unknown",
            "author": item.author,
            "tags": item.tags
        })
    
    return rss_data


@app.get("/rss/latest")
async def get_latest_rss():
    """获取最新RSS新闻（简化版）"""
    from datetime import datetime, timedelta
    from models.news_item import NewsQuery
    
    query = NewsQuery(
        limit=10,
        offset=0,
        start_date=datetime.now() - timedelta(hours=24)
    )
    
    response = news_storage.query_news(query)
    
    return {
        "status": "success" if response.success else "error",
        "count": len(response.data),
        "data": [
            {
                "title": item.title,
                "source": item.source,
                "link": item.link,
                "time": item.published_at.strftime("%Y-%m-%d %H:%M") if item.published_at else "",
                "summary": (item.summary or item.content or "")[:100] + "..."
            }
            for item in response.data
        ]
    }


@app.get("/rss/sources")
async def get_rss_sources():
    """获取RSS数据源状态"""
    from config.sources import get_enabled_sources
    
    sources = get_enabled_sources()
    source_list = []
    
    for name, config in sources.items():
        source_list.append({
            "name": name,
            "type": config["type"].value,
            "url": config.get("url", ""),
            "enabled": config["enabled"],
            "priority": config["priority"].value
        })
    
    return {
        "sources": source_list,
        "total": len(source_list),
        "enabled": len([s for s in source_list if s["enabled"]])
    }


@app.get("/rss/source/{source_name}")
async def get_rss_by_source(
    source_name: str,
    limit: int = 20,
    hours: int = 24
):
    """获取指定来源的RSS新闻数据"""
    from datetime import datetime, timedelta
    from models.news_item import NewsQuery
    
    # 构建查询条件
    query = NewsQuery(
        limit=limit,
        offset=0,
        start_date=datetime.now() - timedelta(hours=hours),
        sources=[source_name]
    )
    
    response = news_storage.query_news(query)
    
    # 转换为简单的RSS格式
    rss_data = {
        "status": "success" if response.success else "error",
        "source": source_name,
        "count": len(response.data),
        "total": response.total,
        "news": []
    }
    
    for item in response.data:
        rss_data["news"].append({
            "id": item.id,
            "title": item.title,
            "source": item.source,
            "link": item.link,
            "published_at": item.published_at.isoformat() if item.published_at else None,
            "summary": item.summary or item.content[:200] + "..." if item.content else "",
            "category": item.category.value if item.category else "unknown",
            "author": item.author,
            "tags": item.tags
        })
    
    return rss_data


@app.get("/rss/source/{source_name}/latest")
async def get_latest_rss_by_source(source_name: str, limit: int = 10):
    """获取指定来源的最新RSS新闻（简化版）"""
    from datetime import datetime, timedelta
    from models.news_item import NewsQuery
    
    query = NewsQuery(
        limit=limit,
        offset=0,
        start_date=datetime.now() - timedelta(hours=24),
        sources=[source_name]
    )
    print("query:", query)
    response = news_storage.query_news(query)
    
    return {
        "status": "success" if response.success else "error",
        "source": source_name,
        "count": len(response.data),
        "data": [
            {
                "title": item.title,
                "source": item.source,
                "link": item.link,
                "time": item.published_at.strftime("%Y-%m-%d %H:%M") if item.published_at else "",
                "summary": (item.summary or item.content or "")[:100] + "..."
            }
            for item in response.data
        ]
    }


def main():
    """主函数"""
    print(f"""
     {settings.APP_NAME} v{settings.APP_VERSION}
    访问地址: http://localhost:8000
    API文档: http://localhost:8000/docs
    健康检查: http://localhost:8000/health
    RSS数据: http://localhost:8000/rss
    
    系统功能:
     RSS源聚合
     多源新闻抓取
     智能调度系统
     RESTful API
     实时监控
     黑天鹅事件检测
     RSS数据接口
    
    按 Ctrl+C 停止服务
    """)
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
        access_log=True
    )


if __name__ == "__main__":
    main()