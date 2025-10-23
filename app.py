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
    logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} 正在启动...")
    
    # 初始化数据库连接
    # db_healthy = news_storage.health_check()
    # if not db_healthy:
    #     logger.error("❌ 数据库连接失败")
    # else:
    #     logger.info("✅ 数据库连接正常")
    
    # 启动调度器
    news_scheduler.start()
    logger.info("✅ 任务调度器已启动")
    
    # 立即执行一次健康检查和初始爬取
    try:
        news_scheduler.health_check()
        logger.info("✅ 系统健康检查完成")
        
        # 异步执行初始爬取，不阻塞启动
        asyncio.create_task(news_scheduler.crawl_high_priority_sources())
        logger.info("✅ 初始爬取任务已启动")
    except Exception as e:
        logger.error(f"❌ 初始检查失败: {e}")
    
    yield
    
    # 关闭时
    logger.info("🛑 应用正在关闭...")
    news_scheduler.shutdown()
    logger.info("✅ 任务调度器已关闭")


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
            "scheduler": "/api/scheduler/status"
        }
    }


@app.get("/health")
async def health():
    """健康检查端点"""
    db_healthy = await news_storage.health_check()
    scheduler_running = news_scheduler.scheduler.running
    
    return {
        "status": "healthy" if db_healthy and scheduler_running else "unhealthy",
        "database": "healthy" if db_healthy else "unhealthy",
        "scheduler": "running" if scheduler_running else "stopped",
        "timestamp": "running"
    }


def main():
    """主函数"""
    print(f"""
    🎯 {settings.APP_NAME} v{settings.APP_VERSION}
    📍 访问地址: http://localhost:8000
    📚 API文档: http://localhost:8000/docs
    🔍 健康检查: http://localhost:8000/health
    
    系统功能:
    ✅ RSS源聚合
    ✅ 多源新闻抓取  
    ✅ 智能调度系统
    ✅ RESTful API
    ✅ 实时监控
    ✅ 黑天鹅事件检测
    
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