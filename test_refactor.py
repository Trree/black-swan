"""
重构代码测试脚本
"""
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


async def test_basic_imports():
    """测试基础导入"""
    print("🧪 测试基础模块导入...")
    
    try:
        from config.settings import settings
        from config.sources import get_enabled_sources
        from models.news_item import NewsItem, create_news_item
        from crawler.base_crawler import BaseCrawler, CrawlerFactory
        from crawler.implementations import EnhancedCrawlerFactory
        from db.news_storage import news_storage
        from scheduler.news_scheduler import NewsScheduler
        from logging_config import logger
        
        print("✅ 所有基础模块导入成功")
        return True
    except Exception as e:
        print(f"❌ 模块导入失败: {e}")
        return False


async def test_config_system():
    """测试配置系统"""
    print("\n🧪 测试配置系统...")
    
    try:
        from config.settings import settings
        from config.sources import get_enabled_sources
        
        print(f"✅ 应用名称: {settings.APP_NAME}")
        print(f"✅ 数据库URL: {settings.DATABASE_URL}")
        print(f"✅ 启用源数量: {len(get_enabled_sources())}")
        
        # 测试源配置
        sources = get_enabled_sources()
        for name, config in list(sources.items())[:3]:  # 只显示前3个
            print(f"  - {name}: {config['name']} ({config['type'].value})")
        
        return True
    except Exception as e:
        print(f"❌ 配置系统测试失败: {e}")
        return False


async def test_data_models():
    """测试数据模型"""
    print("\n🧪 测试数据模型...")
    
    try:
        from models.news_item import NewsItem, create_news_item
        from datetime import datetime
        
        # 测试创建新闻条目
        news_item = create_news_item(
            title="测试新闻标题",
            link="https://example.com/test",
            source="测试源",
            source_type="test",
            content="测试新闻内容",
            published_at=datetime.now()
        )
        
        print(f"✅ 新闻条目创建成功: {news_item.title}")
        print(f"✅ 新闻ID: {news_item.id}")
        print(f"✅ 发布时间: {news_item.published_at}")
        
        # 测试序列化
        item_dict = news_item.model_dump_json()
        print(f"✅ 序列化成功，字段数: {len(item_dict)}")
        
        return True
    except Exception as e:
        print(f"❌ 数据模型测试失败: {e}")
        return False


async def test_crawler_factory():
    """测试爬虫工厂"""
    print("\n🧪 测试爬虫工厂...")
    
    try:
        from config.sources import get_enabled_sources
        from crawler.implementations import EnhancedCrawlerFactory
        
        sources = get_enabled_sources()
        test_source = list(sources.keys())[0]  # 取第一个源测试
        
        print(f"✅ 测试源: {test_source}")
        
        crawler = EnhancedCrawlerFactory.create_crawler(
            test_source, 
            sources[test_source]
        )
        
        print(f"✅ 爬虫创建成功: {crawler.__class__.__name__}")
        print(f"✅ 源信息: {crawler.get_source_info()}")
        
        return True
    except Exception as e:
        print(f"❌ 爬虫工厂测试失败: {e}")
        return False


async def test_storage_system():
    """测试存储系统"""
    print("\n🧪 测试存储系统...")
    
    try:
        from db.news_storage import news_storage
        
        # 测试健康检查
        healthy = await news_storage.health_check()
        print(f"✅ 存储系统健康: {healthy}")
        
        # 测试基本查询
        from models.news_item import NewsQuery
        query = NewsQuery(limit=5)
        response = await news_storage.query_news(query)
        
        print(f"✅ 查询测试成功: {response.message}")
        print(f"✅ 找到新闻数量: {response.total}")
        
        return True
    except Exception as e:
        print(f"❌ 存储系统测试失败: {e}")
        return False


async def test_scheduler():
    """测试调度器"""
    print("\n🧪 测试调度器...")
    
    try:
        from scheduler.news_scheduler import NewsScheduler
        
        scheduler = NewsScheduler()
        print("✅ 调度器实例化成功")
        
        status = scheduler.get_status()
        print(f"✅ 调度器状态: {'运行中' if status['running'] else '已停止'}")
        print(f"✅ 任务数量: {len(status['jobs'])}")
        
        # 注意：这里不实际启动调度器，只是测试实例化
        return True
    except Exception as e:
        print(f"❌ 调度器测试失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("🚀 开始重构代码测试...")
    print("=" * 50)
    
    tests = [
        test_basic_imports,
        test_config_system,
        test_data_models,
        test_crawler_factory,
        test_storage_system,
        test_scheduler
    ]
    
    results = []
    for test in tests:
        result = await test()
        results.append(result)
    
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    print(f"✅ 通过: {sum(results)}/{len(results)}")
    print(f"❌ 失败: {len(results) - sum(results)}/{len(results)}")
    
    if all(results):
        print("\n🎉 所有测试通过！重构代码可以正常运行。")
        print("\n💡 下一步:")
        print("1. 运行 'python app.py' 启动Web服务")
        print("2. 访问 http://localhost:8000 查看系统状态")
        print("3. 访问 http://localhost:8000/docs 查看API文档")
    else:
        print("\n⚠️  部分测试失败，请检查相关模块。")
    
    return all(results)


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)