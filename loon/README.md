# Loon 自用配置

[loon.conf](loon.conf) 沿用 [Quantumult X](../quantumultx/quantumult.conf) 的 30 个策略组，另外显式定义了 `PROXY`。只需导入这一份文件。基础分流和域名拦截无需证书或插件。

## 首次使用

1. 把 [loon.conf](loon.conf) 保存到 iPhone 的「文件」，在 Loon 中导入并选用这份配置。
2. 在「配置」里添加本地节点或[节点订阅](https://nsloon.app/docs/Node/subscription/)。优先选服务商提供的 Loon 格式或通用节点 URI。请勿提交带私人订阅、节点或证书的副本。
3. 等节点和远程规则下载完成，选用「规则」模式。在 `PROXY` 里选常用节点，再到「🕹️ 终极清单」确认未匹配流量的出口。想让两者同步，可以把「🕹️ 终极清单」改选「🚀 全球加速」。
4. 查看「🇺🇸 北美」「🇭🇰 香港」「🇯🇵 日本」有没有节点。地区筛选使用[节点名称](https://nsloon.app/docs/Node/nodefilter/)，支持中文、英文、旗帜及常见地区代码。若分组为空，核对订阅和 `[Remote Filter]`，或在服务组中改选可用出口。

如果只有 Clash YAML 且导入后没有节点，可以尝试 [Sub-Store 资源解析器](https://github.com/sub-store-org/Sub-Store/wiki/Loon-资源解析器说明)。第三方脚本可以读取订阅内容，模板默认关闭它。确认信任后，在本机副本中取消 `[General]` 下 `resource-parser` 的注释，再在对应订阅上启用解析器（`parser-enabled=true`）并更新。

## 选线和分流

| 入口 | 初始选择 |
| --- | --- |
| 🚀 全球加速 | `PROXY` 手选，可切换到 12 个地区组 |
| 🕹️ 终极清单 | 「♻️ 自动选择」。沿用原配置的手选行为，和 `PROXY` 分开记忆。需要定时测速时，用配置中的 `url-test` 示例替换同名组 |
| OpenAI | 北美，可手选其他地区或 `PROXY`。北美组也包含加拿大和墨西哥 |
| Apple、GitHub、Google、TikTok、Twitch 等 | 跟随全球加速。GitHub 关键词和 Twitch 域名各自交给同名组，可单独切换 |
| 哔哩哔哩、港台番剧、DMM | 分别为直连、香港、日本。港台番剧包括巴哈姆特和哔哩哔哩国际版 |

[Loon 匹配规则](https://nsloon.app/docs/Rule/)时，本地规则优先于插件和订阅，域名规则先于 IP 规则。`FINAL` 仅接收其余流量。远程清单先处理误拦截、广告和微信，再按服务分流，最后匹配公共代理名单和 ChinaMax。苹果、隐私和国内网站的域名表与主表配套使用，见 [Apple 规则说明](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/Apple/README.md)。

原来的 AI 规则为 Clash YAML，改用 [Loon AI 合集](https://github.com/fmz200/wool_scripts/blob/main/Loon/rule/AI.list)，另在本地补了 Cursor 等域名。两份清单的范围有差异。AI 合集排在 Google 前，命中的 Gemini 请求使用 OpenAI 组。可在请求记录里核对以下样例。

| 目标 | 预期策略 |
| --- | --- |
| `ad.12306.cn`、`wx.qq.com`、`www.baidu.com` | DIRECT |
| `chatgpt.com`、`claude.ai`、`gemini.google.com` | OpenAI |
| `github.com`、`www.youtube.com`、`www.twitch.tv` | 分别为 GitHub、Google、Twitch |
| `api.bilibili.com`、`www.bilibili.tv` | 分别为哔哩哔哩、港台番剧 |

## DNS 和插件

DNS 与[仓库共同设置](../README.md#共同设置)一致。Loon 的 `test-timeout` 单位为秒。若希望 DoH 失败时仍不使用普通 DNS，在 App 的 DNS 服务器页面关闭[查询回落](https://nsloon.app/docs/DNS/)。局域网、运营商登录和银行域名仍按 `[Host]` 显式使用系统 DNS。原配置中的 `17.0.0.0/8` 继续绕过隧道，这部分 IP 流量可能不会出现在 Apple 组里。

`[Plugin]` 里的 HTTPDNS 拦截、安全重定向、应用净化和 TikTok 地区重写默认停用。仅迁移有对应 Loon 版本的部分功能。启用前先核对[插件](https://nsloon.app/docs/Plugin/)的脚本、规则和解密范围。HTTPS 重写还需要在设备上配置 MitM。TikTok 地区插件只选一个，并在 TikTok 组手选对应地区节点。插件异常时先停用该插件，再核对基础分流。

在仓库根目录运行 `ruby scripts/check_configs.rb` 可离线检查公共设置以及节点、订阅是否留空。此检查不会下载远程资源。
