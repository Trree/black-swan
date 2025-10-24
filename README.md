# BlackSwan RSS聚合系统

重构版RSS聚合和新闻监控系统，支持多源新闻抓取、智能调度、实时监控和黑天鹅事件检测。

## 🚀 项目特色

- **多源聚合**: 支持RSS、API、网页爬虫等多种数据源
- **智能调度**: 基于优先级和时间段的智能任务调度
- **实时监控**: 7x24小时实时新闻监控和抓取
- **黑天鹅检测**: AI驱动的黑天鹅事件识别和预警
- **RESTful API**: 完整的API接口，支持多种查询条件
- **模块化设计**: 高度可扩展的模块化架构

## 📁 项目结构

```
black-swan/
├── app.py                    # 主应用入口
├── query_rss.py             # 命令行查询工具
├── requirements.txt          # 依赖包列表
├── .env.example             # 环境变量示例
├── config/                  # 配置模块
│   ├── settings.py          # 应用设置
│   └── sources.py           # 数据源配置
├── models/                  # 数据模型
│   └── news_item.py         # 新闻数据模型
├── crawler/                 # 爬虫模块
│   ├── base_crawler.py      # 爬虫基类
│   └── implementations.py   # 具体爬虫实现
├── scheduler/               # 调度模块
│   └── news_scheduler.py    # 新闻任务调度器
├── db/                      # 数据存储
│   └── news_storage.py      # 新闻存储层
├── api/                     # API接口
│   └── main.py              # FastAPI应用
└── services/                # 原有服务模块（兼容保留）
```

## 🛠️ 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd black-swan

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 复制环境配置
cp .env.example .env
# 编辑 .env 文件，配置数据库和API密钥
```

### 2. 配置环境变量

编辑 `.env` 文件：

```env
# 数据库配置
DATABASE_URL=sqlite:///news.db
# 或使用MySQL
# MYSQL_HOST=localhost
# MYSQL_USER=root
# MYSQL_PASSWORD=your_password
# MYSQL_DATABASE=myrss

# AI配置（可选）
DEEPSEEK_API_KEY=your_api_key_here

# 调度配置
CRAWL_INTERVAL_MINUTES=30
QUICK_CHECK_INTERVAL_MINUTES=5
```

### 3. 启动应用

```bash
# 启动Web服务
python app.py

# 或使用uvicorn直接启动
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

访问 http://localhost:8000 查看系统状态

### 4. 使用命令行查询工具

```bash
# 查询最新新闻
python query_rss.py query --limit 10

# 查询特定来源的新闻
python query_rss.py query --sources jin10 wallstreetcn --limit 20

# 查询最近3天的新闻
python query_rss.py query --days 3 --limit 15

# 查询特定分类的新闻
python query_rss.py query --categories finance economy --limit 10

# 列出所有新闻来源
python query_rss.py sources

# 列出所有新闻分类
python query_rss.py categories

# 显示统计信息
python query_rss.py stats
```

## 📊 数据源配置

系统支持多种类型的数据源：

### RSS源
- 彭博社 (Bloomberg)
- Seeking Alpha

### API源
- 金十数据 (Jin10)
- 今日头条热榜
- 华尔街见闻

### 网页爬虫源
- FastBull快讯
- 格隆汇
- 市场新闻

### 自定义源
- 路透社
- 金融时报
- 华尔街日报
- CNBC

## 🔧 API接口

### 系统状态
- `GET /` - 系统首页
- `GET /health` - 健康检查
- `GET /api/health` - API健康检查

### 新闻查询
- `GET /api/news` - 查询新闻（支持多种过滤条件）
- `GET /api/news/latest` - 获取最新新闻
- `GET /api/news/black-swan` - 获取黑天鹅事件
- `GET /api/news/{id}` - 获取新闻详情

### 数据源管理
- `GET /api/sources` - 获取数据源状态
- `POST /api/crawl/now` - 立即执行爬取

### 调度器管理
- `GET /api/scheduler/status` - 获取调度器状态
- `POST /api/scheduler/start` - 启动调度器
- `POST /api/scheduler/stop` - 停止调度器

### 系统统计
- `GET /api/stats` - 获取系统统计信息

## ⚙️ 配置说明

### 数据源优先级
- **高优先级**: 每5分钟检查一次（金十数据、华尔街见闻等）
- **中优先级**: 每30分钟检查一次（今日头条、FastBull等）
- **低优先级**: 每2小时检查一次（一般新闻源）

### 工作时间段
系统支持配置工作时间段，默认为早上6点到晚上10点，在此时间段内会进行高频检查。

### 黑天鹅检测
系统使用AI模型对新闻内容进行分析，识别潜在的黑天鹅事件：
- 风险等级评估
- 情感分析
- 影响范围分析
- 置信度评分

## 🎯 使用示例

### 查询最新新闻
```bash
curl "http://localhost:8000/api/news/latest?hours=24&limit=10"
```

### 查询特定来源新闻
```bash
curl "http://localhost:8000/api/news?sources=jin10,wallstreetcn&limit=20"
```

### 立即执行爬取
```bash
curl -X POST "http://localhost:8000/api/crawl/now?sources=jin10,toutiao"
```

### 获取系统统计
```bash
curl "http://localhost:8000/api/stats"
```

### 使用命令行工具查询
```bash
# 查询最近24小时的重要新闻
python query_rss.py query --days 1 --min-importance 3 --limit 20

# 查询高风险新闻
python query_rss.py query --risk-level high --limit 10

# 查询负面情绪的新闻
python query_rss.py query --sentiment negative --limit 10
```

## 🔄 调度任务

系统自动执行以下调度任务：

| 任务类型 | 执行频率 | 描述 |
|---------|---------|------|
| 高优先级爬取 | 每5分钟 | 爬取重要新闻源 |
| 中优先级爬取 | 每30分钟 | 爬取一般新闻源 |
| 低优先级爬取 | 每2小时 | 爬取次要新闻源 |
| 全量爬取 | 每天2:00 | 完整爬取所有源 |
| 健康检查 | 每小时 | 系统健康状态检查 |
| 数据清理 | 每天3:00 | 清理30天前的旧数据 |

## 🛡️ 错误处理

系统提供完善的错误处理机制：

- **网络异常重试**: 自动重试失败的请求
- **数据验证**: Pydantic模型验证数据格式
- **健康监控**: 实时监控系统组件状态
- **错误日志**: 详细的错误日志记录

## 📈 监控指标

系统监控的关键指标：

- 数据源健康度
- 爬取成功率
- 响应时间
- 新闻数量统计
- 黑天鹅事件数量

## 🔧 开发指南

### 添加新的数据源

1. 在 `config/sources.py` 中添加源配置
2. 在 `crawler/implementations.py` 中实现爬虫类
3. 在 `EnhancedCrawlerFactory` 中注册爬虫

### 扩展数据模型

修改 `models/news_item.py` 中的 `NewsItem` 类，添加新的字段。

### 自定义存储后端

继承 `db/news_storage.py` 中的 `NewsStorage` 基类，实现自定义存储逻辑。

## 🐛 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查数据库配置
   - 确认数据库服务运行正常

2. **爬取失败**
   - 检查网络连接
   - 验证数据源URL是否有效
   - 查看日志文件获取详细错误信息

3. **调度器不工作**
   - 检查调度器状态接口
   - 确认APScheduler配置正确

### 日志查看

系统日志保存在 `news_monitor.log` 文件中，可通过日志排查问题。

## 📋 查询工具使用

### 基本查询
```bash
python query_rss.py query --limit 10
```

### 高级过滤
- **按来源**: `--sources jin10 wallstreetcn`
- **按分类**: `--categories finance economy`
- **按时间**: `--days 3` (最近3天)
- **按重要性**: `--min-importance 3` (重要性≥3)
- **按情感**: `--sentiment positive/negative/neutral`
- **按风险等级**: `--risk-level low/medium/high`

### 统计功能
```bash
# 查看来源统计
python query_rss.py sources

# 查看分类统计
python query_rss.py categories

# 查看完整统计
python query_rss.py stats
```

## 📄 许可证

本项目采用 MIT 许可证，详见 LICENSE 文件。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request 来改进这个项目。

## 📞 支持

如有问题，请通过以下方式联系：
- 提交 GitHub Issue
- 查看项目文档
- 检查日志文件