# Loon 自用配置

[loon.conf](loon.conf) 沿用 [Quantumult X](../quantumultx/quantumult.conf) 的 30 个策略组，另外显式定义了 `PROXY`。国内服务按规则直连，未匹配流量默认走代理。直连服务仍能看到运营商分配的公网地址。基础防护无需插件或解密证书。

## 首次使用

1. 将 [loon.conf](loon.conf) 保存到 iPhone 的「文件」，在 Loon 中导入并选用。UDP DNS 接管需要 Loon 3.2.5 (789) 或更高版本。
2. 在「配置」里添加本地节点或[节点订阅](https://nsloon.app/docs/Node/subscription/)。优先选服务商提供的 Loon 格式或通用节点 URI。请勿提交带私人订阅、节点或证书的副本。
3. **在 Loon 的「DNS 服务器」页关闭[查询回落](https://nsloon.app/docs/DNS/)**。否则加密 DNS 失败时，Loon 默认可改用普通 DNS。关闭后，如果 DoH 不可用，解析可能失败。
4. 等节点和远程规则下载完成，选择「规则」模式，推荐搭配 [TUN Only](https://nsloon.app/docs/Scheme/)。在 `PROXY` 里选常用节点，再到「🕹️ 终极清单」确认未匹配流量的出口。想让两者同步，可把「🕹️ 终极清单」改选「🚀 全球加速」。
5. 查看「🇺🇸 北美」「🇭🇰 香港」「🇯🇵 日本」有没有节点。地区筛选使用[节点名称](https://nsloon.app/docs/Node/nodefilter/)，支持中文、英文、旗帜及常见地区代码。若分组为空，核对订阅和 `[Remote Filter]`，或在服务组中改选可用出口。

如果只有 Clash YAML 且导入后没有节点，可以尝试 [Sub-Store 资源解析器](https://github.com/sub-store-org/Sub-Store/wiki/Loon-资源解析器说明)。第三方脚本可以读取订阅内容，模板默认关闭它。确认信任后，在本机副本中取消 `[General]` 下 `resource-parser` 的注释，再在对应订阅上启用解析器（`parser-enabled=true`）并更新。

## 隐私设置

| 保护范围 | 配置行为和限制 |
| --- | --- |
| DNS | 接管进入 Loon 的 UDP 53，拒绝 TCP 53、标准端口 853 的 DoT 和 DoQ，另拦截几个常用 HTTPDNS 域名。应用自带的 HTTPS 解析或自定义端口仍可能绕过这些限制。[通用配置](https://nsloon.app/docs/General/) |
| 本地解析 | 仅局域网名称显式使用系统 DNS。运营商登录和银行域名仍使用真实 IP 并直连，改用阿里 DoH。只保留一家解析服务，避免并发向两家发送查询。`[Host]` 为 DoH 主机配置初始地址。若某个登录服务依赖运营商 DNS，可能无法登录。 |
| 代理解析 | IP 规则使用 [no-resolve](https://nsloon.app/docs/Rule/ip_rule/)，避免为了匹配网段额外解析域名。DoH 加密传输，解析方仍能看到收到的查询。配置无法保证每个查询都从代理出口发出。[订阅内的 Host 映射](https://nsloon.app/docs/Node/subscription/)可能覆盖主配置。 |
| WebRTC | `disable-stun` 禁止 UDP STUN，首条[协议规则](https://nsloon.app/docs/Rule/protocol_rule/)拒绝可识别的 STUN。节点不支持 UDP 时拒绝转发。这些限制也会影响国内应用，可能导致实时通话或 P2P 连接失败。浏览器仍可能暴露其他网络接口的地址。[WebRTC 地址处理标准](https://www.rfc-editor.org/rfc/rfc8828.html#section-3) |
| 隧道和 IPv6 | 不显式绕过私网或 Apple 网段。私网按规则直连，`17.0.0.0/8` 交给 Apple 组。`ipv6-vif = always` 配合 `ip-mode = v4-only`，让进入隧道的 IPv6 连接被拒绝。系统未交给隧道的流量和 VPN 断开期间的流量不受文件保护。[Apple 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic) |

## 选线和分流

| 入口 | 初始选择 |
| --- | --- |
| 🚀 全球加速 | `PROXY` 手选，可切换到 12 个地区组 |
| 🕹️ 终极清单 | 「♻️ 自动选择」。沿用原配置的手选行为，和 `PROXY` 分开记忆。需要定时测速时，用配置中的 `url-test` 示例替换同名组 |
| 🤖 AI | 北美，可手选其他地区或 `PROXY`。北美组也包含加拿大和墨西哥 |
| Apple、GitHub、Google、TikTok、Twitch 等 | 跟随全球加速。GitHub 关键词和 Twitch 域名各自交给同名组，可单独切换 |
| 哔哩哔哩、港台番剧、DMM | 分别为直连、香港、日本。港台番剧包括巴哈姆特和哔哩哔哩国际版 |

[Loon 匹配规则](https://nsloon.app/docs/Rule/)时，本地规则优先于插件和订阅，域名规则先于 IP 规则。远程清单先拦截追踪和广告，接着匹配应用和公共代理名单，最后匹配微信、[国内域名](https://github.com/Loyalsoldier/surge-rules)和[国内 IPv4](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/ChinaIPs/README.md)。不再用 Unbreak 把部分 Google 及统计服务提前直连，也不再按 ChinaMax 的宽泛关键词判定直连。远程名单会变化，敏感服务应核对实际命中的策略。

原来的 AI 规则为 Clash YAML，改用 [Loon AI 合集](https://github.com/fmz200/wool_scripts/blob/main/Loon/rule/AI.list)，另在本地补了 Cursor 等域名。两份清单的范围有差异。AI 合集排在 Google 前，命中的 Gemini 请求使用 🤖 AI 组。可在请求记录里核对以下样例。

| 目标 | 预期策略 |
| --- | --- |
| `ad.12306.cn`、`wx.qq.com`、`www.baidu.com` | DIRECT |
| `chatgpt.com`、`claude.ai`、`gemini.google.com` | 🤖 AI |
| `github.com`、`www.youtube.com`、`www.twitch.tv` | 分别为 GitHub、Google、Twitch |
| `api.bilibili.com`、`www.bilibili.tv` | 分别为哔哩哔哩、港台番剧 |

## 在 iPhone 上验证

分别在 Wi-Fi、蜂窝网络以及切换网络后复查。以下外部测试会向测试方暴露连接地址和测试结果，不要公开含真实 IP 或订阅的截图。

1. 在 Loon 请求记录中确认上表的直连和代理样例。检查测试站本身也走代理，记录选中的出口。若测试站命中直连，先排查规则。
2. 用 [BrowserLeaks](https://browserleaks.com/ip) 对比网页出口、WebRTC 公网候选地址和 IPv6。若出现本机运营商分配的公网 IPv4 或 IPv6，暂停敏感访问。仅出现私网地址或没有候选地址都不足以证明其他流量安全。
3. 用 [DNS Leak Test](https://www.dnsleaktest.com/) 的扩展测试查看[递归解析器](https://www.dnsleaktest.com/what-is-the-difference.html)。若代理访问出现本地运营商的解析器，检查查询回落、浏览器安全 DNS、订阅映射和应用内置 DNS。解析器的地区、数量或 IP 与代理不同，单凭这一点无法判断泄漏，也无法证明查询是否走了代理。

## 可选插件

主配置的 `[Plugin]` 预置了以下 10 个插件，默认全部停用。DNS 接管、STUN 拦截、国内直连和 AI 分流均可独立工作。只使用这些功能时，无需启用插件、安装证书或开启 MitM。

先点「查看内容」核对来源和功能，确认信任后在 Loon 插件列表中按需启用。已有的插件无需重复导入。缺少某个插件时，可点对应的「导入 Loon」单独补充。如果没有跳转，复制「查看内容」的链接，粘贴到 Loon 的插件添加页面。[官方导入格式](https://nsloon.app/docs/Scheme/)

| 插件 | 原始文件 | 单独补充 |
| --- | --- | --- |
| 禁止 HTTPDNS | [查看内容](https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rewrite/Loon/BlockHTTPDNS/BlockHTTPDNS.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fblackmatrix7%2Fios_rule_script%2Fmaster%2Frewrite%2FLoon%2FBlockHTTPDNS%2FBlockHTTPDNS.plugin) |
| 安全重定向 | [查看内容](https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rewrite/Loon/SafeRedirect/SafeRedirect.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fblackmatrix7%2Fios_rule_script%2Fmaster%2Frewrite%2FLoon%2FSafeRedirect%2FSafeRedirect.plugin) |
| 哔哩哔哩净化 | [查看内容](https://raw.githubusercontent.com/app2smile/rules/master/plugin/bilibili.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fapp2smile%2Frules%2Fmaster%2Fplugin%2Fbilibili.plugin) |
| YouTube 推荐净化 | [查看内容](https://raw.githubusercontent.com/app2smile/rules/master/plugin/youtube.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fapp2smile%2Frules%2Fmaster%2Fplugin%2Fyoutube.plugin) |
| 知乎净化 | [查看内容](https://raw.githubusercontent.com/app2smile/rules/master/plugin/zhihu.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fapp2smile%2Frules%2Fmaster%2Fplugin%2Fzhihu.plugin) |
| Spotify | [查看内容](https://raw.githubusercontent.com/app2smile/rules/master/plugin/spotify.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2Fapp2smile%2Frules%2Fmaster%2Fplugin%2Fspotify.plugin) |
| TikTok 美国 | [查看内容](https://raw.githubusercontent.com/Semporia/TikTok-Unlock/master/Loon/TikTok-US.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2FSemporia%2FTikTok-Unlock%2Fmaster%2FLoon%2FTikTok-US.plugin) |
| TikTok 台湾 | [查看内容](https://raw.githubusercontent.com/Semporia/TikTok-Unlock/master/Loon/TikTok-TW.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2FSemporia%2FTikTok-Unlock%2Fmaster%2FLoon%2FTikTok-TW.plugin) |
| TikTok 日本 | [查看内容](https://raw.githubusercontent.com/Semporia/TikTok-Unlock/master/Loon/TikTok-JP.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2FSemporia%2FTikTok-Unlock%2Fmaster%2FLoon%2FTikTok-JP.plugin) |
| TikTok 韩国 | [查看内容](https://raw.githubusercontent.com/Semporia/TikTok-Unlock/master/Loon/TikTok-KR.plugin) | [导入 Loon](https://www.nsloon.com/openloon/import?plugin=https%3A%2F%2Fraw.githubusercontent.com%2FSemporia%2FTikTok-Unlock%2Fmaster%2FLoon%2FTikTok-KR.plugin) |

哔哩哔哩、YouTube、知乎和 Spotify 插件会引用第三方脚本。使用 HTTPS 重写前，核对插件声明的解密域名和[隐私风险](https://nsloon.app/privacy/)。TikTok 地区插件最多启用一个，预设策略为 `TikTok`，请在同名组中选择对应地区的节点。单独导入时也要将插件策略设为 `TikTok`。

### 插件提示「无此文件或目录」

- **导入后多条插件报错**。先在插件列表中挑一个需要使用的插件，单独更新并查看下载结果。无需为消除提示批量启用插件或重新导入整份配置。
- **单个插件仍报错**。在同一台手机的 Safari 中打开对应原始文件。若能看到插件文本，检查 Loon 中该插件的下载或更新结果，必要时备份自定义参数后单独重新导入。
- **远程规则也无法更新**。插件和规则都托管在 `raw.githubusercontent.com`。先检查手机能否访问该域名，并确认 GitHub 策略组所选节点可用。不要为此关闭证书校验。

## 离线检查

在仓库根目录运行 `ruby scripts/check_configs.rb` 可离线核对 DNS 例外、STUN 和端口拦截顺序、UDP 回落、IP 规则、兜底组、节点和订阅留空状态、预置插件清单及默认停用状态和 TikTok 插件策略。检查不下载远程资源，也无法读取 App 设置或验证设备出口。
