"""
RSS源配置
"""
from enum import Enum
from typing import Dict


class SourceType(Enum):
    """新闻源类型"""
    RSS = "rss"
    API = "api"
    WEB = "web"
    CUSTOM = "custom"


class SourcePriority(Enum):
    """源优先级"""
    HIGH = 1
    MEDIUM = 2
    LOW = 3


# RSS源配置
RSS_SOURCES = {
    "bloomberg": {
        "name": "bloomberg",
        "url": "http://www.bloomberg.com/feeds/podcasts/view.xml",
        "type": SourceType.RSS,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    },
    "seekingalpha": {
        "name": "seekingalpha",
        "url": "https://seekingalpha.com/feed.xml",
        "type": SourceType.RSS,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    }
}

# API源配置
API_SOURCES = {
    "jin10": {
        "name": "jin10",
        "url": "https://www.jin10.com/flash_newest.js",
        "type": SourceType.API,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "zh"
    },
    "toutiao": {
        "name": "toutiao",
        "url": "https://www.toutiao.com/hot-event/hot-board/",
        "type": SourceType.API,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "zh"
    },
    "wallstreetcn": {
        "name": "华尔街见闻",
        "url": "https://api-one.wallstcn.com/apiv1/content/lives",
        "type": SourceType.API,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "zh"
    }
}

# 网页爬虫源配置
WEB_SOURCES = {
    "fastbull": {
        "name": "fastbull",
        "url": "https://www.fastbull.com/cn/express-news",
        "type": SourceType.WEB,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "zh"
    },
    "gelonghui": {
        "name": "gelonghui",
        "url": "https://www.gelonghui.com/news/",
        "type": SourceType.WEB,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "zh"
    },
    "mktnews": {
        "name": "mktnews",
        "url": "https://mktnews.net/",
        "type": SourceType.WEB,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    }
}

# 自定义源配置
CUSTOM_SOURCES = {
    "reuters": {
        "name": "reuters",
        "url": "https://www.reuters.com/news/archive",
        "type": SourceType.CUSTOM,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    },
    "financial_times": {
        "name": "financial_times",
        "url": "https://www.ft.com/",
        "type": SourceType.CUSTOM,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    },
    "wall_street_journal": {
        "name": "wall_street_journal",
        "url": "https://www.wsj.com/news/markets",
        "type": SourceType.CUSTOM,
        "priority": SourcePriority.HIGH,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    },
    "cnbc": {
        "name": "cnbc",
        "url": "https://www.cnbc.com/world/?region=world",
        "type": SourceType.CUSTOM,
        "priority": SourcePriority.MEDIUM,
        "enabled": True,
        "timeout": 30,
        "language": "en"
    }
}

# 合并所有源配置
ALL_SOURCES = {**RSS_SOURCES, **API_SOURCES, **WEB_SOURCES, **CUSTOM_SOURCES}

# 按优先级分组
HIGH_PRIORITY_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["priority"] == SourcePriority.HIGH and v["enabled"]
}

MEDIUM_PRIORITY_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["priority"] == SourcePriority.MEDIUM and v["enabled"]
}

LOW_PRIORITY_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["priority"] == SourcePriority.LOW and v["enabled"]
}

# 按语言分组
CHINESE_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["language"] == "zh" and v["enabled"]
}

ENGLISH_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["language"] == "en" and v["enabled"]
}

# 按类型分组
RSS_TYPE_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["type"] == SourceType.RSS and v["enabled"]
}

API_TYPE_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["type"] == SourceType.API and v["enabled"]
}

WEB_TYPE_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["type"] == SourceType.WEB and v["enabled"]
}

CUSTOM_TYPE_SOURCES = {
    k: v for k, v in ALL_SOURCES.items() 
    if v["type"] == SourceType.CUSTOM and v["enabled"]
}


def get_enabled_sources() -> Dict[str, Dict]:
    """获取所有启用的源"""
    return {k: v for k, v in ALL_SOURCES.items() if v["enabled"]}


def get_source_by_type(source_type: SourceType) -> Dict[str, Dict]:
    """根据类型获取源"""
    return {k: v for k, v in ALL_SOURCES.items() if v["type"] == source_type and v["enabled"]}


def get_source_by_priority(priority: SourcePriority) -> Dict[str, Dict]:
    """根据优先级获取源"""
    return {k: v for k, v in ALL_SOURCES.items() if v["priority"] == priority and v["enabled"]}


def get_source_name_mapping() -> Dict[str, str]:
    """获取源名称映射（英文键名 -> 中文显示名）"""
    return {key: config["name"] for key, config in ALL_SOURCES.items()}


def get_source_key_by_name(name: str) -> str:
    """根据中文名称获取英文键名"""
    for key, config in ALL_SOURCES.items():
        if config["name"] == name:
            return key
    return name  # 如果找不到，返回原名称


def convert_source_keys_to_names(source_keys: list) -> list:
    """将源键名转换为中文名称"""
    mapping = get_source_name_mapping()
    return [mapping.get(key, key) for key in source_keys]


def convert_source_names_to_keys(source_names: list) -> list:
    """将中文名称转换为源键名"""
    return [get_source_key_by_name(name) for name in source_names]