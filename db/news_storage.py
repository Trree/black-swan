"""
新闻数据存储层
"""
import json
import time
from datetime import datetime
from typing import List, Optional, Dict, Any
from abc import ABC, abstractmethod

from sqlalchemy import create_engine, Column, String, Text, DateTime, Integer, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from config.settings import settings
from models.news_item import NewsItem, NewsBatch, NewsQuery, NewsResponse

# 创建数据库基类
Base = declarative_base()


class NewsArticleDB(Base):
    """新闻文章数据库模型"""
    __tablename__ = 'news_articles'
    
    id = Column(String(255), primary_key=True)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    summary = Column(Text)
    link = Column(String(2048), nullable=False)
    
    # 来源信息
    source = Column(String(255), nullable=False)
    source_type = Column(String(50), nullable=False)
    source_url = Column(String(2048))
    
    # 时间信息
    published_at = Column(DateTime)
    crawled_at = Column(DateTime, nullable=False)
    
    # 分类信息
    category = Column(String(50), default='unknown')
    tags = Column(Text)  # JSON格式存储
    
    # 媒体信息
    image_url = Column(String(2048))
    video_url = Column(String(2048))
    author = Column(String(255))
    
    # 分析结果
    sentiment = Column(String(20))
    sentiment_score = Column(Float)
    black_swan_score = Column(Float)
    risk_level = Column(String(20))
    
    # 元数据
    language = Column(String(10), default='zh')
    country = Column(String(50))
    importance = Column(Integer, default=1)
    
    # 扩展字段
    extra_data = Column(Text)  # JSON格式存储
    
    # 索引字段
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_processed = Column(Boolean, default=False)
    is_black_swan = Column(Boolean, default=False)


class NewsStorage(ABC):
    """新闻存储抽象基类"""
    
    @abstractmethod
    def save_item(self, item: NewsItem) -> bool:
        """保存单个新闻条目"""
        pass
        
    @abstractmethod
    def save_batch(self, batch: NewsBatch) -> bool:
        """保存新闻批次"""
        pass
        
    @abstractmethod
    def get_item(self, item_id: str) -> Optional[NewsItem]:
        """根据ID获取新闻条目"""
        pass
        
    @abstractmethod
    def query_news(self, query: NewsQuery) -> NewsResponse:
        """查询新闻"""
        pass
        
    @abstractmethod
    def delete_old_news(self, cutoff_date: datetime) -> int:
        """删除旧新闻"""
        pass
        
    @abstractmethod
    def health_check(self) -> bool:
        """健康检查"""
        pass


class SQLAlchemyStorage(NewsStorage):
    """基于SQLAlchemy的新闻存储"""
    
    def __init__(self):
        self.engine = create_engine(settings.DATABASE_URL)
        self.Session = sessionmaker(bind=self.engine)
        self._create_tables()
        
    def _create_tables(self):
        """创建数据表"""
        Base.metadata.create_all(self.engine)
        
    def _news_item_to_db(self, item: NewsItem) -> NewsArticleDB:
        """新闻条目转数据库模型"""
        return NewsArticleDB(
            id=item.id,
            title=item.title,
            content=item.content,
            summary=item.summary,
            link=item.link,
            source=item.source,
            source_type=item.source_type,
            source_url=item.source_url,
            published_at=item.published_at,
            crawled_at=item.crawled_at,
            category=item.category.value,
            tags=json.dumps(item.tags, ensure_ascii=False),
            image_url=item.image_url,
            video_url=item.video_url,
            author=item.author,
            sentiment=item.sentiment.value if item.sentiment else None,
            sentiment_score=item.sentiment_score,
            black_swan_score=item.black_swan_score,
            risk_level=item.risk_level.value if item.risk_level else None,
            language=item.language,
            country=item.country,
            importance=item.importance,
            extra_data=json.dumps(item.extra_data, ensure_ascii=False),
            is_black_swan=item.black_swan_score and item.black_swan_score > settings.BLACK_SWAN_THRESHOLD
        )
        
    def _db_to_news_item(self, db_item: NewsArticleDB) -> NewsItem:
        """数据库模型转新闻条目"""
        from models.news_item import NewsCategory, NewsSentiment, RiskLevel
        
        return NewsItem(
            id=db_item.id,
            title=db_item.title,
            content=db_item.content,
            summary=db_item.summary,
            link=db_item.link,
            source=db_item.source,
            source_type=db_item.source_type,
            source_url=db_item.source_url,
            published_at=db_item.published_at,
            crawled_at=db_item.crawled_at,
            category=NewsCategory(db_item.category),
            tags=json.loads(db_item.tags) if db_item.tags else [],
            image_url=db_item.image_url,
            video_url=db_item.video_url,
            author=db_item.author,
            sentiment=NewsSentiment(db_item.sentiment) if db_item.sentiment else None,
            sentiment_score=db_item.sentiment_score,
            black_swan_score=db_item.black_swan_score,
            risk_level=RiskLevel(db_item.risk_level) if db_item.risk_level else None,
            language=db_item.language,
            country=db_item.country,
            importance=db_item.importance,
            extra_data=json.loads(db_item.extra_data) if db_item.extra_data else {}
        )
        
    def save_item(self, item: NewsItem) -> bool:
        """保存单个新闻条目"""
        session = self.Session()
        try:
            # 检查是否已存在
            existing = session.query(NewsArticleDB).filter_by(id=item.id).first()
            if existing:
                # 更新现有记录
                db_item = self._news_item_to_db(item)
                for key, value in db_item.__dict__.items():
                    if not key.startswith('_') and key != 'id':
                        setattr(existing, key, value)
                existing.updated_at = datetime.now()
            else:
                # 插入新记录
                db_item = self._news_item_to_db(item)
                session.add(db_item)
                
            session.commit()
            return True
            
        except Exception as e:
            session.rollback()
            print(f"保存新闻条目失败: {e}")
            return False
        finally:
            session.close()
            
    def save_batch(self, batch: NewsBatch) -> bool:
        """保存新闻批次"""
        session = self.Session()
        try:
            saved_count = 0
            for item in batch.items:
                if self.save_item(item):
                    saved_count += 1
                    
            print(f"批次保存完成: {saved_count}/{len(batch.items)} 条新闻")
            return saved_count > 0
            
        except Exception as e:
            print(f"保存新闻批次失败: {e}")
            return False
        finally:
            session.close()
            
    def get_item(self, item_id: str) -> Optional[NewsItem]:
        """根据ID获取新闻条目"""
        session = self.Session()
        try:
            db_item = session.query(NewsArticleDB).filter_by(id=item_id).first()
            if db_item:
                return self._db_to_news_item(db_item)
            return None
        finally:
            session.close()
            
    def query_news(self, query: NewsQuery) -> NewsResponse:
        """查询新闻"""
        session = self.Session()
        try:
            # 构建查询
            db_query = session.query(NewsArticleDB)
            

            print("query source:", query.source)
            if query.sources:
                db_query = db_query.filter(NewsArticleDB.source.in_(query.sources))
                
            # 分类过滤
            if query.categories:
                db_query = db_query.filter(NewsArticleDB.category.in_([c.value for c in query.categories]))
                
            # 时间过滤
            if query.start_date:
                db_query = db_query.filter(NewsArticleDB.published_at >= query.start_date)
            if query.end_date:
                db_query = db_query.filter(NewsArticleDB.published_at <= query.end_date)
                
            # 语言过滤
            if query.language:
                db_query = db_query.filter(NewsArticleDB.language == query.language)
                
            # 重要性过滤
            if query.min_importance:
                db_query = db_query.filter(NewsArticleDB.importance >= query.min_importance)
                
            # 情感过滤
            if query.sentiment:
                db_query = db_query.filter(NewsArticleDB.sentiment == query.sentiment.value)
                
            # 风险等级过滤
            if query.risk_level:
                db_query = db_query.filter(NewsArticleDB.risk_level == query.risk_level.value)
                
            # 获取总数
            total = db_query.count()
            
            # 分页
            db_query = db_query.order_by(NewsArticleDB.published_at.desc())
            db_query = db_query.offset(query.offset).limit(query.limit)
            
            # 执行查询
            print("query:", db_query)
            db_items = db_query.all()
            news_items = [self._db_to_news_item(item) for item in db_items]
            
            return NewsResponse(
                success=True,
                data=news_items,
                total=total,
                page=query.offset // query.limit + 1 if query.limit > 0 else 1,
                limit=query.limit,
                message=f"查询到 {len(news_items)} 条新闻"
            )
            
        except Exception as e:
            return NewsResponse(
                success=False,
                data=[],
                total=0,
                page=1,
                limit=query.limit,
                error=str(e)
            )
        finally:
            session.close()
            
    def delete_old_news(self, cutoff_date: datetime) -> int:
        """删除旧新闻"""
        session = self.Session()
        try:
            result = session.query(NewsArticleDB).filter(NewsArticleDB.published_at < cutoff_date).delete()
            session.commit()
            return result
        except Exception as e:
            session.rollback()
            print(f"删除旧新闻失败: {e}")
            return 0
        finally:
            session.close()
            
    def health_check(self) -> bool:
        """健康检查"""
        try:
            session = self.Session()
            # 执行简单查询测试连接
            session.query(NewsArticleDB).limit(1).all()
            session.close()
            return True
        except Exception as e:
            print(f"数据库健康检查失败: {e}")
            return False


# MySQL存储实现（基于原有代码）
class MySQLStorage(NewsStorage):
    """基于原有MySQL实现的新闻存储"""
    
    def __init__(self):
        from db.db_pool import MySQLPoolSingleton
        self.db_pool = MySQLPoolSingleton
        
    def save_item(self, item: NewsItem) -> bool:
        """保存单个新闻条目到MySQL"""
        try:
            conn = self.db_pool.get_conn(
                settings.MYSQL_HOST,
                settings.MYSQL_USER,
                settings.MYSQL_PASSWORD,
                settings.MYSQL_DATABASE
            )
            
            # 转换数据格式
            values = {
                'id': item.id,
                'guid': item.id[:767],
                'title': item.title[:8192],
                'author': item.author[:1024] if item.author else '',
                'content': item.content or item.summary or '',
                'link': item.link[:16383],
                'date': int(item.published_at.timestamp()) if item.published_at else int(time.time()),
                'lastSeen': int(time.time()),
                'hash': item.id[:32],  # 使用ID前32位作为hash
                'is_read': 0,
                'is_favorite': 0,
                'id_feed': 100,  # 默认feed ID
                'tags': ','.join(item.tags)[:2048],
                'attributes': json.dumps(item.extra_data, ensure_ascii=False)
            }
            
            sql = (
                "INSERT INTO `feed_data` "
                "(id, guid, title, author, content_bin, link, date, lastSeen, hash, is_read, is_favorite, id_feed, tags, attributes) "
                "VALUES (%s, %s, %s, %s, COMPRESS(%s), %s, %s, %s, UNHEX(%s), %s, %s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE "
                "title=VALUES(title), author=VALUES(author), content_bin=VALUES(content_bin), link=VALUES(link), "
                "date=VALUES(date), lastSeen=VALUES(lastSeen), is_read=VALUES(is_read), is_favorite=VALUES(is_favorite), "
                "tags=VALUES(tags), attributes=VALUES(attributes)"
            )
            
            with conn.cursor() as cursor:
                cursor.execute(sql, (
                    values['id'],
                    values['guid'],
                    values['title'],
                    values['author'],
                    values['content'],
                    values['link'],
                    values['date'],
                    values['lastSeen'],
                    values['hash'],
                    values['is_read'],
                    values['is_favorite'],
                    values['id_feed'],
                    values['tags'],
                    values['attributes']
                ))
            conn.commit()
            return True
            
        except Exception as e:
            print(f"保存到MySQL失败: {e}")
            return False
            
    def save_batch(self, batch: NewsBatch) -> bool:
        """保存批次到MySQL"""
        success_count = 0
        for item in batch.items:
            if self.save_item(item):
                success_count += 1
                
        return success_count > 0
        
    def get_item(self, item_id: str) -> Optional[NewsItem]:
        """从MySQL获取新闻条目"""
        # 实现基于原有MySQL查询逻辑
        # 暂时返回None，实际使用时需要实现
        return None
        
    def query_news(self, query: NewsQuery) -> NewsResponse:
        """从MySQL查询新闻"""
        # 实现基于原有MySQL查询逻辑
        # 暂时返回空响应，实际使用时需要实现
        return NewsResponse(
            success=False,
            data=[],
            total=0,
            page=1,
            limit=query.limit,
            error="MySQL查询暂未实现"
        )
        
    def delete_old_news(self, cutoff_date: datetime) -> int:
        """从MySQL删除旧新闻"""
        # 实现基于原有MySQL删除逻辑
        return 0
        
    def health_check(self) -> bool:
        """MySQL健康检查"""
        try:
            conn = self.db_pool.get_conn(
                settings.MYSQL_HOST,
                settings.MYSQL_USER,
                settings.MYSQL_PASSWORD,
                settings.MYSQL_DATABASE
            )
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
            return True
        except Exception:
            return False


# 存储工厂
class StorageFactory:
    """存储工厂类"""
    
    @staticmethod
    def create_storage(storage_type: str = "sqlite") -> NewsStorage:
        """创建存储实例"""
        if storage_type == "mysql":
            return MySQLStorage()
        else:
            return SQLAlchemyStorage()


# 全局存储实例
news_storage = StorageFactory.create_storage()