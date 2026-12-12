"""Build the public discovery snapshot. Only scheduled jobs contact search providers."""
from html import unescape
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit

import httpx

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "content/discovery.json"
RELEASES = {
    "Comfy-Org/ComfyUI": ("工作流", "制作图像和视频工作流。升级前对照发行说明，确认自定义节点是否兼容。"),
    "Comfy-Org/ComfyUI_frontend": ("工作流", "跟进节点编辑器、画布交互与工作流管理的更新。"),
    "huggingface/diffusers": ("视频生成", "查看新接入的扩散模型、图像与视频推理管线和显存优化。"),
    "huggingface/transformers": ("多模态", "跟进新模型支持、推理接口与图文理解能力的变化。"),
    "ggml-org/llama.cpp": ("本地推理", "查看本地运行量化模型时可用的硬件加速和推理更新。"),
    "ollama/ollama": ("本地推理", "查看本地模型服务的版本变化、模型支持与安装包。"),
}
SEARCHES = [
    ("free", "云算力", 'free GPU credits students (site:cloud.google.com OR site:aws.amazon.com OR site:azure.microsoft.com)'),
    ("free", "API 额度", 'AI API "free tier" (site:ai.google.dev OR site:developers.cloudflare.com OR site:console.groq.com)'),
    ("free", "学生福利", 'developer benefits university students (site:education.github.com OR site:jetbrains.com OR site:education.oracle.com)'),
    ("ai", "视频生成", 'site:huggingface.co/blog video generation release'),
    ("ai", "工作流", 'site:blog.comfy.org video workflow new models'),
    ("ai", "视频论文", 'site:arxiv.org/abs/ video generation controllable diffusion'),
]
TOPICS = {"developer-tools": "开发工具", "machine-learning": "机器学习", "embedded": "嵌入式"}
OFFICIAL = {"cloud.google.com", "aws.amazon.com", "azure.microsoft.com", "ai.google.dev",
            "developers.cloudflare.com", "console.groq.com", "education.github.com",
            "www.jetbrains.com", "jetbrains.com", "education.oracle.com", "huggingface.co",
            "blog.comfy.org", "arxiv.org"}


def clean(value, limit=220):
    return " ".join(str(value or "").split())[:limit]


def safe_url(link, hosts):
    try:
        url = urlsplit(link)
        if url.scheme != "https" or url.netloc not in hosts or "\\" in link:
            return ""
        return urlunsplit(("https", url.netloc, url.path.rstrip("/") or "/", url.query, ""))
    except (ValueError, TypeError):
        return ""


def request(client, url, **kwargs):
    if urlsplit(url).hostname == "api.github.com" and os.getenv("DISCOVERY_GITHUB_TOKEN"):
        kwargs["headers"] = {"Authorization": "Bearer " + os.environ["DISCOVERY_GITHUB_TOKEN"]}
    try:
        response = client.request("POST" if "json" in kwargs else "GET", url, **kwargs)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        print("Source unavailable:", urlsplit(url).hostname, type(exc).__name__, getattr(getattr(exc, "response", None), "status_code", ""))
        return None


PACK = "https://education.github.com/pack"
STUDENT_TOOLS = {
    "Name.com": "给作品集和学生项目申请域名。先看可选后缀、免费期限与续费价格。",
    "GitHub Codespaces": "在浏览器中打开云端开发环境。运行项目前先查看每月计算和存储额度。",
    "GitHub Copilot": "查看在校生可申请的 AI 编程服务、模型范围与用量限制。",
    "MongoDB": "给课程项目配一个云数据库。先确认可用额度与到期后的处理方式。",
    "DataCamp": "用交互式练习学习数据分析。进入学生包查看包含的课程和学习期限。",
    "Heroku": "为课程网站或 API 原型查看云端部署优惠，注意额度期限和超额费用。",
    "Deepnote": "和同学在云端笔记本里协作分析数据，查看教育计划的资源限制。",
    "FrontendMasters": "练习 JavaScript 和前端工程，查看参与学生可访问的课程。",
    "GitHub Pages": "为开源仓库创建静态文档站，或发布个人作品集。",
}


def student_items(client):
    try:
        page = client.get(PACK, headers={"Accept-Language": "en-US,en;q=0.9"})
        page.raise_for_status()
    except httpx.HTTPError:
        print("Student directory unavailable")
        return
    for card in page.text.split('class="pack-offer-card ')[1:]:
        match = re.search(r'<h3 id="([a-zA-Z0-9_-]+)"[^>]*>([^<]+)</h3>', card)
        if match:
            name = unescape(match[2]).strip()
            if name in STUDENT_TOOLS:
                yield dict(section="free", title=name, url=PACK + "#" + match[1],
                           description=STUDENT_TOOLS[name], tag="学生福利",
                           source="GitHub Education", meta="学生包收录 · 条件见官网")


def github_items(client, now):
    for repo, (tag, description) in RELEASES.items():
        release = request(client, f"https://api.github.com/repos/{repo}/releases/latest")
        if not release:
            continue
        url = safe_url(release["html_url"], {"github.com"})
        if url:
            yield dict(section="ai", title=repo.split("/")[1], tag=tag, url=url,
                       description=description, meta=clean(release["tag_name"], 40),
                       date=release["published_at"][:10], source="GitHub Releases")
    since = (now - timedelta(days=120)).date()
    for topic, tag in TOPICS.items():
        query = f"topic:{topic} stars:30..3000 archived:false fork:false created:>{since}"
        data = request(client, "https://api.github.com/search/repositories",
                       params={"q": query, "sort": "stars", "per_page": 30})
        count = 0
        for repo in (data or {}).get("items", []):
            license_id = (repo.get("license") or {}).get("spdx_id")
            url = safe_url(repo["html_url"], {"github.com"})
            if not url or not repo.get("description") or license_id in (None, "NOASSERTION"):
                continue
            if re.search(r"[\u4e00-\u9fff]", repo["description"]):
                continue
            yield dict(section="oss", title=repo["full_name"], url=url, tag=tag,
                       description=clean(repo["description"]), source="GitHub",
                       meta=f"★ {repo['stargazers_count']:,} · {license_id}", date=repo["created_at"][:10])
            count += 1
            if count == 4:
                break


def search(client, key, query, chinese=False, recent=False):
    params = dict(q=query, hl="zh-CN" if chinese else "en", gl="cn" if chinese else "us", brd_json=1)
    if recent:
        params["tbs"] = "qdr:m"
    result = request(client, "https://api.brightdata.com/request",
                     headers={"Authorization": f"Bearer {key}"},
                     json={"zone": os.getenv("BRIGHTDATA_ZONE") or "serp_api1",
                           "url": "https://www.google.com/search?" + urlencode(params), "format": "raw"})
    if isinstance(result, dict) and isinstance(result.get("organic"), list):
        return result["organic"]
    return None


def enrich(client, key, items, today):
    for section, tag, query in SEARCHES:
        results = search(client, key, query, recent=section == "ai")
        if results is None:
            continue
        added = 0
        for row in results:
            link = safe_url(row.get("link") or "", OFFICIAL)
            if not link or not row.get("title") or not row.get("description"):
                continue
            if "site:" + urlsplit(link).hostname.removeprefix("www.") not in query:
                continue
            if any(item["url"].rstrip("/") == link.rstrip("/") for item in items):
                continue
            items.append(dict(section=section, title=clean(row["title"], 100), tag=tag,
                              url=link, description=clean(row["description"]), date=today,
                              source=urlsplit(link).hostname, meta="搜索线索"))
            added += 1
            if added == 3:
                break
    for item in [i for i in items if i["section"] == "oss"][:12]:
        results = search(client, key, '"' + item["title"] + '" 教程 -site:github.com', chinese=True)
        if results is not None:
            item["zhHits"] = sum(bool(re.search(r"[\u4e00-\u9fff]", str(r.get("title", ""))))
                                 for r in results[:10])


def build():
    now = datetime.now(timezone.utc)
    items = json.loads((ROOT / "content/discovery-free.json").read_text(encoding="utf-8"))
    key = os.getenv("BRIGHTDATA_API_KEY", "").strip()
    with httpx.Client(timeout=22, headers={"User-Agent": "ChongyueDiscovery/1.0"}) as client:
        items.extend(student_items(client))
        seen = set()
        for item in github_items(client, now):
            if item["url"] not in seen:
                items.append(item)
                seen.add(item["url"])
        if key:
            enrich(client, key, items, now.date().isoformat())
            if not any(i.get("zhHits") is not None or i["meta"] == "搜索线索" for i in items):
                raise RuntimeError("Search unavailable. Check the Bright Data zone and Actions secret.")
    counts = {section: sum(i["section"] == section for i in items) for section in ("free", "ai", "oss")}
    print(counts)
    if min(counts.values()) < 2:
        raise RuntimeError("Incomplete feed, retaining previous snapshot")
    snapshot = {"updated": now.isoformat(timespec="seconds"), "items": items}
    TARGET.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
