# Loon 自用配置

[loon.conf](loon.conf) 参考 [Quantumult X](../quantumultx/quantumult.conf) 的分流方式，共有 29 个策略组，其中 10 个按地区筛选节点。国内服务按规则直连，未匹配流量默认走代理。直连服务仍能看到运营商分配的公网地址。基础防护无需插件或解密证书。

## 首次使用

1. 将 [loon.conf](loon.conf) 保存到 iPhone 的「文件」，在 Loon 中导入并选用。更新已有配置时，关闭「全覆盖」以保留节点和 MitM。建议使用 Loon 3.5.2 (996) 或更高版本，以支持节点专用 DNS。
2. 在「配置」里确认本地节点或[节点订阅](https://nsloon.app/docs/Node/subscription/)。如果代理服务器地址是域名，先检查下文的[节点解析](#节点解析)。请勿提交带私人订阅、节点或证书的副本。
3. **开启 DoH 参与分流，关闭「DNS 服务器」页的查询回落**。这两项需要在 App 里确认。未开启分流时，DoH 可能直连。关闭回落后，加密 DNS 失败可能导致解析失败。[Loon 3.2.8 更新说明](https://t.me/s/LoonNews?before=1661) · [查询回落](https://nsloon.app/docs/DNS/)
4. 选择「规则」模式，推荐搭配 [TUN Only](https://nsloon.app/docs/Scheme/)。确认首个策略组「⚡ DNS」选中「♻️ 自动测速」，或手选一个支持 UDP 的可用节点。在「🇸🇬 新加坡」里选一个可用节点，确认「全局代理」和「🤖 AI」都选中了该地区组。如果保留了之前的选择，手动切换一次即可。
5. 在「🕹️ 终极清单」中选择未匹配流量的出口。默认使用「♻️ 自动测速」，也可切换到「全局代理」。地区筛选使用[节点名称](https://nsloon.app/docs/Node/nodefilter/)，支持中文、英文、旗帜及常见地区代码。若新加坡组为空，核对订阅和 `[Remote Filter]`，或分别为「全局代理」和「🤖 AI」改选可用出口。

如果只有 Clash YAML 且导入后没有节点，可以尝试 [Sub-Store 资源解析器](https://github.com/sub-store-org/Sub-Store/wiki/Loon-资源解析器说明)。第三方脚本可以读取订阅内容，模板默认关闭它。确认信任后，在本机副本中取消 `[General]` 下 `resource-parser` 的注释，再在对应订阅上启用解析器（`parser-enabled=true`）并更新。

## DNS 分流

Loon 本机解析普通域名时，国内外网站使用同一套加密 DNS。按 [Loon 查询逻辑](https://nsloon.app/docs/DNS/)，有效缓存命中时直接复用，否则并发查询可用的上游，采用最先返回的结果。网页连接仍按原规则分流。例如，百度的 DNS 请求可以经代理发出，网页连接仍可直连。

| 上游 | 协议和端口 | 用途 |
| --- | --- | --- |
| [Google Public DNS](https://developers.google.com/speed/public-dns/docs/doh/) | DoH，HTTPS 443 | 普通域名 |
| [AdGuard 非过滤版](https://adguard-dns.io/en/public-dns.html) | DoQ，UDP 853 | 普通域名 |
| [Cloudflare](https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/) | DoH3，UDP 443 | 普通域名 |
| 系统 DNS | 当前网络提供 | 局域网名称，如 `*.local`、`*.lan` 和 `*.home.arpa` |

### 选择 DNS 出口

「⚡ DNS」排在策略组首位，默认复用「♻️ 自动测速」，不会额外启动一轮节点测速。可从全部节点单独手选，不影响「全局代理」和应用组。自动测速衡量网页请求延迟，无法判断节点的 DNS 延迟和 UDP 可用性。DoQ、DoH3 需要节点支持 UDP 并允许对应端口的 QUIC 流量。

配置在 `[Host]` 中固定了解析服务的初始 IP，并为参与分流的请求指定了域名和 IP 规则。请在设备上核实各协议的实际出口。三路共用同一节点，单个上游偶尔慢时，并发可以减少等待。节点本身故障时，三路都可能失败。一次查询可能被三家服务商看到。国内站点也可能拿到较远的 CDN 地址，影响访问速度。

### 节点解析

模板没有为 ENET 节点指定专用 DNS。若订阅或设备没有其他映射，节点域名沿用默认解析。首次启动或缓存过期时，如果「⚡ DNS」选中的节点自身需要先通过这个组解析，就可能出现循环依赖。此时即使三家上游都正常，节点测速也可能一起失败。

ENET 订阅主机使用默认 DNS。进入 Loon 分流的下载请求按精确的 `DOMAIN` 规则直连，同一主机的其他连接也会直连。直连只决定连接出口。若订阅主机需要由 Loon 解析，且「⚡ DNS」没有可用出口，下载仍可能失败。模板不包含订阅链接，需在 App 中保留或添加订阅。

排查时可在「⚡ DNS」手选使用固定 IP 的可用节点，或在本机为节点配置独立、可直连的 `server-dns`。该选项仅用于节点服务器名。订阅下发的 `[Host]` 优先于主配置的 `[Host]`，两者都优先于 `server-dns`。[节点 DNS 和映射优先级](https://nsloon.app/docs/Node/subscription/)

服务商更换订阅主机后，同步更新 `[Rule]` 的精确直连规则和离线检查里的 `LOON_ENET_SUB`。保留原订阅时要单独检查本机已有的 DNS 设置。

## 隐私设置

| 保护范围 | 配置行为和限制 |
| --- | --- |
| DNS | 接管进入 Loon 的 UDP 53，拒绝 TCP 53。853 端口只为指定的 AdGuard 域名和两个 IPv4 地址放行 UDP/QUIC，其他 853 连接仍拒绝。另拦截几个常用 HTTPDNS 域名。应用自带的 HTTPS 解析或自定义端口仍可能绕过这些限制。[通用配置](https://nsloon.app/docs/General/) |
| 本地解析 | 仅局域网名称显式使用系统 DNS。运营商登录和银行域名仍使用真实 IP 并直连，解析沿用三路加密 DNS。若某个登录服务依赖运营商 DNS，可能无法登录。 |
| 代理解析 | IP 规则使用 [no-resolve](https://nsloon.app/docs/Rule/ip_rule/)，避免为匹配网段额外解析域名。代理节点代为解析目标域名时，其上游 DNS 由服务商决定。应用自带 DNS 和订阅下发的映射也可能改变实际结果。 |
| WebRTC | `disable-stun` 禁止 UDP STUN，首条[协议规则](https://nsloon.app/docs/Rule/protocol_rule/)拒绝可识别的 STUN。节点不支持 UDP 时拒绝转发。这些限制也会影响国内应用，可能导致实时通话或 P2P 连接失败。浏览器仍可能暴露其他网络接口的地址。[WebRTC 地址处理标准](https://www.rfc-editor.org/rfc/rfc8828.html#section-3) |
| 隧道和 IPv6 | 不显式绕过私网或 Apple 网段。私网按规则直连，`17.0.0.0/8` 交给 Apple 组。`ipv6-vif = always` 配合 `ip-mode = v4-only`，让进入隧道的 IPv6 连接被拒绝。系统未交给隧道的流量和 VPN 断开期间的流量不受文件保护。[Apple 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic) |

## 选线和分流

| 入口 | 初始选择 |
| --- | --- |
| ⚡ DNS | ♻️ 自动测速，也可手选一个节点。控制命中解析服务域名或 IP 规则的流量 |
| 全局代理 | 🇸🇬 新加坡。可在 10 个地区组之间切换，选「♻️ 自动测速」或从全部节点中手选 |
| 🤖 AI | 🇸🇬 新加坡。可独立切换到北美、日本、韩国、台湾，或跟随「全局代理」 |
| Apple、GitHub、Google、TikTok、Twitch、X 等 | 默认跟随「全局代理」，各组均可单独切换 |
| 哔哩哔哩、港台番剧、DMM | 分别为直连、香港、日本。港台番剧包括巴哈姆特和哔哩哔哩国际版 |
| ♻️ 自动测速 | 通过 [url-test](https://nsloon.app/docs/Policy/policygroup/) 每 30 分钟测试全部节点，选择延迟最低的节点，切换容差为 0 毫秒 |
| 🕹️ 终极清单 | 未匹配流量默认走「♻️ 自动测速」，也可手动切换到「全局代理」 |

「全局代理」是规则模式下的策略组名，选它不会改变 App 的运行模式。策略组列表末尾依次为「♻️ 自动测速」和「🕹️ 终极清单」。测速会通过各节点向 `https://www.gstatic.com/generate_204` 发起请求。延迟接近时，自动选中的节点可能频繁变化。

「🌐 其他地区」合并了原南美、澳大利亚和亚洲其他三组，按名称筛选阿根廷、巴西、澳大利亚、新西兰、印度和孟加拉国的节点。其余未匹配地区的节点仍可从「全局代理」的全部节点中选择。

「⚡ DNS」使用内置图标 `bolt.fill`。「全局代理」和「🌐 其他地区」的 `img-url` 分别使用内置图标名 `externaldrive.connected.to.line.below.fill` 和 `globe.asia.australia.fill`。其余策略组使用远程 PNG 图标。X 组使用 [X 标志](https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/X.png)，「💻 国外社交」保留蓝鸟图标。

[Loon 匹配规则](https://nsloon.app/docs/Rule/)时，本地规则优先于插件和订阅，域名规则先于 IP 规则。远程清单先拦截追踪和广告，接着匹配应用和公共代理名单，最后匹配微信、[国内域名](https://github.com/Loyalsoldier/surge-rules)和[国内 IPv4](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Loon/ChinaIPs/README.md)。不再用 Unbreak 把部分 Google 及统计服务提前直连，也不再按 ChinaMax 的宽泛关键词判定直连。远程名单会变化，敏感服务应核对实际命中的策略。

原来的 AI 规则为 Clash YAML，改用 [Loon AI 合集](https://github.com/fmz200/wool_scripts/blob/main/Loon/rule/AI.list)，另在本地补了 Cursor 等域名。两份清单的范围有差异。AI 合集排在 Google 前，命中的 Gemini 请求使用 🤖 AI 组。可在请求记录里核对以下样例。

| 目标 | 预期策略 |
| --- | --- |
| `ad.12306.cn`、`wx.qq.com`、`www.baidu.com` | DIRECT |
| `chatgpt.com`、`claude.ai`、`gemini.google.com` | 🤖 AI |
| `x.com`、`twitter.com` | X |
| `github.com`、`www.youtube.com`、`www.twitch.tv` | 分别为 GitHub、Google、Twitch |
| `api.bilibili.com`、`www.bilibili.tv` | 分别为哔哩哔哩、港台番剧 |

## 在 iPhone 上验证

分别在 Wi-Fi、蜂窝网络以及切换网络后复查。以下外部测试会向测试方暴露连接地址和测试结果，不要公开含真实 IP 或订阅的截图。

1. 分别检查 DNS 与连接策略。核对普通域名在未命中缓存时的解析时间、响应服务和出口，再对比上表的网站连接策略。DoH3 或 DoQ 连续超时时，在「⚡ DNS」手选支持 UDP 的节点复查。若所有节点都无法测速，先检查[节点解析](#节点解析)。更新订阅时分别核对订阅主机的默认 DNS 和直连规则。只有策略模拟结果时，无法确定实际请求经过的出口。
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

首次使用时按[修改与验证](../README.md#修改与验证)运行 `uv sync --locked`，然后在仓库根目录运行 `uv run --locked --offline scripts/check_configs.py`。脚本检查以下内容，不会下载远程资源、读取 App 设置或验证实际出口。

- 「全局代理」和「🤖 AI」的首选项、10 个地区组和「🌐 其他地区」的筛选范围。
- 策略组选项及排列顺序、全部节点入口、自动测速参数、X 与全局代理分流、终极清单的默认出口。
- 「⚡ DNS」的顺序和选项、三种加密 DNS 的地址与规则、ENET 订阅主机沿用默认 DNS 并精确直连、STUN 和端口拦截顺序、UDP 回落及 IP 规则。
- 本地节点和订阅是否留空、预置插件是否齐全并默认停用、TikTok 插件的策略。
