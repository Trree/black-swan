"""
项目配置设置
"""
import os
from typing import Dict, List, Any
from pydantic import BaseModel, Field


class Settings(BaseModel):
    """项目配置类"""
    
    # 应用配置
    APP_NAME: str = "BlackSwan RSS聚合器"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///news.db"
    MYSQL_HOST: str = Field(default="100.107.167.15", env="MYSQL_HOST")
    MYSQL_PORT: int = Field(default=3306, env="MYSQL_PORT")
    MYSQL_USER: str = Field(default="cloud", env="MYSQL_USER")
    MYSQL_PASSWORD: str = Field(default="SecurePass123!", env="MYSQL_PASSWORD")
    MYSQL_DATABASE: str = Field(default="myrss", env="MYSQL_DATABASE")
    DEFAULT_STORAGE: str = Field(default="sqlite", env="DEFAULT_STORAGE")
    
    # Redis配置
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    
    # 调度配置
    CRAWL_INTERVAL_MINUTES: int = 30
    QUICK_CHECK_INTERVAL_MINUTES: int = 5
    WORKING_HOURS_START: str = "06:00"
    WORKING_HOURS_END: str = "22:00"
    
    # 爬虫配置
    USER_AGENT: str = "BlackSwanMonitor/1.0 (+http://example.com/bot)"
    REQUEST_TIMEOUT: int = 30
    MAX_CONCURRENT_REQUESTS: int = 10
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 5
    
    # AI配置
    DEEPSEEK_API_KEY: str = Field(default="", env="DEEPSEEK_API_KEY")
    OPENAI_MODEL: str = Field(default="gpt-3.5-turbo", env="OPENAI_MODEL")
    EMBEDDING_MODEL: str = Field(default="BAAI/bge-base-zh-v1.5", env="EMBEDDING_MODEL")
    BLACK_SWAN_THRESHOLD: float = 0.7
    
    # RSSHub配置
    RSSHUB_URL: str = Field(default="http://106.13.122.211:1200/", env="RSSHUB_URL")
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "news_monitor.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# 全局配置实例
settings = Settings()