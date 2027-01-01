# 自用代理配置

[Loon](loon/loon.conf)、Clash 手机、Quantumult X 和 Shadowrocket 共用 30 个策略组，名称、相对顺序、首次选线和主要应用分流以 Loon 为准。Clash 手机另有 PROXY 和 Snell，共 32 组。Quantumult X 和 Shadowrocket 另有「全部节点」，各 31 组。BoxProxy 保留自己的 51 个策略组、地区筛选、默认选项和应用分流，同步 DNS 和 STUN 设置。五份配置共用境外 DNS 域名来源，各自保留订阅方式、隧道和重写。

| 主配置 | 导入和特色功能 |
| --- | --- |
| [Loon](loon/loon.conf) | [导入和 DNS 设置](loon/README.md) · [11 个预置插件](loon/README.md#预置插件) |
| [Clash 手机](clash/clash.yaml) | [单订阅、Snell、GeoSite 和内置方案对照](clash/README.md) |
| [BoxProxy / Mihomo](BoxProxy/Mihomo.yaml) | [本地节点、地区故障转移和负载均衡](#boxproxy-的使用方式) · [日本网站](#boxproxy-的日本网站分流) |
| [Quantumult X](quantumultx/quantumult.conf) | [资源解析器、应用净化和地区重写](quantumultx/README.md) |
| [Shadowrocket](shadowrocket/shadowrocket.conf) | [静态广告过滤、BoxJS 和手工规则](shadowrocket/README.md) |

在客户端或本机副本中添加订阅，不要提交或分享带有私人链接、节点、缓存和证书的文件。Quantumult X 示例、原始参考模板和 [TikTok 专用配置](shadowrocket/tiktok.conf) 单独维护。

## 共同设置

### Loon、Clash 手机、Quantumult X 和 Shadowrocket 的选线

以下选线适用于这四份配置。规则模式下的「全局代理」是一个策略组，整机仍按规则分流。[BoxProxy 的默认出口和应用规则](#boxproxy-的使用方式)单独维护。

- 首次导入时，「全局代理」和「🤖 AI」分别选择「🇸🇬 新加坡」。Apple、GitHub、Google、X、TikTok 等默认跟随全局代理。哔哩哔哩默认直连，港台番剧首选香港，DMM 走日本。没有新加坡节点时，先检查订阅和节点名，或分别调整全局代理和 AI。
- 「🕹️ 终极清单」处理未匹配流量，默认使用「♻️ 自动测速」。全部节点测速网址是 `https://www.gstatic.com/generate_204`，间隔 30 分钟，超时 3 秒，切换容差 0 毫秒。Clash 手机按需测速。旧版「全球加速」「OpenAI」「Twitter」等组改名后，手选记录可能无法沿用。已有缓存和客户端覆写也可能改变结果，替换配置后请重新确认选项。
- 本地例外优先。订阅下载主机精确直连，`ad.12306.cn` 直连，GitHub 关键词交给 GitHub，包含 `githubcopilot.com`。Cursor 等 AI 补充域名和 TikTok 核心域名优先匹配，Apple 的 `17.0.0.0/8` 交给 Apple。AI 合集先于 Google 等通用分类，公共代理清单先于国内清单。广告规则、GeoSite 和额外服务使用各自的规则源。

### 五份配置的解析设置

五份配置默认使用 IPv4。普通域名配置[阿里公共 DNS](https://alidns.com/) 和 [DNSPod](https://doh.pub/) 双 DoH。只有局域网名称显式交给系统 DNS。运营商和银行登录域名保留真实 IP 和直连规则，不再显式指定系统解析。若设备依赖运营商 DNS，需实测登录。Quantumult X 的真实 IP 例外可能绕过自定义 DNS。

| 真实 IP 例外 | 匹配范围 |
| --- | --- |
| 局域网 | `localhost`、`local`、`lan`、`home.arpa` 及后三者的子域名 |
| 运营商登录 | `*.10099.com.cn`、`*.cmpassport.com`、`*.jegotrip.com.cn`、`*.icitymobile.mobi`、`id6.me` |
| 银行 | `*.pingan.com.cn`、`*.cmbchina.com` |

### Wi-Fi 认证检测

五份主配置沿用 Clash Verge 的联网检测范围。以下域名使用真实 IP，指定直连阿里和 DNSPod 双 DoH。**只调整解析，检测连接仍按原有规则和系统绕过设置处理。**

- 精确匹配 `captive.apple.com`、`connectivitycheck.gstatic.com`、`connectivitycheck.android.com`、`detectportal.firefox.com`。
- 匹配 `msftconnecttest.com`、`msftncsi.com` 两个根域及其子域名。

两份 YAML 在 `fake-ip-filter` 和 `nameserver-policy` 中设置例外。Loon 用本地 `[Host]`，Quantumult X 的 `doh-server` 和 [Shadowrocket 2.2.92+](https://t.me/ShadowrocketNews/1630) 的 `[Host]` 映射放在境外 DNS 生成区之前。三端需在实机核对具体主机与境外通配映射的优先级，Quantumult X 的 `dns_exclusion_list` 还可能绕过自定义解析。

连接需要登录的 Wi-Fi 后，分别检查认证页和 DNS 记录。缓存未命中时，核对 `connectivitycheck.gstatic.com` 是否用国内双 DoH，`www.gstatic.com` 是否仍用境外 DNS。部分网络认证前无法访问公共 DoH，仍可能打不开登录页。

### 境外 DNS 和隐私保护

[境外 DNS 插件](loon/plugins/DNS.plugin)和各端配置共用基础域名清单，BoxProxy 另为 E-hentai 指定境外 DNS。解析策略只决定本机解析服务。目标连接仍由分流规则选线。节点代为解析、应用自带解析、客户端覆写和未进入隧道的流量可能产生不同结果。

| 客户端 | 命中境外清单时 | DNS 和 UDP 限制 |
| --- | --- | --- |
| Loon 3.5.4+ | 启用境外 DNS 插件、开启 DoH 参与分流、关闭查询回落。Google DoH、AdGuard DoQ、Cloudflare DoH3 通过「⚡ DNS」并发查询 | 接管 UDP 53，拒绝 TCP 53，853 只放行指定 AdGuard DoQ。节点不支持 UDP 时拒绝转发 |
| Clash 手机 | [境外 DNS 域名集](rules/foreign-dns.yaml)配合 [nameserver-policy](https://wiki.metacubex.one/config/dns/#nameserver-policy)，同三路上游经「⚡ DNS」连接。节点解析独立直连 | 进入规则的 UDP 53 交给内部 DNS，TCP 53 拒绝，853 保留定向例外。未匹配 UDP 无法转发时拒绝 |
| BoxProxy | 使用同一份[境外 DNS 域名集](rules/foreign-dns.yaml)和三路上游，经原有「🔗 DNS连接」选线。节点解析独立直连 | TUN 默认关闭，开启后接管 TCP 和 UDP 53。拒绝仍进入规则的 53 端口连接，853 仅放行指定的 AdGuard DoQ。保留[WebRTC 防护](#boxproxy-的-webrtc-防护) |
| Quantumult X | [按域名使用 Cloudflare DoH](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf)，内置 DNS 不保证经代理 | 丢弃 UDP 853，节点不支持 UDP 时拒绝。没有覆盖所有 TCP 53 和 853 |
| Shadowrocket 2.2.92+ | [Cloudflare DoH 通过默认代理节点](https://t.me/s/ShadowrocketNews/864) | 接管指定公共 DNS 的 53 端口，其余进入规则的 53 和 853 拒绝。代理不支持 UDP 时拒绝转发 |

Loon、Clash 手机、Quantumult X 和 Shadowrocket 的「⚡ DNS」默认选择「♻️ 自动测速」。Quantumult X 和 Shadowrocket 的该组只控制进入分流规则的上游连接。使用 DoQ 和 DoH3 需要节点支持 UDP 和 QUIC，网页测速无法确认这些能力。各端都拦截常见 HTTPDNS 主机。

两份 YAML 的节点筛选和测速均排除内置直连、拒绝出口。Clash 手机也排除内部 DNS 出站，BoxProxy 沿用原有出站。为避免首次下载规则依赖尚未加载的节点，资源主机 `raw.githubusercontent.com` 使用国内双 DoH 引导解析，普通 GitHub 连接仍按各自的应用规则分流。两份 YAML 都内置常用 AI、Google、GitHub 和 X 域名的三路解析，BoxProxy 还内置 E-hentai 主站和图片域名。首次下载远程域名集失败且没有缓存时，其余域名使用默认解析。上线新配置前，先确认 `master` 上的 `rules/foreign-dns.yaml` 可下载。Quantumult X 和 Shadowrocket 的映射写在主配置里，更新远程分流列表不会自动替换这些映射。

### 五份配置的 STUN 规则

五份配置均默认拒绝精确匹配 `stun.l.google.com` 的连接。除 Quantumult X 外，其余四份还默认拒绝发往 UDP 端口 3478、5349、19302 的连接，不区分域名或应用。其他主机使用这三个端口的普通 TCP 或 UDP 443 时，继续按其余规则分流。五份配置均不按通配域名或单凭协议类型拦截 STUN。

- Loon、Clash 手机和 Shadowrocket 的「🛑 WebRTC」同时控制精确主机和三个端口，默认 `REJECT`，可改选「全局代理」或 `DIRECT`。Loon 在这三个端口上匹配识别为 UDP、STUN 或 QUIC 的流量。
- Quantumult X 的「🛑 WebRTC」选项相同，**仅控制 `stun.l.google.com`**。`udp_drop_list=853` 只丢弃 UDP 853。其他主机的 UDP 3478、5349、19302 继续按原规则分流，不受该组选择影响。
- [BoxProxy](#boxproxy-的-webrtc-防护) 还可选 `REJECT-DROP` 或 `PASS`。选择代理时需确认节点支持 UDP，选择直连可能暴露本机公网地址。

Clash 手机与 BoxProxy 都沿用 Clash Verge 的 9 条 STUN 真实 IP 例外。`+.stun.playstation.net`、`stun.l.google.com`、`stun1.l.google.com` 至 `stun4.l.google.com`、`+.stun.*.*`、`+.stun.*.*.*`、`+.stun.*.*.*.*` 跳过 Fake IP，按原有 DNS 策略解析。其余三端未添加 STUN 专用真实 IP 例外。**域名能解析不代表连接会放行。**

验证时保留默认选项，分开检查 DNS 和连接。`stun.l.google.com` 的 TCP 443 应命中「🛑 WebRTC」并被拒绝。`stun1.l.google.com` 的 UDP 19302 在 Quantumult X 中应继续分流，在其余四端应被拒绝。同一主机的 TCP 19302 和 UDP 443 在五端都应继续分流。这些规则可能影响语音、视频、TURN 中继和 P2P，也可能漏过其他地址或端口的 STUN。通话能否正常建立、WebRTC 是否暴露本机公网地址，需要在实际网络中分别验证。

## BoxProxy 的使用方式

BoxProxy 包含 51 个策略组、72 条规则和 40 个规则集。默认停用节点订阅。可直接添加本地节点，或在本机副本中将 `# proxy-providers:` 至 `#       timeout: 3000` 逐行去掉开头的 `# `，保留缩进并替换订阅链接。空节点组会拒绝连接。「📦 规则订阅」控制远程规则和已启用的节点订阅下载，默认使用「🎯 本地直连」，可切换到「🚀 总模式」。远程资源每天更新。

- **选线**　「🚀 总模式」默认使用「👆 手动选择」。「🤖 AI」「🐟 漏网之鱼」和「🔗 DNS连接」默认跟随「🚀 总模式」，各自可单独切换。香港、台湾、日本、狮城、美国和其他节点六个地区组可选自动测速、故障转移、轮询或单个节点。地区自动测速按需每 30 分钟检查一次，超时 3 秒，切换容差 50 毫秒。
- **应用分流**　保留内联名单、广告拦截、私网和日本网站规则。国内域名和 IP 先于 AI、Google、GitHub 等应用规则匹配。YouTube、GoogleFCM、Pixiv、Emby 等使用各自的策略组。未匹配流量交给「🐟 漏网之鱼」。
- **E-hentai**　国内直连规则之后，先匹配 `E-hentai_域` 和 `E-hentai_核心域`，再检查 Twitter 等应用的 IP 规则。两个集合的连接都走「📚 E-hentai」，解析经「🔗 DNS连接」使用境外 DNS。即使远程集合尚未加载，内置清单仍覆盖 `e-hentai.org`、`exhentai.org`、`ehgt.org`、`hath.network` 及其子域名。
- **DNS 分流**　常用境外服务和 `境外DNS` 规则集的解析优先于 `CN_域` 和 `GoogleFCM_域`。局域网、登录与银行、[Wi-Fi 认证检测](#wi-fi-认证检测)、广告拦截和资源下载主机的解析策略更优先。其余查询和节点域名使用直连双 DoH。`CN_域`、`GoogleFCM_域`、`Fake-IP-Filter` 仍跳过 Fake IP。DNS 选择不改变应用的分流顺序。
- **检查**　导入后先确认「🚀 总模式」和「🔗 DNS连接」选中了可用出口，再检查「📦 规则订阅」能否更新。查看连接记录，确认两个主站走「📚 E-hentai」，`x.com` 仍走「🐦 Twitter(X)」。只有进入内核的流量受这些规则约束。若连接只有 IP 且无法嗅探到域名，域名规则不会命中。

## BoxProxy 的 WebRTC 防护

[共同的 STUN 规则](#五份配置的-stun-规则)在 BoxProxy 中使用「🛑 WebRTC」组，默认选「⛔ 拒绝连接」。可选「🚀 总模式」跟随当前出口，选「🎯 本地直连」直接连接，选 `REJECT-DROP` 静默丢弃，或选 `PASS` 让匹配的连接继续按后续规则分流。切换时无需修改 DNS，后续规则和节点的 UDP 能力仍可能影响连接。

导入后核对该组的当前选项和连接记录。选择 `PASS` 时，确认原本命中的连接继续匹配后续规则。可用 [BrowserLeaks](https://browserleaks.com/webrtc) 检查当前浏览器是否暴露运营商地址，结果仅反映当前浏览器与网络。

## BoxProxy 的日本网站分流

「🗾 日本网站」默认选择「🇯🇵 日本节点」。没有匹配的日本节点时，默认的「⏱️ 日本自动」会拒绝连接。需要其他出口时，可单独切换「🗾 日本网站」。手动选择会保留。

- 内联的 `日本网站_域` 覆盖 DMM、FANZA、FC2、DLsite 和 Ci-en 的核心域名。来源包括 [DMM](https://github.com/v2fly/domain-list-community/blob/master/data/dmm)、[FANZA](https://github.com/v2fly/domain-list-community/blob/master/data/dmm-porn)、[FC2](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/Global/Global.list#L30227-L30231) 和 [DLsite](https://github.com/v2fly/domain-list-community/blob/master/data/dlsite)。这些条目随本文件维护，首次下载远程规则失败时也可匹配。
- `日本流媒体` 每天从 GitHub 更新 [Sukka 的日本流媒体规则](https://github.com/SukkaLab/ruleset.skk.moe/blob/master/Clash/non_ip/stream_jp.txt)，补充 ABEMA、TVer、niconico、Hulu Japan 等。缓存位于 `./rules/boxproxy/JapanMedia.txt`。
- 自定义名单、广告拦截和私网规则优先。验证时查看连接记录，`www.dmm.com`、`video.fc2.com` 应命中本地集合，`tver.jp` 应命中远程集合。普通 `.jp` 网站沿用已有分流，Pixiv 保留自己的策略组。

## YAML 缓存与自定义名单

| 客户端 | 节点订阅缓存 | 远程规则缓存目录 |
| --- | --- | --- |
| BoxProxy | `./providers/boxproxy.yaml` | `./rules/boxproxy/` |
| Clash | `./providers/clash.yaml` | `./rules/clash/` |

远程集合用 `path` 指定独立的相对路径。路径以客户端管理的工作目录为准。首次切换到新路径时可能需要重新下载，订阅缓存含节点信息，请勿分享或提交。

YAML 锚点首字母大写，引用与定义保持同样的大小写。BoxProxy 在 `rule-providers` 中用 `<<: *Local` 复用 `type: inline` 和 `behavior: classical`。直连名单与代理名单分别编辑自己的 `payload`，例如 `payload: ["DOMAIN-SUFFIX,example.org"]`，无需创建列表文件。

## 修改与验证

仓库的 Python 脚本由 [uv](https://docs.astral.sh/uv/) 统一运行。[项目配置](pyproject.toml) 声明 Python 3.9 及以上版本和 PyYAML 依赖，[uv.lock](uv.lock) 锁定各版本适用的依赖。以下命令均在仓库根目录执行。

首次运行 `uv sync --locked` 准备项目环境，可能需要联网。之后无需手动激活虚拟环境，可离线[检查五份配置](scripts/check_configs.py)并运行回归测试。

```sh
uv run --locked --offline scripts/check_configs.py
uv run --locked --offline python -m unittest discover -s scripts/tests
```

### 同步境外 DNS

[生成器](scripts/generate_loon_dns.py)读取 Loon 本地代理域名和 19 份公开分流清单。运行 `uv run --locked scripts/generate_loon_dns.py` 会联网生成 Loon 插件和其余客户端的 DNS 数据。[定时任务](.github/workflows/update-loon-dns.yml)每天北京时间 04:17 计划运行，检查和测试通过后只提交这四个目标文件的变化。

如果已更新本地 Loon 插件，只需执行以下离线命令。它不会重新下载公开清单。

```sh
uv run --locked --offline scripts/generate_loon_dns.py --from-plugin
uv run --locked --offline scripts/check_configs.py
uv run --locked --offline python -m unittest discover -s scripts/tests
```

- Mihomo 采用 [domain 格式](https://wiki.metacubex.one/config/rule-providers/content/#domain)。只覆盖根域时保留精确名称，根域和子域同时覆盖时合并为 `+.example.com`，单独的通配子域使用 `.example.com`。
- Quantumult X 的 `[dns]` 和 Shadowrocket 的 `[Host]` 中，`BEGIN GENERATED FOREIGN DNS` 与 `END GENERATED FOREIGN DNS` 之间归脚本维护。Wi-Fi 认证映射保留在标记前，其他自定义内容也请写在标记外。缺少标记、内容异常或生成期间文件被修改会中止更新。写入失败时仅回滚本次写入且未被他人修改的内容。域名来源和数量保护见 [Loon 生成说明](loon/README.md#更新境外-dns-插件)。
- 改动共同设置时，同步修改主配置和离线检查。检查会比对 Loon、Clash 手机、Quantumult X 和 Shadowrocket 的本地规则、地区筛选、首选出口与测速，核对五份配置的 Wi-Fi 认证等解析例外、生成结果、STUN 规则和 WebRTC 选项，另查 Snell、BoxProxy 的日本网站分流及 E-hentai 域名优先级与解析策略、Quantumult X 地区重写、Shadowrocket 的域名遮蔽和敏感脚本状态。检查不访问订阅或修改文件。
- 导入设备后，检查局域网、Wi-Fi 认证、运营商和银行登录，查看 GitHub、AI、Apple、TikTok、DMM 和未匹配目标的策略链。检查 DNS 查询与 STUN 命中记录，并分别在 Wi-Fi 和蜂窝网络验证通话。离线测试无法验证系统接管、节点质量、订阅可用性或设备实际出口。

使用 `uv add` 和 `uv remove` 增删依赖。手动修改依赖后，运行 `uv lock` 更新锁文件，再用 `uv lock --check` 确认配置与锁文件一致。

## 特别感谢：
  * [Orz-3](https://github.com/Orz-3)

  * [KOP-XIAO](https://github.com/KOP-XIAO)

  * [w37fhy](https://github.com/w37fhy)

  * [nzw9314](https://github.com/nzw9314)

  * [@Semporia](https://github.com/Semporia)
