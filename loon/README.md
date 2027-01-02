# Loon 自用配置

[loon.conf](loon.conf) 参考 [Quantumult X](../quantumultx/quantumult.conf) 的分流方式，共有 30 个策略组，其中 10 个按地区筛选节点。国内服务按规则直连，未匹配流量默认走代理。直连服务仍能看到运营商分配的公网地址。主配置启用了全部 11 个[预置插件](#预置插件)。导入前请检查第三方脚本和地区重写范围。

## 首次使用

1. 将 [loon.conf](loon.conf) 保存到 iPhone 的「文件」，在 Loon 中导入并选用。更新已有配置时，关闭「全覆盖」以保留节点和 MitM。请使用 [Loon 3.5.4](https://t.me/LoonNews/2084) 或更高版本，以支持同一域名指定多个 DNS。确认「境外 DNS」插件已下载并启用。
2. 在「配置」里确认本地节点或[节点订阅](https://nsloon.app/docs/Node/subscription/)。如果代理服务器地址是域名，先检查下文的[节点解析](#节点解析)。请勿提交带私人订阅、节点或证书的副本。
3. **开启 DoH 参与分流，关闭「DNS 服务器」页的查询回落**。这两项需要在 App 里确认。未开启分流时，DoH 可能直连。关闭回落后，加密 DNS 失败可能导致解析失败。[Loon 3.2.8 更新说明](https://t.me/s/LoonNews?before=1661) · [查询回落](https://nsloon.app/docs/DNS/)
4. 选择「规则」模式，推荐搭配 [TUN Only](https://nsloon.app/docs/Scheme/)。确认「⚡ DNS」选中「♻️ 自动测速」，或手选一个支持 UDP 的可用节点。在「🇸🇬 新加坡」里选一个可用节点，确认「全局代理」和「🤖 AI」都选中了该地区组。如果保留了之前的选择，手动切换一次即可。
5. 在「🕹️ 终极清单」中选择未匹配流量的出口。默认使用「♻️ 自动测速」，也可切换到「全局代理」。地区筛选使用[节点名称](https://nsloon.app/docs/Node/nodefilter/)，支持中文、英文、旗帜及常见地区代码。若新加坡组为空，核对订阅和 `[Remote Filter]`，或分别为「全局代理」和「🤖 AI」改选可用出口。

如果只有 Clash YAML 且导入后没有节点，可以尝试 [Sub-Store 资源解析器](https://github.com/sub-store-org/Sub-Store/wiki/Loon-资源解析器说明)。第三方脚本可以读取订阅内容，模板默认关闭它。确认信任后，在本机副本中取消 `[General]` 下 `resource-parser` 的注释，再在对应订阅上启用解析器（`parser-enabled=true`）并更新。

## DNS 分流

Loon 在本机解析域名时，先看 [Host 映射](https://nsloon.app/docs/DNS/hostmap/)。同一组上游在缓存未命中时[并发查询](https://nsloon.app/docs/DNS/)，使用最先返回的有效结果。每个参与查询的服务商都可能看到域名。网站和 App 的连接仍按分流规则选出口。

| 查询对象 | 解析服务 | 查询出口 |
| --- | --- | --- |
| 普通域名，含未收录的境外域名、ENET 订阅下载主机 | [阿里 DoH](https://alidns.com/) 和 [DNSPod DoH](https://cloud.tencent.com/document/product/302/110786)，HTTPS 443 | DIRECT |
| [Wi-Fi 认证检测](../README.md#wi-fi-认证检测) | 本地 `[Host]` 指定阿里和 DNSPod 双 DoH，`real-ip` 保留真实地址 | DIRECT |
| [境外 DNS 插件](plugins/DNS.plugin)命中的域名 | [Google DoH](https://developers.google.com/speed/public-dns/docs/doh/)（TCP 443）、[AdGuard DoQ](https://adguard-dns.io/en/public-dns.html)（UDP 853）、[Cloudflare DoH3](https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/)（UDP 443） | ⚡ DNS |
| 使用模板示例的节点服务器域名 | 阿里 DoH 两个 IP 端点 | DIRECT |
| 局域网名称，如 `*.local`、`*.lan`、`*.home.arpa` | 系统 DNS | 本地网络 |

认证检测只调整解析，连接仍按原规则分流。请在插件启用时核对本地主机名映射与插件中父域通配映射的实际优先级。认证前网络若尚未开放公共 DoH，仍可能无法打开登录页。

### 选择 DNS 出口

阿里 DoH 的初始地址固定为 `223.5.5.5` 和 `223.6.6.6`。`doh.pub` 本身通过阿里 DoH 解析，避免写死腾讯服务地址。首次解析时，阿里不可用可能同时影响 DNSPod。主配置为国内 DoH 域名和阿里两个 IP 设置直连规则。境外三路的初始地址也在 `[Host]` 固定，避免用待连接的解析服务查询它自身。

「⚡ DNS」位于「♻️ 自动测速」正上方，默认复用该组。也可以单独手选节点，不影响「全局代理」和应用组。网页测速无法确认 DNS 延迟和 UDP 可用性。三路共用一个节点，它故障时三路可能同时失败。DoQ 和 DoH3 均需支持 UDP 并允许 QUIC，检查所选节点及订阅的 `block-quic`。在设备上分别确认各协议出口。

### 节点解析

公共模板的 `[Remote Proxy]` 留空。注释示例包含 `server-dns="https://223.5.5.5/dns-query,https://223.6.6.6/dns-query"` 和 `block-quic=false`。导入主配置不会把这些设置自动写进已有订阅。节点地址为域名时，可在设备的订阅设置中单独指定上面的节点 DNS。这样建立代理前就能解析节点地址。若未设置且没有其他覆盖，节点使用默认双 DoH。

`server-dns` 只解析节点服务器名。订阅下发的 `[Host]` 优先于主配置中的映射，映射又优先于节点 DNS。若节点地址匹配了境外映射，仍要检查启动时是否依赖代理。排查时可在「⚡ DNS」手选使用固定 IP 的可用节点。[节点 DNS 和映射优先级](https://nsloon.app/docs/Node/subscription/)

ENET 订阅主机沿用默认解析，进入 Loon 分流的连接按精确 `DOMAIN` 规则直连。同一主机的其他连接也会直连。服务商更换下载主机后，同步更新 `[Rule]` 和离线检查里的 `LOON_ENET_SUB`。勿提交包含真实订阅、节点或凭据的配置。

### 更新境外 DNS 插件

[生成器](../scripts/generate_loon_dns.py)从 [loon.conf](loon.conf) 读取 19 份已启用的境外远程规则及本地明确交给代理组的域名。排除远程拦截、直连、国内哔哩哔哩规则以及 DNS 端点。Loon 插件输出只有 `[Host]`，无需脚本或证书。原始清单链接保存在[插件](plugins/DNS.plugin)头部，来源包括 [fmz200](https://github.com/fmz200/wool_scripts)、[blackmatrix7](https://github.com/blackmatrix7/ios_rule_script)、[ddgksf2013](https://github.com/ddgksf2013/Filter) 和 [ConnersHua](https://github.com/ConnersHua/RuleGo)。

- 精确域名只匹配自身。后缀生成根域名和通配子域名，合并被父后缀覆盖的条目。品牌顶级域 `.youtube` 只生成 `*.youtube`。Apple 域名来自配套的 `Apple_Domain.list`。
- 生成器过滤与四个 Wi-Fi 检测主机同名的条目，以及 `msftconnecttest.com`、`msftncsi.com` 两个根域及其所有子域的条目。保留 `*.apple.com`、`*.gstatic.com`、`*.android.com` 等父域通配映射，其他主机继续使用境外 DNS。
- 生成器跳过指向「🛑 WebRTC」的 `stun.l.google.com` 精确连接规则，保留来自 Google 清单的 `*.google.com` 映射，该主机仍可命中境外 DNS。核对插件时请分别检查域名解析和连接规则。
- 忽略关键词、应用标识、IP、ASN 和组合条件。这些规则仍参与业务分流。境外清单优先于末尾的国内清单，包含部分 `.cn` 域名。插件未命中或未加载时，普通查询会交给国内双 DoH。切换业务策略组不会重新生成映射。
- [GitHub Actions](../.github/workflows/update-loon-dns.yml) 在 `master` 每天按北京时间 04:17 计划运行，也可手动触发。同一次生成还更新 [Mihomo 域名集](../rules/foreign-dns.yaml)、Quantumult X 和 Shadowrocket 主配置中的[境外 DNS 映射](../README.md#同步境外-dns)。通过离线检查和测试后只提交这四个目标文件中的变化。Loon 仍需成功更新插件，业务清单与插件可能短暂不同步。

在仓库根目录手动刷新时，第一条命令会联网获取公开规则。

```sh
uv run --locked scripts/generate_loon_dns.py
uv run --locked --offline scripts/check_configs.py
uv run --locked --offline python -m unittest discover -s scripts/tests
```

只需将已校验的本地插件同步到其他客户端时，运行 `uv run --locked --offline scripts/generate_loon_dns.py --from-plugin`。该命令不会修改 Loon 配置或刷新插件。

下载失败、格式异常、映射与受保护域名冲突、映射数超出 5,000 至 15,000 或比上版减少超过 10% 时保留旧文件。检查报错来源、清单变更和域名覆盖后重新生成。若主动调整规则源数量，也要更新检查和测试中的来源预期。

## 隐私设置

| 保护范围 | 配置行为和限制 |
| --- | --- |
| DNS | 接管进入 Loon 的 UDP 53，拒绝 TCP 53。853 端口只为指定的 AdGuard 域名和两个 IPv4 地址放行 UDP/QUIC，其他 853 连接仍拒绝。另拦截几个常用 HTTPDNS 域名。应用自带的 HTTPS 解析或自定义端口仍可能绕过这些限制。[通用配置](https://nsloon.app/docs/General/) |
| 本地解析 | 仅局域网名称显式使用系统 DNS。运营商登录和银行域名仍使用真实 IP 并直连，解析沿用国内双 DoH。若某个登录服务依赖运营商 DNS，可能无法登录。 |
| 代理解析 | IP 规则使用 [no-resolve](https://nsloon.app/docs/Rule/ip_rule/)，避免为匹配网段额外解析域名。代理节点代为解析目标域名时，其上游 DNS 由服务商决定。应用自带 DNS 和订阅下发的映射也可能改变实际结果。 |
| WebRTC | `disable-stun = false` 关闭全局 STUN 拦截。`[Rule]` 将精确主机 `stun.l.google.com` 交给「🛑 WebRTC」。另用三条 [AND 规则](https://nsloon.app/docs/Rule/logic_rule/)匹配目的端口 3478、5349、19302 且[协议](https://nsloon.app/docs/Rule/protocol_rule/)为 UDP、STUN 或 QUIC 的连接，交给同一组。节点不支持 UDP 时仍拒绝转发。通话和 P2P 可能受影响，其他地址或端口的 STUN 仍可能暴露公网地址。[WebRTC 地址处理标准](https://www.rfc-editor.org/rfc/rfc8828.html#section-3) |
| 局域网发现 | [`bypass-tun`](https://nsloon.app/docs/General/) 仅列出 SSDP 组播地址 `239.255.255.250/32` 和 IPv4 有限广播地址 `255.255.255.255/32`。发往这两个地址的流量由系统处理，适用于所有 App 和端口。私网单播仍按规则直连。 |
| 隧道和 IPv6 | `17.0.0.0/8` 交给 Apple 组。`ipv6-vif = always` 配合 `ip-mode = v4-only`，让进入隧道的 IPv6 连接被拒绝。系统未交给隧道的流量和 VPN 断开期间的流量不受文件保护。[Apple 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic) |

## 选线和分流

| 入口 | 初始选择 |
| --- | --- |
| 全局代理 | 🇸🇬 新加坡。可在 10 个地区组之间切换，选「♻️ 自动测速」或从全部节点中手选 |
| 🤖 AI | 🇸🇬 新加坡。可独立切换到北美、日本、韩国、台湾，或跟随「全局代理」 |
| Apple、GitHub、Google、TikTok、Twitch、X 等 | 默认跟随「全局代理」，各组均可单独切换 |
| 哔哩哔哩、港台番剧、DMM | 分别为直连、香港、日本。港台番剧包括巴哈姆特和哔哩哔哩国际版 |
| 🛑 WebRTC | `REJECT`。需要通话时可选「全局代理」或 `DIRECT`，直连可能暴露本机公网地址 |
| ⚡ DNS | ♻️ 自动测速，也可手选一个节点。控制命中境外解析服务域名或 IP 规则的流量 |
| ♻️ 自动测速 | 通过 [url-test](https://nsloon.app/docs/Policy/policygroup/) 每 30 分钟测试全部节点，选择延迟最低的节点，切换容差为 0 毫秒 |
| 🕹️ 终极清单 | 未匹配流量默认走「♻️ 自动测速」，也可手动切换到「全局代理」 |

「全局代理」是规则模式下的策略组名，选它不会改变 App 的运行模式。策略组列表末尾依次为「🛑 WebRTC」、「⚡ DNS」、「♻️ 自动测速」和「🕹️ 终极清单」。测速会通过各节点向 `https://www.gstatic.com/generate_204` 发起请求。延迟接近时，自动选中的节点可能频繁变化。

「🌐 其他地区」合并了原南美、澳大利亚和亚洲其他三组，按名称筛选阿根廷、巴西、澳大利亚、新西兰、印度和孟加拉国的节点。其余未匹配地区的节点仍可从「全局代理」的全部节点中选择。

「⚡ DNS」使用内置图标 `bolt.fill`。「全局代理」和「🌐 其他地区」的 `img-url` 分别使用内置图标名 `externaldrive.connected.to.line.below.fill` 和 `globe.asia.australia.fill`。「🛑 WebRTC」未指定图标，其余策略组使用远程 PNG 图标。X 组使用 [X 标志](https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/X.png)，「💻 国外社交」保留蓝鸟图标。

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

验证局域网发现时，将 iPhone 和电脑连入同一局域网，确认微信有本地网络权限。保持 Loon 开启，尝试将聊天记录导入电脑，分别确认能发现设备、建立连接并完成传输。绕过 TUN 的流量通常不会出现在 Loon 请求记录里，需以实际操作结果为准。

分别在 Wi-Fi、蜂窝网络以及切换网络后复查。以下外部测试会向测试方暴露连接地址和测试结果，不要公开含真实 IP 或订阅的截图。

1. 分别检查 DNS 与连接策略。缓存未命中时，核对 `www.baidu.com` 是否走直连双 DoH，`api.x.com` 和 `pbs.twimg.com` 是否命中境外 DNS，网站连接是否分别走 DIRECT 和 X。DoH3 或 DoQ 连续超时时，在「⚡ DNS」手选支持 UDP 的节点复查。若所有节点都无法测速，先检查[节点解析](#节点解析)。更新订阅时分别核对订阅主机的默认 DNS 和直连规则。只有策略模拟结果时，无法确定实际请求经过的出口。
2. 在需认证的 Wi-Fi 上检查登录页。对比 `connectivitycheck.gstatic.com` 和 `www.gstatic.com` 的实际查询，前者应使用直连双 DoH，后者应走境外 DNS。
3. 对照 [STUN 验证示例](../README.md#五份配置的-stun-规则)。默认情况下，`stun.l.google.com` 的 TCP 443 和 `stun1.l.google.com` 的 UDP 19302 应命中「🛑 WebRTC」并被拒绝。后者的普通 TCP 19302 和 UDP 443 应继续分流。切换组后复查实际出口及语音、视频通话。
4. 用 [BrowserLeaks](https://browserleaks.com/ip) 对比网页出口、WebRTC 公网候选地址和 IPv6。若出现本机运营商分配的公网 IPv4 或 IPv6，暂停敏感访问。仅出现私网地址或没有候选地址都不足以证明其他流量安全。
5. 用 [DNS Leak Test](https://www.dnsleaktest.com/) 的扩展测试查看[递归解析器](https://www.dnsleaktest.com/what-is-the-difference.html)。未匹配插件的测试域名会使用国内双 DoH。若结果异常，检查插件更新、查询回落、浏览器安全 DNS、订阅映射和应用内置 DNS。解析器的地区、数量或 IP 与代理不同，单凭这一点无法判断泄漏，也无法证明查询是否走了代理。

## 预置插件

[境外 DNS 插件](#更新境外-dns-插件)和下表中的 10 个插件均设为 `pin=false,enabled=true`，默认启用并允许更新。更新频率由客户端管理。[Loon 插件配置示例](https://nsloon.app/docs/Loon/config-example/)

先点「查看内容」核对插件来源和功能。已有的插件无需重复导入。缺少某个插件时，可点对应的「导入 Loon」单独补充。如果没有跳转，复制「查看内容」的链接，粘贴到 Loon 的插件添加页面。[官方导入格式](https://nsloon.app/docs/Scheme/)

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

哔哩哔哩、YouTube、知乎和 Spotify 插件会引用第三方脚本。使用 HTTPS 重写前，核对插件声明的解密域名和[隐私风险](https://nsloon.app/privacy/)。

**TikTok 地区重写可能冲突。** 美国、台湾、日本、韩国四个插件均已启用，使用同一个 `TikTok` 策略组。重写生效时，四个插件会把同一地区参数改写为不同值。选择节点不会自动切换地区插件。若需固定地区，只保留对应的地区插件启用，并在策略组中选择该地区的节点。

### 插件提示「无此文件或目录」

- **导入后多条插件报错**。先在插件列表中挑一个需要使用的插件，单独更新并查看下载结果。无需重新导入整份配置。
- **单个插件仍报错**。在同一台手机的 Safari 中打开对应原始文件。若能看到插件文本，检查 Loon 中该插件的下载或更新结果，必要时备份自定义参数后单独重新导入。
- **远程规则也无法更新**。插件和规则都托管在 `raw.githubusercontent.com`。先检查手机能否访问该域名，并确认 GitHub 策略组所选节点可用。不要为此关闭证书校验。

## 离线检查

首次使用时按[修改与验证](../README.md#修改与验证)运行 `uv sync --locked`，然后在仓库根目录运行 `uv run --locked --offline scripts/check_configs.py`。脚本检查以下内容，不会下载远程资源、读取 App 设置或验证实际出口。

- 「全局代理」和「🤖 AI」的首选项、10 个地区组和「🌐 其他地区」的筛选范围。
- 局域网发现只绕过上述两个单独地址，不额外设置 `include-tun` 或 `skip-proxy`。
- 策略组选项及排列顺序、全部节点入口、自动测速参数、X 与全局代理分流、终极清单的默认出口。
- 「⚡ DNS」的顺序和选项、默认双 DoH 与境外三路解析、插件来源及域名覆盖、ENET 订阅主机沿用默认 DNS 并精确直连、Wi-Fi 认证域名的解析和真实 IP 例外、「🛑 WebRTC」选项与主机及端口规则、DNS 拦截顺序、UDP 回落及 IP 规则。
- 本地节点和订阅是否留空、11 个插件是否齐全且均为 `pin=false,enabled=true`、TikTok 插件的策略。
