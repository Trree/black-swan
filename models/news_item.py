"""
新闻数据模型
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from pydantic import BaseModel, Field


class NewsCategory(Enum):
    """新闻分类"""
    FINANCE = "finance"
    POLITICS = "politics"
    TECHNOLOGY = "technology"
    HEALTH = "health"
    SPORTS = "sports"
    ENTERTAINMENT = "entertainment"
    SCIENCE = "science"
    WORLD = "world"
    BUSINESS = "business"
    MARKETS = "markets"
    ECONOMY = "economy"
    UNKNOWN = "unknown"


class NewsSentiment(Enum):
    """情感分析结果"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NewsItem(BaseModel):
    """新闻条目基础模型"""
    
    # 基本信息
    id: str = Field(..., description="新闻唯一标识")
    title: str = Field(..., description="新闻标题", max_length=500)
    content: Optional[str] = Field(None, description="新闻内容")
    summary: Optional[str] = Field(None, description="新闻摘要")
    link: str = Field(..., description="新闻链接")
    
    # 来源信息
    source: str = Field(..., description="新闻来源名称")
    source_type: str = Field(..., description="来源类型")
    source_url: Optional[str] = Field(None, description="来源URL")
    
    # 时间信息
    published_at: Optional[datetime] = Field(None, description="发布时间")
    crawled_at: datetime = Field(default_factory=datetime.now, description="抓取时间")
    
    # 分类信息
    category: NewsCategory = Field(default=NewsCategory.UNKNOWN, description="新闻分类")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    
    # 媒体信息
    image_url: Optional[str] = Field(None, description="图片URL")
    video_url: Optional[str] = Field(None, description="视频URL")
    author: Optional[str] = Field(None, description="作者")
    
    # 分析结果
    sentiment: Optional[NewsSentiment] = Field(None, description="情感分析")
    sentiment_score: Optional[float] = Field(None, ge=-1.0, le=1.0, description="情感分数")
    black_swan_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="黑天鹅事件分数")
    risk_level: Optional[RiskLevel] = Field(None, description="风险等级")
    
    # 元数据
    language: str = Field(default="zh", description="语言")
    country: Optional[str] = Field(None, description="国家")
    importance: int = Field(default=1, ge=1, le=10, description="重要性评分")
    
    # 扩展字段
    extra_data: Dict[str, Any] = Field(default_factory=dict, description="扩展数据")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class NewsBatch(BaseModel):
    """新闻批次模型"""
    source: str = Field(..., description="来源名称")
    items: List[NewsItem] = Field(..., description="新闻条目列表")
    total_count: int = Field(..., description="总数量")
    success_count: int = Field(..., description="成功数量")
    error_count: int = Field(..., description="错误数量")
    crawl_time: datetime = Field(default_factory=datetime.now, description="抓取时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")


class NewsQuery(BaseModel):
    """新闻查询参数"""
    sources: Optional[List[str]] = Field(None, description="指定来源")
    categories: Optional[List[NewsCategory]] = Field(None, description="分类过滤")
    start_date: Optional[datetime] = Field(None, description="开始时间")
    end_date: Optional[datetime] = Field(None, description="结束时间")
    keywords: Optional[List[str]] = Field(None, description="关键词")
    sentiment: Optional[NewsSentiment] = Field(None, description="情感过滤")
    risk_level: Optional[RiskLevel] = Field(None, description="风险等级过滤")
    min_importance: Optional[int] = Field(None, ge=1, le=10, description="最小重要性")
    language: Optional[str] = Field(None, description="语言过滤")
    limit: int = Field(default=50, ge=1, le=1000, description="返回数量限制")
    offset: int = Field(default=0, ge=0, description="偏移量")


class NewsResponse(BaseModel):
    """新闻响应模型"""
    success: bool = Field(..., description="是否成功")
    data: Optional[List[NewsItem]] = Field(None, description="新闻数据")
    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页")
    limit: int = Field(..., description="每页数量")
    message: Optional[str] = Field(None, description="消息")
    error: Optional[str] = Field(None, description="错误信息")


class SourceStatus(BaseModel):
    """源状态模型"""
    source: str = Field(..., description="源名称")
    enabled: bool = Field(..., description="是否启用")
    last_success: Optional[datetime] = Field(None, description="最后成功时间")
    last_error: Optional[str] = Field(None, description="最后错误")
    error_count: int = Field(..., description="错误计数")
    success_count: int = Field(..., description="成功计数")
    avg_response_time: Optional[float] = Field(None, description="平均响应时间")
    health_score: float = Field(default=1.0, ge=0.0, le=1.0, description="健康分数")


# 工具函数
def create_news_item(
    title: str,
    link: str,
    source: str,
    source_type: str,
    **kwargs
) -> NewsItem:
    """创建新闻条目"""
    return NewsItem(
        id=f"{source}_{hash(title + link) % 1000000:06d}",
        title=title,
        link=link,
        source=source,
        source_type=source_type,
        **kwargs
    )


def validate_news_item(item: Dict[str, Any]) -> Optional[NewsItem]:
    """验证并创建新闻条目"""
    try:
        return NewsItem(**item)
    except Exception:
        return None


def news_item_to_dict(item: NewsItem) -> Dict[str, Any]:
    """新闻条目转字典"""
    return item.dict()


def dict_to_news_item(data: Dict[str, Any]) -> Optional[NewsItem]:
    """字典转新闻条目"""
    try:
        return NewsItem(**data)
    except Exception:
        return None