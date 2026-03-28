#!/usr/bin/env python3
"""
信源资源统一适配器
支持多类型信源接入，提供统一的数据获取接口

支持的信源类型：
- 新闻API：NewsAPI、GNews、MediaStack、CurrentsAPI
- RSS订阅源：通用RSS/Atom订阅
- 数据库接口：预留扩展接口

使用说明：
1. 首次使用需配置对应信源的API Key
2. 调用时指定source_type和source_name参数
3. 返回统一的数据格式

凭证配置：
- NewsAPI: COZE_NEWSAPI_{skill_id}
- GNews: COZE_GNEWS_{skill_id}
- MediaStack: COZE_MEDIASTACK_{skill_id}
- CurrentsAPI: COZE_CURRENTSAPI_{skill_id}
"""

import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

# 使用coze_workload_identity的requests处理认证
try:
    from coze_workload_identity import requests
except ImportError:
    import requests

# Skill ID - 构建时确定
SKILL_ID = "7622186505380954175"

# 支持的信源配置
NEWS_SOURCES = {
    "newsapi": {
        "name": "NewsAPI",
        "type": "api",
        "base_url": "https://newsapi.org/v2",
        "credential_key": f"COZE_NEWSAPI_{SKILL_ID}",
        "auth_method": "query",  # query or header
        "auth_param": "apiKey",
        "endpoints": {
            "top_headlines": "/top-headlines",
            "everything": "/everything",
            "sources": "/sources"
        },
        "features": ["keywords", "category", "country", "language", "date_range"]
    },
    "gnews": {
        "name": "GNews",
        "type": "api",
        "base_url": "https://gnews.io/api/v4",
        "credential_key": f"COZE_GNEWS_{SKILL_ID}",
        "auth_method": "query",
        "auth_param": "token",
        "endpoints": {
            "top_headlines": "/top-headlines",
            "search": "/search"
        },
        "features": ["keywords", "category", "country", "language", "date_range"]
    },
    "mediastack": {
        "name": "MediaStack",
        "type": "api",
        "base_url": "http://api.mediastack.com/v1",
        "credential_key": f"COZE_MEDIASTACK_{SKILL_ID}",
        "auth_method": "query",
        "auth_param": "access_key",
        "endpoints": {
            "news": "/news",
            "sources": "/sources"
        },
        "features": ["keywords", "category", "country", "language", "date_range"]
    },
    "currentsapi": {
        "name": "CurrentsAPI",
        "type": "api",
        "base_url": "https://api.currentsapi.services/v1",
        "credential_key": f"COZE_CURRENTSAPI_{SKILL_ID}",
        "auth_method": "query",
        "auth_param": "apiKey",
        "endpoints": {
            "latest_news": "/latest-news",
            "search": "/search"
        },
        "features": ["keywords", "category", "country", "language", "date_range"]
    },
    "rss": {
        "name": "RSS订阅源",
        "type": "rss",
        "credential_key": None,  # RSS通常无需凭证
        "features": ["url", "category"]
    }
}

# 常用RSS订阅源
RSS_FEEDS = {
    "reuters_world": {
        "name": "路透社 - 国际",
        "url": "https://www.reutersagency.com/feed/?taxonomy=best-topics&post_type=best",
        "category": "international",
        "credibility": "B"
    },
    "bbc_world": {
        "name": "BBC - 国际",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "category": "international",
        "credibility": "C"
    },
    "ap_news": {
        "name": "美联社 - 热点新闻",
        "url": "https://news.google.com/rss/search?q=when:24h+allinurl:apnews.com&hl=en-US&gl=US&ceid=US:en",
        "category": "breaking",
        "credibility": "B"
    },
    "aljazeera_world": {
        "name": "半岛电视台 - 国际",
        "url": "https://www.aljazeera.com/xml/rss/all.xml",
        "category": "international",
        "credibility": "C"
    },
    "wsj_world": {
        "name": "华尔街日报 - 国际",
        "url": "https://feeds.a.dj.com/rss/RSSWorldNews.xml",
        "category": "international",
        "credibility": "C"
    },
    "ft_world": {
        "name": "金融时报 - 国际",
        "url": "https://www.ft.com/rss/home",
        "category": "international",
        "credibility": "C"
    },
    "xinhua_world": {
        "name": "新华社 - 国际",
        "url": "http://www.news.cn/world/news_world.xml",
        "category": "international",
        "credibility": "A"
    },
    "people_world": {
        "name": "人民网 - 国际",
        "url": "http://www.people.com.cn/rss/world.xml",
        "category": "international",
        "credibility": "A"
    }
}


def get_credential(source_name: str) -> Optional[str]:
    """获取指定信源的API凭证"""
    config = NEWS_SOURCES.get(source_name)
    if not config or not config.get("credential_key"):
        return None
    return os.getenv(config["credential_key"])


def list_sources() -> Dict:
    """列出所有支持的信源"""
    sources = []
    
    for key, config in NEWS_SOURCES.items():
        if config["type"] == "api":
            sources.append({
                "id": key,
                "name": config["name"],
                "type": config["type"],
                "features": config["features"],
                "configured": bool(get_credential(key))
            })
        elif config["type"] == "rss":
            # RSS源列出预设订阅
            rss_feeds = []
            for feed_key, feed_config in RSS_FEEDS.items():
                rss_feeds.append({
                    "id": feed_key,
                    "name": feed_config["name"],
                    "category": feed_config["category"],
                    "credibility": feed_config["credibility"]
                })
            sources.append({
                "id": key,
                "name": config["name"],
                "type": config["type"],
                "features": config["features"],
                "presets": rss_feeds,
                "configured": True  # RSS无需配置
            })
    
    return {
        "sources": sources,
        "total": len(sources),
        "api_sources": sum(1 for s in sources if s["type"] == "api"),
        "rss_sources": sum(1 for s in sources if s["type"] == "rss")
    }


def check_source_status(source_name: str) -> Dict:
    """检查指定信源的配置状态"""
    config = NEWS_SOURCES.get(source_name)
    if not config:
        return {
            "error": f"不支持的信源: {source_name}",
            "supported_sources": list(NEWS_SOURCES.keys())
        }
    
    credential = get_credential(source_name)
    result = {
        "source": source_name,
        "name": config["name"],
        "type": config["type"],
        "features": config["features"],
        "configured": bool(credential) if config["type"] == "api" else True
    }
    
    if config["type"] == "api":
        result["message"] = "已配置" if credential else "未配置，请使用 skill_credentials 工具配置"
        result["credential_key"] = config["credential_key"]
    else:
        result["message"] = "RSS订阅源无需配置凭证"
    
    return result


def normalize_news_item(item: Dict, source: str) -> Dict:
    """标准化新闻条目格式"""
    return {
        "title": item.get("title", ""),
        "description": item.get("description", "") or item.get("summary", ""),
        "url": item.get("url", "") or item.get("link", ""),
        "source": source,
        "author": item.get("author", "") or item.get("creator", ""),
        "published_at": item.get("publishedAt", "") or item.get("pubDate", ""),
        "image_url": item.get("urlToImage", "") or item.get("image", ""),
        "category": item.get("category", ""),
        "credibility_level": item.get("credibility", "C")
    }


def fetch_from_newsapi(keywords: str, credential: str, **kwargs) -> Dict:
    """从NewsAPI获取新闻"""
    base_url = NEWS_SOURCES["newsapi"]["base_url"]
    endpoint = kwargs.get("endpoint", "everything")
    url = f"{base_url}{NEWS_SOURCES['newsapi']['endpoints'].get(endpoint, '/everything')}"
    
    params = {
        "apiKey": credential,
        "q": keywords,
        "language": kwargs.get("language", "en"),
        "sortBy": kwargs.get("sort_by", "publishedAt"),
        "pageSize": kwargs.get("page_size", 20)
    }
    
    if kwargs.get("country"):
        params["country"] = kwargs["country"]
    if kwargs.get("category"):
        params["category"] = kwargs["category"]
    if kwargs.get("from_date"):
        params["from"] = kwargs["from_date"]
    if kwargs.get("to_date"):
        params["to"] = kwargs["to_date"]
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        data = response.json()
        if data.get("status") != "ok":
            return {"error": "API返回错误", "detail": data.get("message", "")}
        
        articles = [normalize_news_item(a, "NewsAPI") for a in data.get("articles", [])]
        
        return {
            "success": True,
            "source": "NewsAPI",
            "total": data.get("totalResults", 0),
            "articles": articles
        }
    except Exception as e:
        return {"error": f"获取新闻失败: {str(e)}"}


def fetch_from_gnews(keywords: str, credential: str, **kwargs) -> Dict:
    """从GNews获取新闻"""
    base_url = NEWS_SOURCES["gnews"]["base_url"]
    endpoint = kwargs.get("endpoint", "search")
    url = f"{base_url}{NEWS_SOURCES['gnews']['endpoints'].get(endpoint, '/search')}"
    
    params = {
        "token": credential,
        "q": keywords,
        "lang": kwargs.get("language", "en"),
        "max": kwargs.get("page_size", 20)
    }
    
    if kwargs.get("country"):
        params["country"] = kwargs["country"]
    if kwargs.get("category"):
        params["topic"] = kwargs["category"]
    if kwargs.get("from_date"):
        params["from"] = kwargs["from_date"]
    if kwargs.get("to_date"):
        params["to"] = kwargs["to_date"]
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        data = response.json()
        articles = [normalize_news_item(a, "GNews") for a in data.get("articles", [])]
        
        return {
            "success": True,
            "source": "GNews",
            "total": data.get("totalArticles", 0),
            "articles": articles
        }
    except Exception as e:
        return {"error": f"获取新闻失败: {str(e)}"}


def fetch_from_mediastack(keywords: str, credential: str, **kwargs) -> Dict:
    """从MediaStack获取新闻"""
    base_url = NEWS_SOURCES["mediastack"]["base_url"]
    url = f"{base_url}/news"
    
    params = {
        "access_key": credential,
        "keywords": keywords,
        "languages": kwargs.get("language", "en"),
        "limit": kwargs.get("page_size", 20)
    }
    
    if kwargs.get("country"):
        params["countries"] = kwargs["country"]
    if kwargs.get("category"):
        params["categories"] = kwargs["category"]
    if kwargs.get("from_date"):
        params["date"] = f"{kwargs['from_date']},{kwargs.get('to_date', '')}"
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        data = response.json()
        articles = [normalize_news_item(a, "MediaStack") for a in data.get("data", [])]
        
        return {
            "success": True,
            "source": "MediaStack",
            "total": data.get("pagination", {}).get("total", 0),
            "articles": articles
        }
    except Exception as e:
        return {"error": f"获取新闻失败: {str(e)}"}


def fetch_from_currentsapi(keywords: str, credential: str, **kwargs) -> Dict:
    """从CurrentsAPI获取新闻"""
    base_url = NEWS_SOURCES["currentsapi"]["base_url"]
    endpoint = "search" if keywords else "latest-news"
    url = f"{base_url}/{endpoint}"
    
    params = {
        "apiKey": credential
    }
    
    if keywords:
        params["keywords"] = keywords
    if kwargs.get("language"):
        params["language"] = kwargs["language"]
    if kwargs.get("country"):
        params["country"] = kwargs["country"]
    if kwargs.get("category"):
        params["category"] = kwargs["category"]
    
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        data = response.json()
        articles = [normalize_news_item(a, "CurrentsAPI") for a in data.get("news", [])]
        
        return {
            "success": True,
            "source": "CurrentsAPI",
            "total": len(articles),
            "articles": articles
        }
    except Exception as e:
        return {"error": f"获取新闻失败: {str(e)}"}


def parse_rss_feed(url: str, credibility: str = "C") -> Dict:
    """解析RSS订阅源"""
    try:
        response = requests.get(url, timeout=30)
        if response.status_code >= 400:
            return {"error": f"RSS请求失败: {response.status_code}"}
        
        root = ET.fromstring(response.content)
        articles = []
        
        # 处理RSS 2.0格式
        for item in root.findall(".//item"):
            article = {
                "title": item.findtext("title", ""),
                "description": item.findtext("description", ""),
                "url": item.findtext("link", ""),
                "published_at": item.findtext("pubDate", ""),
                "credibility": credibility
            }
            articles.append(normalize_news_item(article, "RSS"))
        
        # 处理Atom格式
        if not articles:
            for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry"):
                article = {
                    "title": entry.findtext("{http://www.w3.org/2005/Atom}title", ""),
                    "description": entry.findtext("{http://www.w3.org/2005/Atom}summary", ""),
                    "url": entry.find("{http://www.w3.org/2005/Atom}link").get("href", "") if entry.find("{http://www.w3.org/2005/Atom}link") is not None else "",
                    "published_at": entry.findtext("{http://www.w3.org/2005/Atom}published", ""),
                    "credibility": credibility
                }
                articles.append(normalize_news_item(article, "RSS"))
        
        return {
            "success": True,
            "source": "RSS",
            "url": url,
            "total": len(articles),
            "articles": articles
        }
    except Exception as e:
        return {"error": f"解析RSS失败: {str(e)}"}


def fetch_from_rss(feed_id: str = None, custom_url: str = None, **kwargs) -> Dict:
    """从RSS订阅源获取新闻"""
    if custom_url:
        return parse_rss_feed(custom_url, kwargs.get("credibility", "C"))
    
    if feed_id and feed_id in RSS_FEEDS:
        feed = RSS_FEEDS[feed_id]
        return parse_rss_feed(feed["url"], feed["credibility"])
    
    return {"error": "请提供有效的feed_id或custom_url"}


def fetch_news(source_name: str, keywords: str = "", **kwargs) -> Dict:
    """
    统一的新闻获取接口
    
    Args:
        source_name: 信源ID (newsapi/gnews/mediastack/currentsapi/rss)
        keywords: 搜索关键词
        **kwargs: 其他参数（language, country, category, date_range等）
        
    Returns:
        统一格式的新闻数据
    """
    config = NEWS_SOURCES.get(source_name)
    if not config:
        return {
            "error": f"不支持的信源: {source_name}",
            "supported_sources": list(NEWS_SOURCES.keys())
        }
    
    if config["type"] == "api":
        credential = get_credential(source_name)
        if not credential:
            return {
                "error": f"信源 {config['name']} 未配置凭证",
                "hint": f"请使用 skill_credentials 工具配置 {config['name']} 的API Key",
                "credential_key": config["credential_key"]
            }
        
        fetch_functions = {
            "newsapi": fetch_from_newsapi,
            "gnews": fetch_from_gnews,
            "mediastack": fetch_from_mediastack,
            "currentsapi": fetch_from_currentsapi
        }
        
        fetch_func = fetch_functions.get(source_name)
        if fetch_func:
            return fetch_func(keywords, credential, **kwargs)
    
    elif config["type"] == "rss":
        return fetch_from_rss(
            feed_id=kwargs.get("feed_id"),
            custom_url=kwargs.get("custom_url"),
            credibility=kwargs.get("credibility", "C")
        )
    
    return {"error": f"信源 {source_name} 的获取函数未实现"}


def fetch_multiple_sources(sources: List[str], keywords: str = "", **kwargs) -> Dict:
    """
    从多个信源获取新闻并合并结果
    
    Args:
        sources: 信源ID列表
        keywords: 搜索关键词
        **kwargs: 其他参数
        
    Returns:
        合并后的新闻数据
    """
    all_articles = []
    results = {}
    errors = []
    
    for source in sources:
        result = fetch_news(source, keywords, **kwargs)
        results[source] = result
        
        if result.get("success"):
            all_articles.extend(result.get("articles", []))
        else:
            errors.append({
                "source": source,
                "error": result.get("error", "未知错误")
            })
    
    # 按时间排序
    all_articles.sort(key=lambda x: x.get("published_at", ""), reverse=True)
    
    return {
        "success": len(all_articles) > 0,
        "total_articles": len(all_articles),
        "articles": all_articles,
        "sources_count": len(sources),
        "successful_sources": len(sources) - len(errors),
        "errors": errors if errors else None,
        "raw_results": results
    }


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="信源资源统一适配器 - 支持多类型新闻数据源接入",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  1. 列出所有支持的信源：
     python source_adapter.py --list-sources
     
  2. 检查信源配置状态：
     python source_adapter.py --check-source newsapi
     
  3. 从NewsAPI获取新闻：
     python source_adapter.py --fetch --source newsapi --keywords "international politics"
     
  4. 从RSS订阅源获取新闻：
     python source_adapter.py --fetch --source rss --feed-id reuters_world
     
  5. 从多个信源获取新闻：
     python source_adapter.py --fetch-multi --sources "newsapi,gnews" --keywords "breaking news"

凭证配置：
  使用 skill_credentials 工具配置对应信源的API Key：
  - NewsAPI: credential_name="newsapi"
  - GNews: credential_name="gnews"
  - MediaStack: credential_name="mediastack"
  - CurrentsAPI: credential_name="currentsapi"
        """
    )
    
    # 互斥参数组
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list-sources", action="store_true", help="列出所有支持的信源")
    group.add_argument("--check-source", type=str, metavar="SOURCE", help="检查指定信源的配置状态")
    group.add_argument("--fetch", action="store_true", help="从单个信源获取新闻")
    group.add_argument("--fetch-multi", action="store_true", help="从多个信源获取新闻")
    
    # 获取参数
    parser.add_argument("--source", type=str, help="信源ID")
    parser.add_argument("--sources", type=str, help="多个信源ID（逗号分隔）")
    parser.add_argument("--keywords", type=str, default="", help="搜索关键词")
    parser.add_argument("--language", type=str, default="en", help="语言代码")
    parser.add_argument("--country", type=str, help="国家代码")
    parser.add_argument("--category", type=str, help="新闻分类")
    parser.add_argument("--page-size", type=int, default=20, help="返回条目数")
    parser.add_argument("--feed-id", type=str, help="RSS订阅源ID")
    parser.add_argument("--custom-url", type=str, help="自定义RSS URL")
    
    args = parser.parse_args()
    
    result = {}
    
    if args.list_sources:
        result = list_sources()
    elif args.check_source:
        result = check_source_status(args.check_source)
    elif args.fetch:
        if not args.source:
            result = {"error": "--fetch 需要指定 --source 参数"}
        else:
            kwargs = {
                "language": args.language,
                "country": args.country,
                "category": args.category,
                "page_size": args.page_size,
                "feed_id": args.feed_id,
                "custom_url": args.custom_url
            }
            result = fetch_news(args.source, args.keywords, **{k: v for k, v in kwargs.items() if v})
    elif args.fetch_multi:
        if not args.sources:
            result = {"error": "--fetch-multi 需要指定 --sources 参数"}
        else:
            sources = [s.strip() for s in args.sources.split(",")]
            kwargs = {
                "language": args.language,
                "country": args.country,
                "category": args.category,
                "page_size": args.page_size
            }
            result = fetch_multiple_sources(sources, args.keywords, **{k: v for k, v in kwargs.items() if v})
    
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
