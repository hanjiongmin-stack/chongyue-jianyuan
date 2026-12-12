# 全球发现

入口在首页产品矩阵、全站下拉菜单、手机菜单和页脚。可直接分享 [/discover#free](https://chongyue-jianyuan.onrender.com/discover#free)、[/discover#ai](https://chongyue-jianyuan.onrender.com/discover#ai)、[/discover#oss](https://chongyue-jianyuan.onrender.com/discover#oss)。搜索和书签都在本机浏览器中处理，清除站点数据也会清除书签。

## 更新

GitHub Actions 的 Discovery 任务计划于每天 UTC 23:23（北京时间次日 07:23）运行。也可以在 Actions 中选主分支执行 Run workflow。修改采集脚本、免费资源清单或工作流后推送到 main 也会触发。实际时间受队列影响。

- 免费资源保留 content/discovery-free.json 中的官方入口，每天对照 [GitHub 教育礼包](https://education.github.com/pack) 上架的合作方。收录不代表每个地区或每个学生均符合资格。
- AI 前沿列出 GitHub 正式版的发布日期和版本号。简介说明工具用途，变更详情请看原始发布页。
- 海外开源从 GitHub 开发工具、机器学习和嵌入式主题中筛选近 120 天创建、30 到 3000 星、有明确许可证且简介不含汉字的项目。没有核验开发者国籍。使用项目时请查看原始许可。
- 采集任务只将公开 JSON 发布到 discovery-data 分支，不改写主分支。API 缓存 30 分钟。远程读取失败时保留上次可用数据，5 分钟后再试。重启时用仓库内的 content/discovery.json 兜底。页头时间表示数据采集时间。

## 开启可选的 Bright Data 搜索

在 [仓库 Actions Secrets](https://github.com/hanjiongmin-stack/chongyue-jianyuan/settings/secrets/actions/new) 中新增 `BRIGHTDATA_API_KEY`。默认区域为 `serp_api1`，其他区域可设置 Actions 变量 `BRIGHTDATA_ZONE`。密钥只交给采集步骤，无需配置 Render。勿提交密钥或在日志中打印请求头。

每次任务最多搜索 18 次，其中免费资源和 AI 各 3 次，开源项目最多 12 次。按每天一次、31 天计算，最多 558 次，手动运行和代码更新触发的任务另计。未设置密钥时不调用搜索接口。

搜索线索限定在脚本列出的站点，标注收录日期。开源项目用仓库全名与“教程”检索，排除 GitHub，按返回的前 10 条自然结果中含有汉字的标题数升序排列。它是选题线索，不能用来推断全网热度或判断是否存在中文教程。无数据时显示手动搜索入口。

## 本地验证

运行 `python -m unittest discover -s tests`。本地启动服务后，在装有 Chrome 和 Playwright 的环境运行 `python tests/discovery_browser.py http://127.0.0.1:8888 output/discovery`。

手动执行 `python scripts/discover.py` 会更新本地快照，若已设置搜索密钥会消耗对应额度。
