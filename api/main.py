"""
FastAPI 主应用
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import FastAPI, Query, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from config.settings import settings
from config.sources import get_enabled_sources
from models.news_item import NewsItem, NewsQuery, NewsResponse
from db.news_storage import news_storage
from scheduler.news_scheduler import news_scheduler
from crawler.implementations import EnhancedCrawlerFactory
from crawler.base_crawler import crawl_multiple_sources


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    description="RSS聚合和新闻监控系统",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 依赖注入
async def get_storage():
    """获取存储实例"""
    return news_storage


async def get_scheduler():
    """获取调度器实例"""
    return news_scheduler


@app.get("/", response_class=HTMLResponse)
async def root():
    """根路径，显示系统信息"""
    html_content = f"""
    <html>
        <head>
            <title>{settings.APP_NAME}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                .header {{ background: #f5f5f5; padding: 20px; border-radius: 5px; }}
                .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
                .stat-card {{ background: white; padding: 20px; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .links {{ margin-top: 20px; }}
                .link {{ display: inline-block; margin-right: 10px; padding: 10px 15px; background: #007bff; color: white; text-decoration: none; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{settings.APP_NAME}</h1>
                    <p>版本: {settings.APP_VERSION}</p>
                </div>
                
                <div class="stats">
                    <div class="stat-card">
                        <h3>系统状态</h3>
                        <p>运行中: 是</p>
                        <p>调试模式: {settings.DEBUG}</p>
                    </div>
                    <div class="stat-card">
                        <h3>数据源</h3>
                        <p>启用源: {len(get_enabled_sources())}</p>
                        <p>语言: 中文/英文</p>
                    </div>
                    <div class="stat-card">
                        <h3>API文档</h3>
                        <p><a href="/docs" class="link">Swagger UI</a></p>
                        <p><a href="/redoc" class="link">ReDoc</a></p>
                    </div>
                </div>
                
                <div class="links">
                    <h3>快速链接</h3>
                    <a href="/api/news" class="link">查看新闻</a>
                    <a href="/api/sources" class="link">数据源状态</a>
                    <a href="/api/scheduler/status" class="link">调度器状态</a>
                    <a href="/api/health" class="link">系统健康</a>
                </div>
            </div>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/api/health")
async def health_check():
    """系统健康检查"""
    db_healthy = await news_storage.health_check()
    scheduler_running = news_scheduler.scheduler.running
    
    return {
        "status": "healthy" if db_healthy and scheduler_running else "unhealthy",
        "timestamp": datetime.now(),
        "components": {
            "database": "healthy" if db_healthy else "unhealthy",
            "scheduler": "running" if scheduler_running else "stopped"
        },
        "version": settings.APP_VERSION
    }


@app.get("/api/sources")
async def get_sources():
    """获取所有数据源状态"""
    sources = get_enabled_sources()
    source_status = []
    
    for source_name, source_config in sources.items():
        try:
            crawler = EnhancedCrawlerFactory.create_crawler(source_name, source_config)
            stats = crawler.get_stats()
            
            status = SourceStatus(
                source=source_name,
                enabled=source_config["enabled"],
                last_success=stats["last_crawl_time"],
                last_error=None,  # 可以从错误日志中获取
                error_count=stats["error_count"],
                success_count=stats["success_count"],
                avg_response_time=None,  # 需要额外统计
                health_score=stats["health_score"]
            )
            source_status.append(status.dict())
        except Exception as e:
            source_status.append(status.dict())
    
    return {
        "sources": source_status,
        "total": len(source_status),
        "enabled": len([s for s in source_status if s["enabled"]])
    }


@app.get("/api/scheduler/status")
async def get_scheduler_status(scheduler=Depends(get_scheduler)):
    """获取调度器状态"""
    return scheduler.get_status()


@app.post("/api/scheduler/start")
async def start_scheduler(scheduler=Depends(get_scheduler)):
    """启动调度器"""
    if scheduler.scheduler.running:
        raise HTTPException(status_code=400, detail="调度器已经在运行")
    
    scheduler.start()
    return {"message": "调度器已启动", "status": "running"}


@app.post("/api/scheduler/stop")
async def stop_scheduler(scheduler=Depends(get_scheduler)):
    """停止调度器"""
    if not scheduler.scheduler.running:
        raise HTTPException(status_code=400, detail="调度器未在运行")
    
    scheduler.shutdown()
    return {"message": "调度器已停止", "status": "stopped"}


@app.get("/api/news", response_model=NewsResponse)
async def get_news(
    sources: Optional[List[str]] = Query(None, description="指定来源"),
    categories: Optional[List[str]] = Query(None, description="分类过滤"),
    start_date: Optional[datetime] = Query(None, description="开始时间"),
    end_date: Optional[datetime] = Query(None, description="结束时间"),
    keywords: Optional[List[str]] = Query(None, description="关键词"),
    sentiment: Optional[str] = Query(None, description="情感过滤"),
    risk_level: Optional[str] = Query(None, description="风险等级过滤"),
    min_importance: Optional[int] = Query(None, ge=1, le=10, description="最小重要性"),
    language: Optional[str] = Query(None, description="语言过滤"),
    limit: int = Query(50, ge=1, le=1000, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    storage=Depends(get_storage)
):
    """查询新闻"""
    from models.news_item import NewsCategory, NewsSentiment, RiskLevel
    
    # 转换查询参数
    query = NewsQuery(
        sources=sources,
        categories=[NewsCategory(c) for c in categories] if categories else None,
        start_date=start_date,
        end_date=end_date,
        keywords=keywords,
        sentiment=NewsSentiment(sentiment) if sentiment else None,
        risk_level=RiskLevel(risk_level) if risk_level else None,
        min_importance=min_importance,
        language=language,
        limit=limit,
        offset=offset
    )
    
    return await storage.query_news(query)


@app.get("/api/news/latest")
async def get_latest_news(
    hours: int = Query(24, ge=1, le=168, description="最近几小时"),
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    storage=Depends(get_storage)
):
    """获取最新新闻"""
    start_date = datetime.now() - timedelta(hours=hours)
    
    query = NewsQuery(
        start_date=start_date,
        limit=limit,
        offset=0
    )
    
    return await storage.query_news(query)


@app.get("/api/news/black-swan")
async def get_black_swan_news(
    days: int = Query(7, ge=1, le=30, description="最近几天"),
    limit: int = Query(20, ge=1, le=100, description="返回数量限制"),
    storage=Depends(get_storage)
):
    """获取黑天鹅事件新闻"""
    start_date = datetime.now() - timedelta(days=days)
    
    query = NewsQuery(
        start_date=start_date,
        risk_level="high",  # 高风险等级
        limit=limit,
        offset=0
    )
    
    return await storage.query_news(query)


@app.get("/api/news/{news_id}")
async def get_news_by_id(news_id: str, storage=Depends(get_storage)):
    """根据ID获取新闻详情"""
    news_item = await storage.get_item(news_id)
    if not news_item:
        raise HTTPException(status_code=404, detail="新闻未找到")
    
    return news_item


@app.post("/api/crawl/now")
async def crawl_now(
    sources: Optional[List[str]] = Query(None, description="指定来源，为空则爬取所有启用源")
):
    """立即执行爬取任务"""
    try:
        if sources:
            # 爬取指定源
            enabled_sources = get_enabled_sources()
            selected_sources = {name: config for name, config in enabled_sources.items() 
                              if name in sources}
        else:
            # 爬取所有启用源
            selected_sources = get_enabled_sources()
        
        results = await crawl_multiple_sources(selected_sources)
        
        # 保存结果
        saved_count = 0
        for source_name, items in results.items():
            if items:
                from models.news_item import NewsBatch
                batch = NewsBatch(
                    source=source_name,
                    items=items,
                    total_count=len(items),
                    success_count=len(items),
                    error_count=0,
                    crawl_time=datetime.now()
                )
                saved = await news_storage.save_batch(batch)
                if saved:
                    saved_count += len(items)
        
        return {
            "message": "爬取任务完成",
            "sources_crawled": len(results),
            "items_found": sum(len(items) for items in results.values()),
            "items_saved": saved_count,
            "results": {name: len(items) for name, items in results.items()}
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"爬取失败: {str(e)}")


@app.get("/api/stats")
async def get_system_stats(storage=Depends(get_storage)):
    """获取系统统计信息"""
    # 获取最近24小时的新闻统计
    yesterday = datetime.now() - timedelta(days=1)
    query = NewsQuery(start_date=yesterday, limit=1000)
    response = await storage.query_news(query)
    
    # 按来源统计
    sources_stats = {}
    if response.data:
        for item in response.data:
            source = item.source
            if source not in sources_stats:
                sources_stats[source] = 0
            sources_stats[source] += 1
    
    return {
        "period": "last_24_hours",
        "total_news": response.total,
        "sources_distribution": sources_stats,
        "black_swan_count": len([item for item in response.data if item.black_swan_score and item.black_swan_score > settings.BLACK_SWAN_THRESHOLD]),
        "timestamp": datetime.now()
    }


# 启动事件
@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    print(f"{settings.APP_NAME} v{settings.APP_VERSION} 正在启动...")
    
    # 启动调度器
    news_scheduler.start()
    
    # 执行一次健康检查
    await news_storage.health_check()
    
    print("应用启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    print("应用正在关闭...")
    
    # 关闭调度器
    news_scheduler.shutdown()
    
    print("应用已关闭")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )