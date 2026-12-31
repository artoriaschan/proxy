# Clash 手机分流

[clash.yaml](clash.yaml) 是 [clash.md](https://clash.md/zh/) 的独立配置。它沿用 [Quantumult X 自用配置](../quantumultx/quantumult.conf) 的服务和地区分组，将 AI 服务统一放在「🤖 AI」。公共规则集沿用从 `custom-tools` 迁移到 `xzz-custom-tools-function` 的订阅模板。手机只需一份节点订阅。

## 在 iPhone 上使用

1. 将 [clash.yaml](clash.yaml) 存入「文件」。在 Clash 中打开「配置 → ＋ → 导入文件」选中它。有规则方案选项时使用原始配置。
2. 点配置右侧的 ⓘ，打开「代理集合 → 代理订阅 → 链接」，粘贴服务商提供的 Clash / Mihomo **节点订阅**并保存。上游 YAML 应直接含有 `proxies` 列表。避免填入只引用另一层 `proxy-providers` 的完整配置。别把填好链接的副本分享或提交到仓库。
3. 在「配置覆写 → 规则方案」确认选用了来自本文件的规则。点「检查配置」，选中该配置，在首页选「规则」模式并启动。首次使用需等节点和公共规则集下载完成。
4. 在「代理」中先检查「PROXY」是否有节点。需要使用 Snell 时，在「🐚 Snell」里选一条线路，再将「🚀 全球加速」指向「🐚 Snell」。**🤖 AI、港台番剧和 DMM 有独立的默认地区**，切换总出口不会一起改变它们。要让 AI 也走这条线路，在「🤖 AI」中选「🐚 Snell」。

[官方模板导入步骤](https://clash.md/zh/guide/config/best-practice) · [iPhone 规则方案与检查配置](https://clash.md/zh/guide/ios) · [Snell 版本说明](https://clash.md/zh/guide/config/outbound/snell)

### 选线和检查

`proxy-groups` 中的注释按「代理节点」「具体软件」「分类」划分。总出口和选线方式放在开头，12 个地区的节点筛选条件集中在末尾。

| 入口 | 行为 |
| --- | --- |
| 🚀 全球加速 | 默认使用 PROXY 手选节点。可选 Snell、自动测速或 12 个地区组。 |
| 🐚 Snell | 用 `exclude-type` 排除当前核心的其他协议，节点名不必含 Snell。只有 Trojan 时不会自动转换协议。 |
| 🤖 AI | 默认使用「🇺🇸 北美」，可改选新加坡、日本、韩国、台湾、Snell 或 PROXY。 |
| ♻️ 自动选择 | 使用 `url-test`，按需每 30 分钟测速，切换容差 50 毫秒。这个入口会在全部订阅协议中选线。 |
| 地区组 | 按名称筛选后手选。北美包含美国、加拿大和墨西哥，澳大利亚组也收新西兰。 |
| 🕹️ 终极清单 | 未命中的流量默认跟随全球加速，可单独改为自动选择、手选、Snell 或直连。 |

订阅、地区或 Snell 组没有可选节点时，空组会显示 REJECT 并拒绝流量。先检查订阅是否加载成功，再检查节点名称和协议。若北美组为空，到「🤖 AI」中手选可用的地区或节点组。Snell v5 使用 v4 兼容模式，服务端版本和参数必须匹配。核心以后新增协议时要复核排除列表。

## 本文件的分流顺序

规则由上而下，首次命中生效。用 Clash 的规则匹配测试或「连接」查看实际命中的策略组。下表列出默认行为，已保存的手选结果优先。

| 顺序 | 流量举例 | 策略 |
| --- | --- | --- |
| 1 | 局域网、私有域名、回环地址 | DIRECT |
| 2 | 命中公共 reject 清单的域名 | REJECT |
| 3 | Apple、iCloud | Apple，默认直连 |
| 4 | ChatGPT、Claude、Gemini、GitHub Copilot、Grok 等 AI 服务，以及 `skylineprivacy.ai` | 🤖 AI，默认北美 |
| 5 | YouTube、FCM 和其余 Google 服务 | Google，默认跟随全球加速 |
| 6 | GitHub、Discord、Instagram、Telegram 域名及网段、TikTok、Twitch、X、Spotify | 各自的服务组，Twitch 默认跟随国外视频，GeoSite 的 `twitter` 分类走 X |
| 7 | 哔哩哔哩、巴哈姆特和 BiliIntl、DMM | 分别默认直连、香港、日本 |
| 8 | 其他海外社交、Netflix 等海外视频 | 国外社交或国外视频，默认跟随全球加速 |
| 9 | 公共代理域名、公共直连域名、国内 IP | 依次走全球加速、直连、直连 |
| 10 | 其余目标 | 🕹️ 终极清单 |

### 规则更新和验证

[代理集合](https://clash.md/zh/guide/config/proxy-providers)使用 `./providers/clash.yaml` 缓存节点，[规则集](https://clash.md/zh/guide/config/rule-providers)分别使用 `./rules/clash/<规则集名称>.yaml`。路径由 App 在工作目录内管理，导入时只需配置文件。

代理订阅及 [Loyalsoldier](https://github.com/Loyalsoldier/clash-rules) 的 10 个网络规则集每天直连更新。域名集为 `private`、`reject`、`icloud`、`apple`、`google`、`proxy`、`direct`，IP 集为 `lancidr`、`cncidr`、`telegramcidr`。Mac 模板中的 `applications` 只含进程规则，在 iOS 核心中没有可用条目，已省略。应用分类使用 Clash 的 GeoSite 数据。IP 规则设置了 `no-resolve`，只匹配已有的目标 IP。

「🤖 AI」与内置懒人规则共用 GeoSite 的 `category-ai-!cn` 分类，覆盖范围随 Clash 的 GeoSite 数据更新。文件另用 `DOMAIN,skylineprivacy.ai,🤖 AI` 精确匹配该域名。这两条规则排在 Apple 之后、Google 和 GitHub 之前，因此同时命中 AI 和 Google 或 GitHub 的域名优先走「🤖 AI」。

分流顺序和策略组由本文件维护。DNS 与[仓库共同设置](../README.md#共同设置)一致，普通域名和节点域名使用阿里与 DNSPod 的 DoH。引导解析使用 IP 形式的 DoH。局域网名称和 7 条运营商登录、银行例外绕过 Fake IP，使用连接前取得的系统 DNS。系统 DNS 不可用时，这些域名可能解析失败，详见 [Clash DNS 说明](https://clash.md/zh/guide/config/dns)。此模板不含公司规则、桌面进程规则、STUN 拦截、重写或 HTTPS 解密。

更新后先看「规则集」中各集合的条目数，再用下表核对分流。若出现 AUTO 和 PROXY 而没有「🚀 全球加速」，检查是否选中了内置方案。

| 测试目标 | 应命中 |
| --- | --- |
| `192.168.1.1` | DIRECT |
| `chatgpt.com`、`api.anthropic.com`、`gemini.google.com`、`githubcopilot.com` | 🤖 AI |
| `skylineprivacy.ai` | 🤖 AI |
| `www.google.com`、`www.youtube.com` | Google |
| `github.com` | GitHub |
| `x.com` | X |
| `api.bilibili.com`、`www.bilibili.tv` | 分别为哔哩哔哩、📺 港台番剧 |
| `stun.l.google.com` 的 UDP 19302 | Google |

## Clash 内置「懒人规则」怎么分流

「默认规则」和「懒人规则」是两个独立方案。选择内置方案会使用它自己的策略组、规则和 DNS。懒人规则的「AI」默认跟随 PROXY。想让「🤖 AI」默认走北美，并保留地区组和 Snell 组，就选来自文件的方案。[官方导入说明](https://clash.md/zh/guide/install-links)

| 方案 | 策略组 | 主规则 | 区别 |
| --- | ---: | ---: | --- |
| 内置默认规则 | 2 | 6 | 只有 AUTO 和 PROXY，按私网、境外和国内分类 |
| 内置懒人规则 | 13 | 39 | 在基础规则中间插入 11 组服务分流，共 33 条服务规则 |
| 本文件 | 32 | 52 | 沿用 Quantumult X 的 30 个分组并将 AI 组改名为「🤖 AI」，补上 PROXY 和 Snell，使用 10 个公共规则集和 GeoSite 分类 |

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
