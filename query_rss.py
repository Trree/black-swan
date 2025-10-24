#!/usr/bin/env python3
"""
RSS查询工具
用于查询和展示已抓取的RSS新闻信息
"""
import sys
import argparse
from datetime import datetime, timedelta
from typing import List, Optional

from config.settings import settings
from models.news_item import NewsQuery, NewsCategory, NewsSentiment, RiskLevel
from db.news_storage import StorageFactory


def query_news(args):
    """查询新闻"""
    storage = StorageFactory.create_storage(settings.DEFAULT_STORAGE)
    
    # 构建查询条件
    query = NewsQuery(
        limit=args.limit,
        offset=(args.page - 1) * args.limit,
        sources=args.sources if args.sources else None,
        categories=[NewsCategory(cat) for cat in args.categories] if args.categories else None,
        start_date=datetime.now() - timedelta(days=args.days) if args.days else None,
        language=args.language,
        min_importance=args.min_importance,
        sentiment=NewsSentiment(args.sentiment) if args.sentiment else None,
        risk_level=RiskLevel(args.risk_level) if args.risk_level else None
    )
    
    # 执行查询
    response = storage.query_news(query)
    
    if not response.success:
        print(f"查询失败: {response.error}")
        return
    
    # 显示结果
    print(f"\n=== 查询结果 ===")
    print(f"总计: {response.total} 条新闻")
    print(f"当前页: {response.page}/{max(1, (response.total + response.limit - 1) // response.limit)}")
    print(f"本页显示: {len(response.data)} 条")
    print("=" * 80)
    
    for i, item in enumerate(response.data, 1):
        print(f"\n{i}. [{item.source}] {item.title}")
        print(f"   链接: {item.link}")
        print(f"   发布时间: {item.published_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   分类: {item.category.value}")
        if item.author:
            print(f"   作者: {item.author}")
        if item.summary:
            summary = item.summary[:100] + "..." if len(item.summary) > 100 else item.summary
            print(f"   摘要: {summary}")
        if item.tags:
            print(f"   标签: {', '.join(item.tags)}")
        if item.sentiment:
            print(f"   情感: {item.sentiment.value}")
        if item.risk_level:
            print(f"   风险等级: {item.risk_level.value}")
        if item.black_swan_score:
            print(f"   黑天鹅指数: {item.black_swan_score:.2f}")
        print("-" * 80)


def list_sources(args):
    """列出所有新闻来源"""
    storage = StorageFactory.create_storage(settings.DEFAULT_STORAGE)
    
    # 简单的查询来获取所有来源
    query = NewsQuery(limit=1000)  # 获取足够多的数据来分析来源
    response = storage.query_news(query)
    
    if not response.success:
        print(f"查询失败: {response.error}")
        return
    
    sources = {}
    for item in response.data:
        if item.source not in sources:
            sources[item.source] = 0
        sources[item.source] += 1
    
    print("\n=== 新闻来源统计 ===")
    for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True):
        print(f"{source}: {count} 条")


def list_categories(args):
    """列出所有新闻分类"""
    storage = StorageFactory.create_storage(settings.DEFAULT_STORAGE)
    
    query = NewsQuery(limit=1000)
    response = storage.query_news(query)
    
    if not response.success:
        print(f"查询失败: {response.error}")
        return
    
    categories = {}
    for item in response.data:
        category = item.category.value
        if category not in categories:
            categories[category] = 0
        categories[category] += 1
    
    print("\n=== 新闻分类统计 ===")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        print(f"{category}: {count} 条")


def show_stats(args):
    """显示统计信息"""
    storage = StorageFactory.create_storage(settings.DEFAULT_STORAGE)
    
    query = NewsQuery(limit=1000)
    response = storage.query_news(query)
    
    if not response.success:
        print(f"查询失败: {response.error}")
        return
    
    print("\n=== 新闻统计信息 ===")
    print(f"总新闻数: {response.total}")
    
    # 按来源统计
    sources = {}
    categories = {}
    sentiments = {}
    risk_levels = {}
    
    for item in response.data:
        # 来源统计
        if item.source not in sources:
            sources[item.source] = 0
        sources[item.source] += 1
        
        # 分类统计
        category = item.category.value
        if category not in categories:
            categories[category] = 0
        categories[category] += 1
        
        # 情感统计
        if item.sentiment:
            sentiment = item.sentiment.value
            if sentiment not in sentiments:
                sentiments[sentiment] = 0
            sentiments[sentiment] += 1
        
        # 风险等级统计
        if item.risk_level:
            risk = item.risk_level.value
            if risk not in risk_levels:
                risk_levels[risk] = 0
            risk_levels[risk] += 1
    
    print(f"\n来源分布:")
    for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {source}: {count} 条")
    
    print(f"\n分类分布:")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        print(f"  {category}: {count} 条")
    
    if sentiments:
        print(f"\n情感分布:")
        for sentiment, count in sorted(sentiments.items(), key=lambda x: x[1], reverse=True):
            print(f"  {sentiment}: {count} 条")
    
    if risk_levels:
        print(f"\n风险等级分布:")
        for risk, count in sorted(risk_levels.items(), key=lambda x: x[1], reverse=True):
            print(f"  {risk}: {count} 条")


def main():
    parser = argparse.ArgumentParser(description='RSS新闻查询工具')
    subparsers = parser.add_subparsers(dest='command', help='子命令')
    
    # 查询新闻命令
    query_parser = subparsers.add_parser('query', help='查询新闻')
    query_parser.add_argument('--limit', type=int, default=20, help='每页数量 (默认: 20)')
    query_parser.add_argument('--page', type=int, default=1, help='页码 (默认: 1)')
    query_parser.add_argument('--sources', nargs='+', help='来源过滤')
    query_parser.add_argument('--categories', nargs='+', help='分类过滤')
    query_parser.add_argument('--days', type=int, help='最近N天的新闻')
    query_parser.add_argument('--language', help='语言过滤 (zh/en)')
    query_parser.add_argument('--min-importance', type=int, help='最小重要性 (1-5)')
    query_parser.add_argument('--sentiment', choices=['positive', 'negative', 'neutral'], help='情感过滤')
    query_parser.add_argument('--risk-level', choices=['low', 'medium', 'high'], help='风险等级过滤')
    
    # 列出来源命令
    subparsers.add_parser('sources', help='列出所有新闻来源')
    
    # 列出分类命令
    subparsers.add_parser('categories', help='列出所有新闻分类')
    
    # 统计信息命令
    subparsers.add_parser('stats', help='显示统计信息')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 执行对应的命令
    if args.command == 'query':
        query_news(args)
    elif args.command == 'sources':
        list_sources(args)
    elif args.command == 'categories':
        list_categories(args)
    elif args.command == 'stats':
        show_stats(args)


if __name__ == '__main__':
    main()