"""Render the Pages checkout with Python 3.10+ and the checked-in release snapshot."""
import argparse
import json
import sys
from urllib.parse import urlsplit
from html import escape
from pathlib import Path
from string import Template

import releases

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://jiasu1017-beep.github.io/ponywork-website/"
PAGES = {
    "index": ("小马办公 · Windows 桌面效率工具", "集中启动软件、文档和项目目录，用集合、工作日志、备忘录、远程桌面和定时关机组织日常工作。"),
    "features": ("产品功能", "了解应用批量导入、集合启动、工作日志、远程桌面和定时关机的实际使用场景。"),
    "download": ("下载 Windows 版", "获取 Windows 64 位完整 ZIP、SHA-256 校验值、备用下载地址与解压运行说明。"),
    "changelog": ("更新日志", "按版本查阅小马办公的发布记录、更新内容和历史下载。"),
    "help": ("使用文档", "从安装入门，到应用分类、系统托盘、远程桌面、云端备份和常见问题。"),
    "feedback": ("用户反馈", "整理软件问题、兼容性反馈及产品建议，通过维护者公布的渠道联系。"),
    "account": ("桌面账户指南", "了解桌面端的账户入口、登录及云端功能。"),
    "about": ("关于小马办公", "了解小马办公的产品理念、开发历程和维护者联系方式。"),
    "privacy": ("隐私说明", "了解官网访问、桌面本地数据、账户、反馈和第三方服务的数据流向。"),
    "terms": ("使用条款", "了解小马办公下载、使用和授权相关说明。"),
    "404": ("找不到该页面", "返回小马办公首页或使用文档。"),
}
NAV = [("index", "首页"), ("features", "产品功能"), ("changelog", "更新日志"), ("help", "使用文档")]
FOOT = {"产品": [("features", "产品功能"), ("download", "软件下载"), ("changelog", "更新日志")],
        "支持": [("help", "使用文档"), ("help.html#faq", "常见问题"), ("feedback", "用户反馈"), ("account", "账户指南")],
        "关于": [("about", "关于与联系"), ("privacy", "隐私说明"), ("terms", "使用条款")]}


def link(key, label, page):
    href = key if ".html" in key else key + ".html"
    current = ' aria-current="page"' if key == page else ""
    return f'<a href="{href}"{current}>{label}</a>'


def render(page, release):
    title, desc = PAGES[page]
    if page != "index":
        title += " · 小马办公"
    canonical = BASE + ("" if page == "index" else page + ".html")
    brand = '<a class="brand" href="index.html"><img src="images/optimized/logo.webp" width="40" height="40" alt="">小马办公</a>'
    nav = "".join(link(key, label, page) for key, label in NAV)
    foot = "".join('<div><strong>' + group + '</strong>' + "".join(link(k, v, page) for k, v in items) + '</div>' for group, items in FOOT.items())
    meta = ""
    extra = ""
    if page == "download":
        body = releases.render_download()
        extra = '<script defer src="release-count.js"></script>'
    elif page == "changelog":
        body = releases.render_changelog()
    elif page == "404":
        body = '<div class="wrap intro"><p class="kicker">404</p><h1>找不到这个页面。</h1><p>地址可能已经变更。可以从首页重新开始，或在使用文档中搜索。</p><div class="actions"><a class="button" href="index.html">返回首页</a><a href="help.html">查看文档</a></div></div>'
        meta = f'<base href="{urlsplit(BASE).path}"><meta name="robots" content="noindex">'
    else:
        body = (ROOT / "content" / (page + ".html")).read_text("utf-8")
        if page == "features":
            body = Template(body).substitute(tag=escape(release["tag"]), date=escape(release["date"]))
        if page == "index":
            body = Template(body).substitute(**{k: escape(str(release[k]), quote=True) for k in ("tag", "date", "size_label", "url")},
                hero_large="images/optimized/workspace-large.webp",
                hero_width=900, hero_height=480, hero_caption="应用管理 · v1.2.0 实拍")
            schema = {"@context":"https://schema.org","@type":"SoftwareApplication","name":"小马办公",
                      "alternateName":"PonyWork","operatingSystem":"Windows x64","applicationCategory":"BusinessApplication",
                      "softwareVersion":release["tag"].lstrip("v"),"downloadUrl":release["url"],"url":BASE}
            meta += '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False) + '</script>'
        if page == "feedback":
            extra = '<script defer src="feedback.js"></script>'
    active = ' aria-current="page"' if page == "download" else ""
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{meta}<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self' https://api.github.com; object-src 'none'; form-action 'none'; base-uri 'self'"><meta name="referrer" content="strict-origin-when-cross-origin"><title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{canonical}">
<meta property="og:locale" content="zh_CN"><meta property="og:type" content="website"><meta property="og:site_name" content="小马办公">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}images/optimized/share.png"><meta property="og:image:alt" content="小马办公助手品牌图"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="images/optimized/logo.webp"><link rel="stylesheet" href="styles.css"><script defer src="site.js"></script>{extra}</head>
<body><a class="skip" href="#main">跳至正文</a><header class="top"><div class="wrap top-inner">{brand}
<details class="mobile-menu"><summary>菜单</summary><nav aria-label="移动主导航">{nav}</nav></details>
<nav id="global-nav" class="global-nav" aria-label="主导航">{nav}</nav>
<div class="top-actions"><button type="button" class="theme-toggle" hidden aria-label="切换主题"><span aria-hidden="true">◐</span></button><a class="button compact" href="download.html"{active}>软件下载</a></div>
</div></header><main id="main">{body}</main>
<footer><div class="wrap footer-inner"><div>{brand}<p>让工具服务于工作，让效率回归简单。</p></div>{foot}</div><div class="wrap copyright">© 小马办公 · PonyWork</div></footer></body></html>
'''


def outputs():
    release = releases.latest()
    result = {page + ".html": render(page, release) for page in PAGES}
    result["sitemap.xml"] = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f'  <url><loc>{BASE}{"" if p == "index" else p + ".html"}</loc></url>\n' for p in PAGES if p != "404") + "</urlset>\n"
    result["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated pages differ.")
    args = parser.parse_args()
    for name, content in outputs().items():
        path = ROOT / name
        if args.check:
            if not path.exists() or path.read_text("utf-8") != content:
                sys.exit(f"Regenerate {name} with python tools/build.py")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
