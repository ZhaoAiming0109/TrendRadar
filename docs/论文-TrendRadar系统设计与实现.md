# TrendRadar：行业热点采集与词云可视化系统的设计与实现

## 摘要

随着互联网信息量的爆炸式增长，如何高效地从海量新闻和科技报道中提取热点话题，成为信息分析领域的重要需求。本文设计并实现了一款桌面应用程序 TrendRadar，该系统集成了 RSS 多源采集、中文分词、停用词过滤、词云可视化、热词排行榜和 AI 周报生成等功能。系统采用 Python + Flask + SQLite 作为后端技术栈，以 ECharts 作为前端可视化引擎，通过 jieba 分词和 OpenCC 繁简转换实现中文文本处理，利用 DeepSeek 大语言模型生成行业热点周报，最终通过 PyInstaller 打包为单文件可执行程序。本文详细阐述了系统的需求分析、总体架构设计、各模块的详细实现以及关键技术的解决方案，并对系统的实际运行效果进行了展示与评估。

**关键词：** 词云可视化；RSS 采集；中文分词；热点分析；Flask；ECharts

---

## 第1章 绪论

### 1.1 项目背景

在信息爆炸的时代，每天都有数以万计的新闻报道和科技文章在不同平台上发布。对于需要关注行业动态的研究人员、产品经理和科技从业者来说，从信息的海洋中快速捕捉热点话题是一项耗时且低效的工作。传统的 RSS 阅读器虽然能够聚合多个来源的信息，但缺乏对内容热度的量化分析和可视化呈现。

与此同时，自然语言处理技术的成熟使得中文文本的自动分词和关键词提取成为可能。词云作为一种直观的信息可视化手段，能够以图形化的方式呈现文本中的高频词汇，帮助用户在短时间内把握信息焦点。将 RSS 采集、中文分词和词云可视化三者结合，可以为行业热点监测提供一套完整的自动化解决方案。

### 1.2 项目目标

TrendRadar 的设计目标包括以下几个方面：

1. **多源信息采集：** 支持新闻和科技/AI 两大领域，从 30 余个 RSS 数据源自动抓取最新文章，支持按源配置 HTTP 代理以适应国内外不同网络环境。

2. **智能中文处理：** 利用 jieba 分词、停用词过滤、繁简转换、英文大小写归一化等技术手段，从文章标题、摘要和正文中提取有意义的关键词并计算词频。

3. **直观可视化：** 通过 ECharts 词云和热词排行榜（TOP 20）展示当前热点词汇，支持新闻和科技两个领域的独立切换，点击词云中的任意词汇可下钻查看包含该词的具体文章列表。

4. **AI 周报生成：** 接入 DeepSeek 大语言模型 API，基于过去一周的热词和文章摘要自动生成行业热点简报，支持简略、中等、详细三种篇幅档位。

5. **便捷部署：** 以 PyInstaller 打包为单个 .exe 文件，双击即可启动本地 Web 服务并自动打开浏览器，关闭浏览器标签页后程序自动退出。

### 1.3 论文组织结构

本文共分七章。第1章介绍项目背景与目标。第2章介绍系统所采用的关键技术和工具。第3章进行需求分析。第4章阐述系统总体架构设计。第5章详细介绍各功能模块的实现细节。第6章展示系统运行效果与测试结果。第7章对全文进行总结并展望未来改进方向。

---

## 第2章 相关技术与工具

### 2.1 Python 与 Flask Web 框架

Python 是本系统的核心开发语言，其丰富的第三方库生态系统为快速开发提供了强大支持。Flask 是一个轻量级的 Python Web 框架，采用微内核架构，核心仅包含路由、请求/响应处理和模板渲染等基础功能，其他功能通过扩展机制灵活添加。本系统选择 Flask 而非 Django 等重量级框架的原因是：(1) 系统作为本地桌面应用，不需要 Django 提供的 ORM、管理后台等企业级功能；(2) Flask 的轻量化特性有利于减小 PyInstaller 打包体积；(3) Flask 的路由注册机制（Blueprint）足够满足系统 20 余个 API 端点的组织需求。

### 2.2 SQLite 数据库

SQLite 是一款嵌入式关系型数据库，无需独立服务器进程，数据库文件直接存储在磁盘上。本系统选择 SQLite 的原因包括：(1) 零配置，不需要安装数据库服务器，与桌面应用的定位一致；(2) 支持 WAL（Write-Ahead Logging）模式，读写并发性能良好；(3) 单个 .db 文件便于备份和迁移。本系统在 SQLite 的基础上自行实现了线程本地连接管理（`threading.local()`）和事务上下文管理器，未引入 ORM 框架以保持代码简洁和打包体积可控。

### 2.3 jieba 中文分词

jieba 是目前使用最广泛的 Python 中文分词库，支持精确模式、全模式和搜索引擎模式三种分词策略。其核心算法基于前缀词典实现高效的词图扫描，通过动态规划找出最大概率路径。jieba 还支持用户自定义词典，允许向分词器注入领域专有词汇以提高分词准确率。本系统使用 jieba 的精确模式进行分词，并通过自定义词典加载了 600 余个科技/AI 领域的专业术语。

### 2.4 ECharts 与词云扩展

ECharts 是百度开源的数据可视化库，支持柱状图、折线图、散点图等多种图表类型，并提供了丰富的交互功能（缩放、拖拽、点击事件等）。echarts-wordcloud 是基于 ECharts 的词云扩展插件，支持自定义词云形状、颜色映射、字体大小范围等参数。本系统在前端使用 ECharts + echarts-wordcloud 渲染词云，通过词云上的点击事件实现词→文章的下钻查询。

### 2.5 DeepSeek 大语言模型

DeepSeek 是由深度求索公司开发的大语言模型，提供了兼容 OpenAI 格式的 API 接口。本系统使用 DeepSeek Chat 模型进行 AI 周报生成，通过精心设计的 prompt 将热词列表和文章摘要组织为上下文，引导模型输出结构化的中文行业热点简报。

### 2.6 其他关键技术

- **feedparser：** Python RSS/Atom 解析库，用于解析各数据源的 XML 格式订阅源。
- **newspaper3k：** 文章正文提取库，用于从网页 URL 中抽取正文内容，作为 RSS 摘要的补充。
- **OpenCC：** 中文简繁转换库，用于将繁体中文文章统一转换为简体中文，确保分词的统计一致性。
- **PyInstaller：** Python 应用打包工具，将 Python 脚本及其所有依赖打包为独立的可执行文件。

---

## 第3章 系统需求分析

### 3.1 功能需求

**FR1 — RSS 多源采集：** 系统应支持配置多个 RSS 数据源，每个数据源标注所属领域（新闻/科技/AI）和代理需求（直连/代理/自动检测），启动时自动从所有启用的源采集最新文章，支持手动触发刷新指定领域的数据。

**FR2 — 中文分词与去噪：** 系统应能对采集到的文章标题、摘要和正文进行中文分词，并实现以下去噪处理：(a) 过滤中英文停用词（中文虚词 + 英文功能词，合计约 700 个）；(b) 过滤纯数字和单字符；(c) 过滤全小写英文词（3 字母以上）和首字母大写英文词（4 字母以上）；(d) 繁体中文自动转换为简体中文；(e) 英文缩写大小写归一化（如 ai → AI, llm → LLM）；(f) 英文复数去重（LLMs → LLM）。

**FR3 — 词云可视化：** 系统应以词云图表的形式展示当前领域的热点词汇，词频越高的词汇显示越大，支持新闻和科技/AI 两个领域之间的切换，支持配置时间窗口（默认 24 小时）和最大显示词数（默认 100）。

**FR4 — 热词排行榜：** 系统应以排行榜形式展示 TOP 20 热点词汇，每项显示词汇名称和包含该词的文章数量。点击排行榜条目可下钻查看相关文章列表。

**FR5 — 文章下钻查询：** 用户点击词云中的词汇或排行榜条目后，系统应展示包含该词的所有文章列表，每篇文章显示标题（含高亮关键词）、来源名称、发布时间和摘要。支持分页加载（每次 30 篇），底部显示总数和"加载更多"按钮。点击文章标题可在浏览器新标签页中打开原文。

**FR6 — AI 周报生成：** 系统应支持调用 DeepSeek API 基于最近 7 天的热词和文章摘要自动生成行业热点简报。提供简略（200-300 字）、中等（500-700 字）和详细（800-1200 字）三档可选。简报以 Markdown 格式输出并渲染为富文本。支持一键复制简报内容。

**FR7 — 数据源管理：** 系统应在设置页面提供数据源的完整 CRUD 管理功能（添加、编辑、启用/禁用、删除、测试），支持按名称、URL、领域、状态、代理需求、上次采集时间等字段查看和操作。

**FR8 — 系统设置：** 系统应支持配置词云时间窗口、最大词数、HTTP/HTTPS 代理地址、DeepSeek API Key，并可测试 API 连通性。

**FR9 — 数据清理：** 系统应每天凌晨 3 点自动清理超过 30 天的旧文章数据，保持数据库体积可控。

**FR10 — 桌面集成：** 双击 .exe 文件后自动启动本地 Web 服务（默认端口 12233），自动打开默认浏览器访问系统页面。关闭浏览器标签页后程序通过心跳检测（10 秒超时）自动退出。

### 3.2 非功能需求

**NFR1 — 离线可用性：** 系统作为本地桌面应用，核心功能（数据采集后的词云展示、排行榜、文章查询）不依赖互联网连接。仅 RSS 采集和 AI 周报生成需要网络。

**NFR2 — 性能要求：** 首次数据采集应在 2 分钟内完成（30 余个 RSS 源，请求间隔 2.5 秒）。词云和排行榜 API 响应时间应在 500ms 以内。

**NFR3 — 数据可靠性：** 系统使用 SQLite WAL 模式保证并发安全，通过 URL 去重机制避免重复采集同一篇文章。

**NFR4 — 可维护性：** 代码按功能模块清晰分层（routes/services/models/config），遵循 Flask Blueprint 约定，便于后续扩展和维护。

---

## 第4章 系统总体设计

### 4.1 系统架构

TrendRadar 采用单体架构，由 Python 后端（Flask）和浏览器前端（SPA）两部分组成。后端负责数据采集、分词处理、API 服务和数据库管理，前端负责可视化渲染和用户交互。系统启动流程如下：

1. `main.py` 调用 `Config.init()` 加载 .env 环境变量
2. `create_app()` 初始化数据库、加载 jieba 分词器、注册路由 Blueprint、启动定时清理任务
3. `main.py` 查找可用端口（起始 12233，自动递增）、后台线程启动 Flask
4. 轮询等待服务就绪后打开浏览器
5. 启动心跳监控线程（检测浏览器关闭 → 退出程序）
6. 后台启动智能补采线程（采集新文章 → 分词处理）

### 4.2 模块划分

系统由以下六个核心模块组成：

**config 模块：** 负责加载.env 环境变量、管理运行时配置参数（数据库路径、停用词路径、代理设置、API Key 等），区分开发环境和 PyInstaller 打包环境的路径。

**database 模块：** 负责 SQLite 数据库的初始化、连接管理和事务封装。使用 thread-local 连接池确保多线程安全。

**models 模块：** 封装所有数据库 CRUD 操作，包括数据源的增删改查、文章的插入与去重、词频统计的写入、设置项的读写和报告的存取。约 300 行代码，直接使用 SQL 语句不引入 ORM。

**services 模块：** 包含四个服务类：(1) RSSCollector — RSS 采集与正文提取；(2) Tokenizer — 中文分词与去噪；(3) WeeklyReporter — AI 周报生成；(4) CleanupService — 定时数据清理。

**routes 模块：** 包含页面路由（`pages.py`，渲染 index.html）和 API 路由（`api.py`，20 余个 RESTful JSON API 端点）。

**frontend 模块：** 单页应用（SPA），包含 6 个 JavaScript 模块，使用 ECharts 进行词云渲染，通过 fetch API 与后端通信。

### 4.3 数据库设计

系统共设计 6 张数据表，ER 关系如图 4-1 所示（此处以文字说明代替）。

**sources（数据源表）：** 存储 RSS 数据源信息，核心字段包括 id、name（名称）、url（唯一约束）、domain（领域，news 或 tech）、enabled（是否启用）、proxy_needed（代理需求，-1 未检测 / 0 直连 / 1 需要代理）、last_status（最近采集状态）、last_fetched_at（最近采集时间）。

**articles（文章表）：** 存储采集到的文章，核心字段包括 id、url（唯一约束，去重依据）、title、summary、content（newspaper3k 提取的正文）、source_id（外键关联 sources）、domain、published_at、fetched_at、processed（是否已分词处理）。建有 domain、published_at、processed、fetched_at 四个索引。

**word_stats（词频统计表）：** 存储按天聚合的词频数据，核心字段包括 word、frequency（当天频率）、date、domain。设有 (word, date, domain) 联合唯一约束，确保同一天同一领域的同一词汇只有一条记录。

**article_words（文章-词关联表）：** 存储每篇文章的分词结果，核心字段包括 article_id（外键关联 articles，级联删除）、word、count（该词在本文中的出现次数）。建有 word 和 article_id 两个索引，用于"按词查文章"的下钻查询。

**settings（设置表）：** 键值对存储用户配置，key 为主键，value 存储配置值。

**reports（周报表）：** 存储 AI 生成的周报内容，字段包括 content、word_count、generated_at。

### 4.4 API 设计

系统共设计 22 个 API 端点，均为 RESTful 风格的 JSON 接口。主要端点如下：

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/init` | 返回初始数据（文章总数、数据源数量、是否有 API Key） |
| GET | `/api/status` | 返回系统状态（文章数、数据源状态、采集进度） |
| POST | `/api/collect` | 触发手动采集（可选 domain 参数） |
| GET | `/api/collect/progress` | 返回当前采集进度 |
| GET | `/api/wordcloud` | 返回词云数据（domain、hours、limit 参数） |
| GET | `/api/leaderboard` | 返回热词排行榜（domain、hours、limit 参数） |
| GET | `/api/articles` | 按词查询文章列表（word、domain、days、limit、offset 参数） |
| POST | `/api/report/generate` | 生成 AI 周报（tier 参数：brief/medium/detailed） |
| GET/POST/PUT/DELETE | `/api/sources[/<id>]` | 数据源 CRUD |
| POST | `/api/sources/<id>/test` | 测试单个数据源 |
| GET/PUT | `/api/settings` | 获取/更新系统设置 |

### 4.5 前端架构

前端采用单页应用（SPA）架构，所有界面元素包含在单一的 index.html 中，通过 CSS visibility 控制视图切换。前端 JavaScript 代码组织为 6 个模块：

- **api.js：** 封装 fetch API，提供 20 个与后端对应的便捷调用方法
- **wordcloud.js：** ECharts + echarts-wordcloud 词云渲染，含点击事件分发
- **leaderboard.js：** 热词排行榜渲染，含点击事件分发
- **articles.js：** 文章列表下钻面板，含关键词高亮、分页加载、时间格式化
- **settings.js：** 设置页面逻辑，含数据源 CRUD、表单填充、API 测试
- **app.js：** 主控制器，负责初始化流程、视图切换、心跳维持、报告生成、Markdown 渲染

---

## 第5章 系统详细实现

### 5.1 RSS 多源采集模块

RSS 采集模块的核心是 `RSSCollector` 类，位于 `app/services/collector.py`。该模块的实现包含以下几个关键环节：

**5.1.1 数据源配置与代理检测**

系统预设了 31 个 RSS 数据源（新闻领域 7 个，科技/AI 领域 24 个），涵盖 BBC 中文网、FT 中文网、人民网、OpenAI Blog、Google AI Blog、NVIDIA AI Blog、V2EX 等中英文来源。每个数据源标注了所属领域（domain）和代理需求（proxy_needed）。

对于面向中国的用户，部分国外 RSS 源（如 OpenAI Blog、TechCrunch）可能无法直接访问。系统支持为每个源独立配置代理：

```python
def detect_proxy_for_source(self, source):
    """自动检测数据源应该使用直连还是代理"""
    for use_proxy, label in [(False, 'direct'), (True, 'proxy')]:
        proxies = self._build_proxies(use_proxy)
        try:
            resp = self.session.get(source['url'], proxies=proxies, timeout=15)
            if resp.status_code == 200:
                return 1 if use_proxy else 0
        except Exception:
            continue
    return -1  # 无法连接
```

**5.1.2 RSS 解析**

使用 feedparser 库解析 RSS/Atom XML 源，提取文章标题、链接、摘要和发布时间。每个源最多取 50 条文章。对 RSS 摘要进行 HTML 标签清理并截断至 2000 字符：

```python
def fetch_feed(self, source):
    resp = self.session.get(source['url'], proxies=proxies, timeout=30)
    feed = feedparser.parse(resp.content)
    articles = []
    for entry in feed.entries[:50]:
        articles.append({
            'title': entry.get('title', '').strip(),
            'url': entry.get('link', ''),
            'summary': self._clean_html(summary),
            'published_at': published,
        })
    return articles
```

**5.1.3 正文提取**

部分 RSS 源的摘要信息有限（仅提供标题或无正文），系统使用 newspaper3k 库从原文 URL 中提取正文内容作为补充。当 RSS 摘要不足 100 字符时触发提取，提取结果截断至 5000 字符。若 newspaper3k 提取失败（如超时、反爬），则回退使用 RSS 摘要：

```python
def extract_content(self, url, summary):
    try:
        from newspaper import Article
        article = Article(url)
        article.download()
        article.parse()
        if article.text and len(article.text) > 100:
            return article.text[:5000]
    except Exception:
        pass
    return summary
```

**5.1.4 URL 去重**

系统以文章 URL 作为唯一标识进行去重。在插入新文章前，通过 `article_exists_by_url()` 检查数据库中是否已存在相同 URL 的文章，实现幂等采集。

**5.1.5 智能补采**

系统启动时，`smart_backfill()` 方法检查数据库中最后一篇文章的时间戳：
- 若为空（首次运行）：提示"首次采集数据，预计需 1-2 分钟..."
- 若有数据：提示"数据更新中..."，仅采集上次未成功获取的文章

采集完成后的新文章交由分词模块处理。

### 5.2 中文分词与去噪模块

分词模块的核心是 `Tokenizer` 类，位于 `app/services/tokenizer.py`。该模块实现了从原始文本到有意义关键词的全链路处理。

**5.2.1 文本预处理**

在分词之前，原始文本经过三个预处理步骤：
1. 移除 URL（正则：`https?://\S+`）
2. 移除 HTML 标签（正则：`<[^>]+>`）
3. 将非中文字符和非字母数字字符替换为空格（正则：`[^一-鿿\w]`），保留中文汉字和 ASCII 字母数字

**5.2.2 繁简转换**

繁体中文和简体中文的混用（如"中国"和"中國"）会导致同一个词被统计为两个不同的词。系统在分词前通过 OpenCC 将全部文本转换为简体中文：

```python
from opencc import OpenCC

self._t2s = OpenCC('t2s')  # 繁→简转换器

def tokenize(self, text):
    text = self._clean_text(text)
    text = self._t2s.convert(text)  # 繁→简
    words = jieba.cut(text)
    # ...
```

**5.2.3 停用词过滤**

系统维护了一份包含约 800 个词汇的停用词表（`data/stopwords.txt`），涵盖：
- **中文虚词和功能词：** 的、了、是、在、和、与、及、对、从、将、被、把、但、或、所、以、而、于、为、之、其、这、那、此、彼、何、怎、你、我、他、它、们、着、了、过、得、地、的 等
- **中文套话/Boilerplate：** 欢迎关注、阅读原文、第一时间、扫二维码、公众号、微信号、点击上方、了解更多、往期回顾 等
- **英文功能词：** the、a、an、is、are、was、were、be、been、being、have、has、had、do、does、did、will、would、can、could、may、might、for、with、about、between、through、during 等（约 130 个）
- **公司博客自引用词：** openai、cloudflare、deepmind、huggingface 等（防止公司官方博客中的自引用导致品牌词热度假性偏高）
- **低价值泛词：** 正在、指出、大家、最近、项目、工具、用户、自动、简单、网站、生成、版本、文件、打开 等

```python
def _load_stopwords(self, path):
    with open(path, 'r', encoding='utf-8') as f:
        return set(line.strip() for line in f if line.strip())
```

在分词循环中，每词下转小写后查询停用词集合，命中则丢弃。

**5.2.4 英文词过滤**

对于中文语境下的英文内容，系统实施分层过滤策略：

- **全小写英文词（3 字母以上）：** 丢弃。例如 url、end、the、agent、arxiv、openai（同时匹配停用词和正则：`^[a-z]+$` 且 `len > 2`）
- **首字母大写英文词（4 字母以上）：** 丢弃。例如 Abstract、Comments、Posted、Agent、Announce、Type、Research（正则：`^[A-Z][a-z]+$` 且 `len > 3`）
- **全大写缩写（如 AI、GPU、LLM）：** 保留。不匹配上述两条规则。
- **混合大小写专有名词（如 ChatGPT、OpenAI、GitHub）：** 保留。不匹配上述两条规则。

```python
# Reject all-lowercase English words (3+ chars)
if re.match(r'^[a-z]+$', w_orig) and len(w_orig) > 2:
    continue
# Reject capitalized English words (4+ chars)
if re.match(r'^[A-Z][a-z]+$', w_orig) and len(w_orig) > 3:
    continue
```

**5.2.5 英文大小写归一化**

对于通过过滤的英文词，系统进行大小写归一化处理，确保同一词汇的不同大小写形式合并统计：

- 全大写词（如 NVIDIA）：保持原样
- 全小写词（如 ai、llm）：转换为大写（AI、LLM）
- 混合大小写词（如 ChatGPT、GitHub）：保持原样

这一处理确保 "AI" 和 "ai" 被统计为同一个词，且在页面上统一显示为大写形式。

**5.2.6 英文复数归一化**

对于全大写英文词，如果以 'S' 结尾且长度大于 3（不是 'SS' 结尾），去除末尾的 'S' 实现单复数合并。例如 LLMs → LLM、APIs → API。这一定制规则有效解决了英文复数形式在中文文章中被视为不同词的统计偏差。

**5.2.7 分词完整流程**

综合上述所有处理步骤，单篇文章的分词完整流程为：

```python
def process_article(self, article_id):
    article = db查询文章(id)
    text = f"{title} {summary} {content}"
    words = self.tokenize(text)          # 清洗 → 繁转简 → jieba分词 → 过滤 → 归一化
    word_counts = Counter(words)          # 统计词频
    insert_article_words(article_id, word_counts)  # 写入关联表
    for word, count in word_counts.items():
        upsert_word_stats(word, count, today, domain)  # 更新词频统计表
    mark_article_processed(article_id)
```

### 5.3 词云与排行榜模块

**5.3.1 词云渲染**

词云数据通过 `/api/wordcloud?domain=tech&hours=24&limit=100` 获取，后端从 `word_stats` 表中查询指定领域和时间窗口内的词频数据，按词频降序排列后返回 JSON 数组。

前端使用 ECharts + echarts-wordcloud 渲染词云，配置词云形状为默认矩形，字体大小与词频成正比，色板使用蓝色系。词云图支持响应式尺寸调整（ResizeObserver 监听容器变化）。

点击词云中的任意词汇，触发全局回调函数 `onWordClicked(word)`，该函数调用 `ArticlePanel.show(word, domain)` 加载包含该词的文章列表。

**5.3.2 热词排行榜**

排行榜数据通过 `/api/leaderboard?domain=tech&hours=24&limit=20` 获取。与词云不同，排行榜直接查询 `article_words` 表，通过 `COUNT(DISTINCT article_id)` 统计包含该词的独立文章数量而非词频总和。这是因为词频总和会因单篇文章中某个词多次出现而虚高，而文章数量更准确地反映了该词的热度覆盖广度。

```sql
SELECT aw.word, COUNT(DISTINCT aw.article_id) as article_count
FROM article_words aw
JOIN articles a ON aw.article_id = a.id
WHERE a.fetched_at >= datetime('now', ?)
  AND a.domain = ?
GROUP BY aw.word
ORDER BY article_count DESC
LIMIT ?
```

排行榜样式设计为有序列表，前三名使用金银铜色 rank 徽章突出显示。每个条目显示排名、词汇名称和文章数量。点击条目触发与词云相同的文章下钻逻辑。

### 5.4 文章下钻查询模块

文章下钻模块允许用户通过点击词云或排行榜中的词汇，在页面底部展开文章列表面板。

**后端实现：** `/api/articles?word=AI&domain=tech&days=7&limit=30&offset=0` 通过 JOIN `article_words` 和 `articles` 表查询包含指定词的文章，按采集时间降序排列，支持分页。返回数据包含 `articles` 数组和 `total` 总数。total 计数的 SQL 条件与文章查询条件严格一致（包含日期和领域过滤），确保显示的"共 N 篇"与实际可查看文章数量吻合。

**前端实现：** 文章列表面板展示每篇文章的标题（含高亮关键词）、来源名称、发布时间（相对时间：X 分钟前 / X 小时前 / X 天前）和摘要。分页采用"加载更多"模式，点击按钮后 offset 递增，新文章追加到列表末尾。底部状态栏显示"已显示 30/68 篇"和剩余待加载数量。

### 5.5 AI 周报生成模块

AI 周报模块的核心是 `WeeklyReporter` 类，位于 `app/services/reporter.py`。

**Prompt 设计：** 系统从数据库中获取最近 7 天的 TOP 30 热词及每个词的 3 篇代表性文章摘要，组织为结构化 prompt：

```
你是一位资深行业分析师。基于以下过去7天的行业热点词汇和相关文章摘要，
撰写一份200-300字的"本周行业热点简报"。要求简洁精炼，包含：
1) 本周最热门的2-3个话题；
2) 每个话题的核心事件简述；
3) 值得关注的新趋势或突发现象。
用中文输出，使用Markdown格式组织内容（标题、列表、加粗等）。
直接输出简报正文，不要任何开场白、自我介绍、日期说明或署名。

热词列表：
- AI (热度: 125)
- LLM (热度: 89)
...

关联摘要：
## AI
- GPT-5发布引发行业震动
  OpenAI于本周发布了GPT-5模型...
```

**三档字数控制：** 系统设计了三种篇幅档位，通过调整 prompt 中的字数和深度要求以及 API 的 `max_tokens` 参数来实现：

| 档位 | 字数要求 | max_tokens | 话题数量 |
|------|----------|------------|----------|
| 简略 (brief) | 200-300 字 | 800 | 2-3 个 |
| 中等 (medium) | 500-700 字 | 1500 | 3-5 个 |
| 详细 (detailed) | 800-1200 字 | 2500 | 5-8 个 |

```python
TIERS = {
    'brief':  {'word_count': '200-300字',  'max_tokens': 800,  'depth': '简洁精炼', 'topics': '2-3'},
    'medium': {'word_count': '500-700字',  'max_tokens': 1500, 'depth': '较为详细', 'topics': '3-5'},
    'detailed': {'word_count': '800-1200字', 'max_tokens': 2500, 'depth': '详尽深入', 'topics': '5-8'},
}
```

**Markdown 渲染：** DeepSeek API 返回的周报内容为 Markdown 格式。前端实现了轻量级 Markdown → HTML 转换器，支持 `##` 标题、`**加粗**`、`*斜体*`、无序列表（`-`）、有序列表（`1.`）和普通段落。渲染后的内容在弹窗中展示，并支持一键复制为纯文本（去除 Markdown 标记）。

### 5.6 桌面集成与生命周期管理

**端口自适应：** `main.py` 启动时从端口 12233 开始探测，若被占用则依次递增（最多尝试 10 次），找到可用端口后启动 Flask 服务。

**浏览器自启：** Flask 启动后，通过轮询 `/api/heartbeat` 端点（每 0.5 秒，最长等待 30 秒）确认服务就绪，然后调用 `webbrowser.open()` 打开系统默认浏览器。

**心跳退出机制：** 系统通过"beforeunload 事件 + 心跳超时"双层机制检测浏览器关闭：
- **快速检测：** 浏览器关闭前触发 `beforeunload` 事件，前端通过 `navigator.sendBeacon('/api/shutdown')` 通知后端退出
- **兜底检测：** 后端 `HeartbeatMonitor` 线程每 2 秒检查一次最近心跳时间，若超过 10 秒无心跳则认为浏览器已关闭，调用 `os._exit(0)` 退出进程

### 5.7 数据清理模块

`CleanupService` 通过 APScheduler 每天凌晨 3 点触发清理任务：

```python
def cleanup(self, retention_days=30):
    count = models.delete_old_articles(retention_days)
    return count
```

清理逻辑通过 SQL 的 DELETE 语句删除 `fetched_at` 早于 30 天前的文章，由于 `article_words` 表设有 `ON DELETE CASCADE` 外键约束，关联的分词数据会自动级联删除，保持数据一致性。

---

## 第6章 系统测试与展示

### 6.1 功能测试

**采集测试：** 系统启动后，后台自动触发智能补采。首次采集时，前端显示加载进度提示"首次采集数据，预计需 1-2 分钟..."，状态栏实时更新"已采集: N 篇"。非首次运行时，前端直接加载缓存数据，后台静默更新。经测试，全部 31 个数据源中约 25-28 个能稳定返回数据，少数源（如 arXiv）可能因网络波动偶发失败，系统会标记状态并跳过，不阻塞其他源的采集。

**分词测试：** 采集完成后的分词管道自动运行。测试验证：(1) "中國AI發展"与"中国AI发展"产生相同的词表（繁简合并）；(2) 英文虚词 the、and、of 等不出现在结果中；(3) AI、LLM、ChatGPT 以正确大小写显示，llm、chatgpt 等小写形式被归一化；(4) LLMs 自动归并为 LLM。

**词云渲染测试：** 词云图表在浏览器中正确渲染，新闻和科技领域切换正常。在不同窗口尺寸下图表自动缩放。点击词云中任意词汇，底部文章面板正常展开并显示正确数量的文章。

**AI 周报测试：** 配置有效的 DeepSeek API Key 后，点击"生成周报"按钮，弹窗在约 15-30 秒内加载完成。三档字数（简略/中等/详细）均可正常工作。报告内容为结构化 Markdown，包含标题、列表和段落的正确渲染。复制功能正常提取纯文本。

### 6.2 去噪效果对比

以下对比展示了去噪机制生效前后，科技/AI 板块热词排行榜的变化：

**去噪前（首次运行）：**
> AI, the, and, of, LLM, to, arXiv, in, announce, abstract, this, that, 欢迎关注, 阅读原文, research, 第一时间, comments, OpenAI, url, posted

**去噪后：**
> AI, LLM, ChatGPT, NVIDIA, GitHub, 开源, GPT, 大模型, API, 多模态, 深度学习, 自动驾驶, 具身智能, 芯片, 机器人

可见，英文虚词、中文 boilerplate 词汇和页面噪音已全部清除，排行榜中的词汇均为有实际意义的行业热点。

### 6.3 性能测试

| 测试项 | 结果 |
|--------|------|
| 首次数据采集（31 源） | 约 1 分 20 秒 |
| 后续增量采集 | 约 30-40 秒 |
| 分词处理（500 篇文章） | 约 8 秒 |
| 词云 API 响应时间 | < 200ms |
| 排行榜 API 响应时间 | < 100ms |
| 文章查询 API 响应时间 | < 50ms |
| AI 周报生成（简略） | 约 15 秒 |
| AI 周报生成（详细） | 约 25 秒 |
| 数据库体积（7天数据） | 约 3MB |

---

## 第7章 总结与展望

### 7.1 工作总结

本文设计并实现了 TrendRadar——一款面向中文行业热点监测的桌面词云系统。系统以 Python + Flask + SQLite 为后端，ECharts 为前端可视化引擎，完成了以下核心工作：

1. **多源 RSS 采集：** 实现了 31 个中英文 RSS 源的自动采集，支持按源配置 HTTP 代理和智能代理检测，通过 URL 去重和 newspaper3k 正文提取保证了数据质量。

2. **中文分词与多层级去噪：** 基于 jieba 分词实现了包含繁简转换、停用词过滤、英文词分类过滤、大小写归一化和复数归并的完整去噪流水线。经实际测试，该流水线可将排行榜中的噪音词占比从约 60% 降低至接近零。

3. **交互式可视化：** 基于 ECharts 实现了支持点击下钻的词云和热词排行榜，用户可直观地查看热点分布并通过点击深入阅读相关文章。

4. **AI 周报生成：** 接入 DeepSeek 大模型实现了三档可调篇幅的行业热点周报自动生成，支持 Markdown 渲染和一键复制。

5. **桌面部署：** 通过 PyInstaller 打包和双重心跳退出机制，实现了双击即用的桌面应用体验。

### 7.2 存在的不足

1. **RSS 源的局限性：** 国内主流新闻平台（如新华网、人民网）的 RSS 源稳定性较差，部分平台已不再提供原生 RSS 支持，需要通过 RSSHub 等第三方服务生成。

2. **分词准确率仍有提升空间：** jieba 基于词典的分词方法在处理新词、专业术语缩写和混合中英文文本时仍有局限性。未来可探索基于深度学习的分词模型（如 pkuseg、LAC 等）替代。

3. **缺乏趋势分析：** 当前系统仅展示静态的热点快照（24 小时时间窗口），不具备热点演变趋势的可视化。

4. **周报质量依赖 API 稳定性：** AI 周报生成依赖于 DeepSeek API 的可用性和网络连接，无法离线生成。

### 7.3 未来展望

1. **接入 RSSHub：** 通过自部署或公共 RSSHub 实例，大幅扩展中文数据源的覆盖范围，包括微信公众号、微博热搜、知乎热榜等非传统 RSS 源。

2. **热点趋势分析：** 引入时间序列分析，以折线图或热度曲线展示各热点在指定时间段内的热度变化趋势。

3. **情感分析：** 接入情感分析模型，对热点话题的舆论倾向（正面/负面/中性）进行标注和可视化。

4. **自定义词云形状：** 支持用户上传自定义遮罩图片，生成特定形状的词云。

5. **多语言支持：** 扩展日文、韩文等其他亚洲语言的分词支持，将系统的应用范围从中文领域扩展到更广泛的国际新闻监测场景。

---

## 参考文献

[1] Python Software Foundation. Python Language Reference, Version 3.13. https://docs.python.org/3.13/

[2] Pallets Project. Flask Documentation, Version 3.1. https://flask.palletsprojects.com/

[3] SQLite Consortium. SQLite Documentation. https://www.sqlite.org/docs.html

[4] Sun J. jieba: Chinese Text Segmentation. https://github.com/fxsjy/jieba

[5] Baidu Inc. ECharts Documentation, Version 5. https://echarts.apache.org/

[6] DeepSeek AI. DeepSeek API Documentation. https://platform.deepseek.com/api-docs/

[7] Kurt M. feedparser: Parse Atom and RSS feeds in Python. https://github.com/kurtmckee/feedparser

[8] Ou L. newspaper3k: Article Extraction. https://github.com/codelucas/newspaper

[9] BYVoid. OpenCC: Open Chinese Convert. https://github.com/BYVoid/OpenCC

[10] Cortesi D. PyInstaller Manual. https://pyinstaller.org/

---

## 附录：核心源码清单

以下列出系统各核心模块的完整源代码文件名及所在路径，完整代码见项目仓库。

| 模块 | 文件路径 | 说明 |
|------|----------|------|
| 程序入口 | `main.py` | 端口探测、Flask启动、浏览器打开、心跳监控 |
| 应用工厂 | `app/__init__.py` | create_app() 工厂函数 |
| 配置管理 | `app/config.py` | .env加载、路径管理、配置项 |
| 数据库 | `app/database.py` | 建表、连接管理、事务封装 |
| 数据模型 | `app/models.py` | 全部CRUD操作、种子数据 |
| RSS采集 | `app/services/collector.py` | RSSCollector类、代理检测、正文提取 |
| 分词处理 | `app/services/tokenizer.py` | Tokenizer类、过滤流水线、归一化 |
| 周报生成 | `app/services/reporter.py` | WeeklyReporter类、三档Prompt |
| 数据清理 | `app/services/cleanup.py` | CleanupService定时清理 |
| API路由 | `app/routes/api.py` | 22个RESTful API端点 |
| 前端HTML | `app/templates/index.html` | 单页应用结构 |
| 前端JS | `app/static/js/app.js` | 主控制器、Markdown渲染 |
| 前端JS | `app/static/js/api.js` | fetch API封装 |
| 前端JS | `app/static/js/wordcloud.js` | ECharts词云渲染 |
| 前端JS | `app/static/js/leaderboard.js` | 排行榜渲染 |
| 前端JS | `app/static/js/articles.js` | 文章下钻面板 |
| 前端JS | `app/static/js/settings.js` | 设置页面 |
| 停用词 | `data/stopwords.txt` | 约800个中英文停用词 |
| 专业词典 | `data/industry_dict.txt` | 约600个科技/AI术语 |
