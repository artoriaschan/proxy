# Clash 手机分流

[clash.yaml](clash.yaml) 是 [clash.md](https://clash.md/zh/) 的独立配置。默认选线和本地分流参考 [Loon 配置](../loon/loon.conf)，保留单订阅、Snell 和 Clash 的 GeoSite 服务分类。

## 在 iPhone 上使用

1. 将 [clash.yaml](clash.yaml) 存入「文件」。在 Clash 中打开「配置 → ＋ → 导入文件」选中它。有规则方案选项时使用原始配置。
2. 点配置右侧的 ⓘ，打开「代理集合 → 代理订阅 → 链接」，粘贴服务商提供的 Clash / Mihomo **节点订阅**并保存。上游 YAML 应直接含有 `proxies` 列表。避免填入只引用另一层 `proxy-providers` 的完整配置。别把填好链接的副本分享或提交到仓库。
3. 在「配置覆写 → 规则方案」确认选用了来自本文件的规则。点「检查配置」，选中该配置，在首页选「规则」模式并启动。首次使用需等节点和公共规则集下载完成。
4. 检查「PROXY」和「🇸🇬 新加坡」是否有节点。「全局代理」和「🤖 AI」应分别选中新加坡。若之前保存过其他选择，需手动切换。要让两组共用 Snell，在「🐚 Snell」中选一条线路，将「全局代理」指向「🐚 Snell」，再让「🤖 AI」跟随「全局代理」。
5. 在「更多 → 客户端设置 → [UDP 兜底](https://clash.md/zh/guide/udp-fallback)」选择「拒绝所有走不了代理的 UDP」。此设置影响所有配置。节点不支持 UDP 时，通话或游戏可能无法连接。

[官方模板导入步骤](https://clash.md/zh/guide/config/best-practice) · [iPhone 规则方案与检查配置](https://clash.md/zh/guide/ios) · [Snell 版本说明](https://clash.md/zh/guide/config/outbound/snell)

### 选线和检查

| 入口 | 首次导入的行为 |
| --- | --- |
| 全局代理、🤖 AI | 两组分别首选「🇸🇬 新加坡」。切换全局代理时，AI、港台番剧和 DMM 各自保留已选地区。 |
| PROXY、🐚 Snell | PROXY 可手选所有订阅节点。地区、测速和手选组都排除直连、拒绝及内部 DNS 等内置出口。Snell 用 `exclude-type` 排除已知的其他协议，节点名不必含 Snell。 |
| 10 个地区组 | 按节点名称筛选后手选。北美含美国、加拿大、墨西哥。「🌐 其他地区」含印度、孟加拉国、澳大利亚、新西兰、阿根廷、巴西。 |
| 🛑 WebRTC | 默认 `REJECT`。需要通话时可选「全局代理」或 `DIRECT`，直连可能暴露本机公网地址。 |
| ⚡ DNS | 境外 DNS 默认使用「♻️ 自动测速」。需要固定支持 UDP 的节点时，可单独选择 PROXY 或 Snell。 |
| ♻️ 自动测速 | 在全部订阅节点中按需每 30 分钟测速，超时 3 秒，切换容差 0 毫秒。网页测速不能确认节点支持 UDP。 |
| 🕹️ 终极清单 | 未匹配流量默认走「♻️ 自动测速」，可手动跟随全局代理、手选节点、用 Snell 或改为直连。 |

没有可选节点的组会拒绝连接。若新加坡组为空，先确认订阅已加载，再检查节点名称，或分别给「全局代理」和「🤖 AI」改选可用出口。Snell v5 使用 v4 兼容模式，服务端版本和参数必须匹配。核心新增协议时需复核 Snell 排除列表。

## DNS 和网络防护

- 普通域名和节点地址默认直连阿里与 DNSPod 的 DoH。只有局域网名称使用系统 DNS。运营商登录和银行例外跳过 Fake IP，继续用直连双 DoH。ENET 订阅主机精确直连。为避免冷启动循环，规则下载主机 `raw.githubusercontent.com` 也使用直连双 DoH 解析。
- [Wi-Fi 认证检测](../README.md#wi-fi-认证检测)域名跳过 Fake IP，`nameserver-policy` 在境外清单和 `+.gstatic.com` 之前指定直连双 DoH。检测连接沿用原有分流。若认证前无法访问公共 DoH，仍可能打不开登录页。
- 主配置固定境外解析服务的地址。命中[境外 DNS 清单](../rules/foreign-dns.yaml)的本机查询通过「⚡ DNS」连接 Google DoH、AdGuard DoQ、Cloudflare DoH3。后两路需要支持 UDP 和 QUIC。节点名使用独立直连解析，避免循环依赖。[Clash DNS 配置](https://clash.md/zh/guide/config/dns) · [Mihomo 的 DNS 附加参数](https://wiki.metacubex.one/config/dns/#h3)
- 首次下载清单前，配置已内置 ChatGPT、Claude、GitHub、Google、X 等常用域名。远程清单无法加载且没有缓存时，其余域名沿用默认解析。DNS 策略仅作用于内核实际发起的查询，Fake IP 不代表已经发起上游查询。
- 进入规则的 UDP 53 交给内置 DNS，TCP 53 拒绝。853 只为指定 AdGuard DoQ 的 UDP 流量放行。另拦截 6 个常用 HTTPDNS 域名。隧道由 App 管理，系统预先接管的查询不经过这些规则。
- [9 条 STUN 例外](../README.md#五份配置的-stun-规则)只让域名跳过 Fake IP 并正常解析。精确匹配 `stun.l.google.com` 的连接和发往 UDP 端口 3478、5349、19302 的流量交给「🛑 WebRTC」。其他主机的同端口 TCP 和普通 UDP 443 继续分流。通话和中继可能受影响，其他地址或端口的 STUN 仍可能暴露公网地址。

## 本文件的分流顺序

先匹配网络防护和本地例外，再匹配公共规则。首条匹配的规则优先。节点不支持 UDP 时，核心可能继续匹配后续规则，建议同时开启上面的 UDP 兜底。

| 顺序 | 流量举例 | 策略 |
| --- | --- | --- |
| 1 | STUN、DNS 端点、订阅、HTTPDNS、运营商与银行 | 按上面的网络防护和直连规则处理 |
| 2 | GitHub 关键词、Cursor 等补充 AI 域名、TikTok、局域网、`17.0.0.0/8` | 依次交给 GitHub、🤖 AI、TikTok、DIRECT、Apple |
| 3 | 私网与公共 reject 清单 | 私网直连，拒绝命中的广告域名 |
| 4 | `skylineprivacy.ai` 和 GeoSite 的 `category-ai-!cn` | 🤖 AI，默认新加坡 |
| 5 | Apple、iCloud、Google、YouTube、FCM、其他独立应用 | 各服务组默认跟随全局代理，YouTube 和 FCM 使用 Google 组 |
| 6 | 哔哩哔哩、巴哈姆特和 BiliIntl、DMM | 分别默认直连、香港、日本 |
| 7 | 其他海外社交、Netflix 等海外视频 | 国外社交或国外视频，默认跟随全局代理 |
| 8 | 公共代理域名、公共直连域名、国内 IP | 依次走全局代理、直连、直连 |
| 9 | 其余目标 | 🕹️ 终极清单，若该出口不支持 UDP 则拒绝未匹配的 UDP |

### 规则更新和验证

[节点订阅](https://clash.md/zh/guide/config/proxy-providers)缓存在 `./providers/clash.yaml`。[规则集](https://clash.md/zh/guide/config/rule-providers)使用 `./rules/clash/` 目录，境外 DNS 缓存为 `foreign-dns.yaml`。节点订阅、境外 DNS 和 [Loyalsoldier](https://github.com/Loyalsoldier/clash-rules) 的 10 个公共规则集每天直连更新。这 11 个规则集都可在客户端查看。应用分类由客户端的 GeoSite 数据提供。标注 `no-resolve` 的规则只匹配已有 IP。

导入后，先确认「规则集」有条目。无缓存时核对 `connectivitycheck.gstatic.com` 是否使用直连双 DoH、`www.gstatic.com` 是否仍用境外 DNS。在「连接」或匹配测试中核对下表，检查「⚡ DNS」所选节点能转发 UDP。若只看到 AUTO 和 PROXY，检查是否启用了内置方案。配置不含重写、HTTPS 解密或 Loon 插件。

| 测试目标 | 预期策略 |
| --- | --- |
| `192.168.1.1`、`router.home.arpa`、`ad.12306.cn` | DIRECT |
| `chatgpt.com`、`api.anthropic.com`、`gemini.google.com`、`cursor.com` | 🤖 AI |
| `github.com`、`githubcopilot.com` | GitHub，本地关键词先于 AI 分类 |
| `www.google.com`、`www.youtube.com` | Google |
| `17.1.2.3`、`x.com`、`www.twitch.tv` | 分别为 Apple、X、Twitch |
| `api.bilibili.com`、`www.bilibili.tv` | 分别为哔哩哔哩、📺 港台番剧 |
| `dns.weixin.qq.com` | REJECT |
| `stun.l.google.com` 的 TCP 443、`stun1.l.google.com` 的 UDP 3478、5349、19302 | 🛑 WebRTC，默认 REJECT |
| `stun1.l.google.com` 的 TCP 3478、5349、19302 或 UDP 443 | 不命中上述 WebRTC 规则，继续分流 |
| `94.140.14.140` 的 UDP 853、`8.8.8.8` 的 TCP 853 | 分别为 ⚡ DNS、REJECT |

## Clash 内置「懒人规则」怎么分流

「默认规则」和「懒人规则」是两个独立方案。选择内置方案会使用它自己的策略组、规则和 DNS。懒人规则的「AI」默认跟随 PROXY。想让「🤖 AI」默认走新加坡，并保留地区组和 Snell 组，就选来自文件的方案。[官方导入说明](https://clash.md/zh/guide/install-links)

| 方案 | 策略组 | 主规则 | 区别 |
| --- | ---: | ---: | --- |
| 内置默认规则 | 2 | 6 | 只有 AUTO 和 PROXY，按私网、境外和国内分类 |
| 内置懒人规则 | 13 | 39 | 在基础规则中间插入 11 组服务分流，共 33 条服务规则 |
| 本文件 | 32 | 112 | 采用 Loon 的主要默认选线与地区划分，保留 PROXY、Snell 和 GeoSite 分类 |

懒人规则先用私网 IP 和私有域名两条规则直连。然后按下表顺序匹配，除标注的 IP 外均为 GeoSite 分类。Netflix 和 Telegram 的 IP 规则使用 `no-resolve`。每个服务组都可选 PROXY、DIRECT 或具体节点。

| 顺序 | 组名 | 匹配范围 | 初始选择 |
| --- | --- | --- | --- |
| 1 | AI | `category-ai-!cn` | PROXY |
| 2 | YouTube | YouTube | PROXY |
| 3 | Netflix | Netflix 域名及 IP | PROXY |
| 4 | Telegram | Telegram 域名及 IP | PROXY |
| 5 | Streaming | Disney、HBO、Spotify、TikTok、Twitch、Prime Video、巴哈姆特、BiliIntl、DAZN、Hulu、ABEMA、BBC、DMM、Niconico、Viu、SoundCloud、Discovery+ | PROXY |
| 6 | Gaming | Epic Games、Origin、Sony、Nintendo、Steam | PROXY |
| 7 | GitHub | GitHub | PROXY |
| 8 | Apple | Apple | DIRECT |
| 9 | Microsoft | Microsoft | DIRECT |
| 10 | Bilibili | 哔哩哔哩 | DIRECT |
| 11 | Google FCM | Google 消息推送 | PROXY |

最后四条依次处理境外域名 `geolocation-!cn` 走 PROXY、国内域名 `cn` 直连、国内 IP 直连、其余走 PROXY。PROXY 默认选 AUTO，也可选 DIRECT 或具体节点。AUTO 每 300 秒用 gstatic 测延迟，候选范围是全部节点，没指定 Snell 优先级。内置方案没有独立广告拦截清单、地区组或外部规则集。

以上按 Clash 客户端公开源码 `58383bd` 核对，具体安装版本可能有差异。可查看[基础规则和选线](https://github.com/ProjectClash/Clash-Client/blob/58383bddf4ee3ff72976a70274bb4f575afe2423/apple/ClashClientKit/Sources/ClashClientKit/ConfigurationCreation.swift#L48-L68)及[懒人规则生成逻辑](https://github.com/ProjectClash/Clash-Client/blob/58383bddf4ee3ff72976a70274bb4f575afe2423/apple/ClashClientKit/Sources/ClashClientKit/ConfigurationCreation.swift#L2300-L2351)。
