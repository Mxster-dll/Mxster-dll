# 个人主页统计卡片：启用说明

README 只展示已能加载的数据。以下两项需先完成账号侧设置；不要把令牌提交到仓库或发在聊天里。

## 历史新增 / 删除代码行

工作流 `metrics-lines.yml` 使用 lowlighter/metrics 的 Lines 社区插件，统计账号拥有的仓库中 GitHub 可提供的贡献者周统计，并生成 `assets/lines.svg`。这不是当前工作区的代码规模，也不是跨所有仓库去重后的精确终身 diff；GitHub 未提供统计的仓库可能缺失。

启用步骤：

1. 在 GitHub 个人设置中创建 **classic personal access token**，不勾选任何 scope。公开仓库统计不需额外权限；不要使用 fine-grained token。
2. 在本仓库 **Settings → Secrets and variables → Actions** 添加 repository secret `METRICS_TOKEN`，值填入刚创建的令牌。
3. 在 Actions 中手动运行 **Update code change statistics**。成功生成并检查 SVG 后，再将以下社区卡片加到 README 统计卡区域：

~~~html
<p>
  <img width="99%" alt="GitHub 公开仓库历史新增与删除代码行统计" src="./assets/lines.svg" />
</p>
~~~

工作流每周一（UTC）自动更新。仓库 Actions 设置还需允许工作流写入内容；若写回受限，需由仓库所有者调整权限。

## WakaTime 编程时长

需要有真实采集记录的 WakaTime 账号，并在隐私设置公开编程时间、语言、编辑器、操作系统及类别。确认公开统计页可见后，将 `WAKATIME_USERNAME` 替换为真实用户名，再把下面的社区卡片放入 README；不要保留占位用户名：

~~~html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github-readme-stats.zcy.dev/api/wakatime?username=WAKATIME_USERNAME&amp;layout=compact&amp;locale=cn&amp;bg_color=00000000&amp;border_color=3d444d&amp;title_color=4493f8&amp;text_color=9198a1&amp;icon_color=9198a1&amp;border_radius=6" />
  <img width="49%" alt="WakaTime 编程时长与语言统计" src="https://github-readme-stats.zcy.dev/api/wakatime?username=WAKATIME_USERNAME&amp;layout=compact&amp;locale=cn&amp;bg_color=00000000&amp;border_color=d1d9e0&amp;title_color=0969da&amp;text_color=59636e&amp;icon_color=59636e&amp;border_radius=6" />
</picture>
~~~

如果尚无公开 WakaTime 数据，请不要启用，以免主页显示错误卡片。
