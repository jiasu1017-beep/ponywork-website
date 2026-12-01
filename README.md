# 小马办公官网

这里是 Windows 桌面软件小马办公的公开产品站和客户端更新仓库。页面使用中文品牌「小马办公」，软件标识、压缩包和可执行文件沿用 PonyWork。正式站由 GitHub Pages 从 `main` 根目录发布。[访问官网](https://jiasu1017-beep.github.io/ponywork-website/)

## 从零运行

已有 PonyWork 工作区时进入独立仓库 `website/`。单独开发官网可执行以下命令。

```powershell
git clone https://github.com/jiasu1017-beep/ponywork-website.git
cd ponywork-website
python tools/build.py
python tools/preview.py
```

打开 `http://127.0.0.1:8743/ponywork-website/`，按 Ctrl+C 关闭。端口占用时使用 `python tools/preview.py --port 8744`。生成和预览只依赖 Python 3.10+ 标准库，离线即可运行。官网没有数据库、迁移、环境密钥或 npm 构建步骤。账户和管理后台属于独立桌面服务，开发官网无需启动。发布的 HTML 本身包含正文、导航、下载和发布历史。

## 内容与构建

| 修改对象 | 编辑入口 |
| --- | --- |
| 首页、功能、文档、FAQ、反馈和说明页 | `content/*.html` 语义化正文片段 |
| 导航、页脚、SEO、站点地图、结构化数据 | `tools/build.py` |
| 下载页、更新日志、版本选择与校验 | `tools/releases.py`、`data/releases.json` |
| 公共样式、交互、反馈草稿、下载量 | `styles.css`、`site.js`、`feedback.js`、`release-count.js` |
| 实际界面、品牌图 | `images/optimized/` |

更改正文或版本快照后运行 `python tools/build.py`。根目录 HTML、`sitemap.xml` 和 `robots.txt` 是供托管服务直接读取的产物，要和源文件一起进入版本控制。`_config.yml` 将编辑源、测试、版本快照和维护文档排除在 Pages 生成结果之外。不要在网站工作区存放私有配置。

## 测试

```powershell
python tools/build.py --check
python -m unittest discover -s tools -v
node --check site.js
node --check feedback.js
node --check release-count.js
```

浏览器验证需要 Microsoft Edge 和 Python Playwright。可在站外的临时虚拟环境中执行 `python -m pip install playwright`，然后运行 `python tools/browser_smoke.py`。该测试启动独立回环服务器，使用隔离浏览器数据，并模拟统计接口和网络故障。不会发布 Issue 或发送邮件。测试矩阵与测量条件见 [验收报告](OPTIMIZATION_REPORT.md)。

## 发布版本和更新网站

1. 取得软件正式发布授权后，按 PonyWork 双仓库流程发布同版本 ZIP 和校验文件。用户公开下载源是本仓库的 Release。客户端读取本仓库的 `releases/latest`。
2. 运行 `python tools/releases.py refresh`。命令通过 GitHub 公共 API 获取最新正式版及发布历史，核对包名、资产状态、主机、大小和摘要，下载最新校验文件核对内容后原子替换本地快照。网络中断、限流或不匹配时，原快照保留。核对两个仓库中的包摘要也属于发布验收。
3. 运行构建与测试，复核差异。只有网站内容改动时，不必创建软件 Release。每次正式软件发布都应同步刷新快照，避免客户端和官网推荐版本错位。
4. 经授权推送网站仓库 `main` 后，等待 GitHub Pages 构建部署成功。在项目子路径验证首页、下载、深层 404、分享图、站点地图与校验文件。检查匿名窗口中 ZIP 的下载和 SHA-256。官网不需要额外部署 Nginx、Docker、数据库或证书。HTTPS 由 Pages 提供。
5. 网站回滚使用上一个通过验收的提交创建回退提交，连同内容源、快照、页面和图片一起恢复。网页回退与客户端 Release 的 latest 指针是两项独立操作，如涉及客户端版本回退需单独评估数据兼容性并获得授权。保留既有 Release、ZIP 及校验文件。

## 常见维护问题

- **浏览器仍显示旧版** 先运行构建一致性检查，再核对网站仓库推送分支、Pages 部署使用的提交和浏览器缓存。父仓库中的 website 引用与独立网站仓库分别维护。
- **下载量读取失败** 检查 GitHub API 的状态、限流和资产名。数字是当前指定 ZIP 在 GitHub 的累计下载数，成功结果按版本在标签页会话中缓存十分钟。
- **分享卡片未刷新** 确认正式 URL 的 Open Graph 标签和 `images/optimized/share.png` 对匿名访问可用。微信、QQ 可能保留自己的缓存。
- **需要恢复站点** 从 Git 恢复网站源码和已验证版本快照后重新生成。官网不保存访客数据库或反馈副本。桌面服务的数据与备份位置见 PonyWork 主仓库后端文档。

视觉规范见 [设计系统](DESIGN_SYSTEM.md)。本轮变更、验收和后续计划集中记录在 [优化报告](OPTIMIZATION_REPORT.md)。
