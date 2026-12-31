# 自用代理配置

五份主配置共用可对应的基础设置。Loon 和 BoxProxy 各自配置 DNS 与 WebRTC 防护。代理组、分流顺序、规则源、隧道路由和重写按客户端维护。

- [Quantumult X 配置](quantumultx/quantumult.conf)
- [Loon 配置](loon/loon.conf) · [导入、隐私设置和验证](loon/README.md) · [预置插件和排错](loon/README.md#预置插件)
- [Clash 手机配置](clash/clash.yaml) · [导入、分流和内置懒人规则对照](clash/README.md)
- [BoxProxy / Mihomo 配置](BoxProxy/Mihomo.yaml)
- [Shadowrocket 配置](shadowrocket/shadowrocket.conf)

BoxProxy 默认停用节点订阅。要启用，在本机副本中将 `proxy-providers:` 到 `timeout: 3000` 这一段逐行去掉行首的 `# `，保留缩进并替换订阅 URL。Clash 导入后在「代理订阅」填写链接。Loon 导入后在 App 内添加本地节点或节点订阅。不要提交带私人订阅的副本。Quantumult X 示例、原始参考模板和 [TikTok 专用配置](shadowrocket/tiktok.conf) 单独维护。

## 共同设置

- 默认仅使用 IPv4 出站。普通域名默认使用 [阿里公共 DNS](https://alidns.com/) 和 [DNSPod](https://docs.dnspod.cn/notices/mian-fei-ban-dot-dohbu-zai-gong-kai-ipjie-ru-de-gong-gao/) 的 DoH 地址 `https://dns.alidns.com/dns-query`、`https://doh.pub/dns-query`。两份 YAML 还用 IP 形式的 DoH 解析这两个服务的主机名，节点域名也走 DoH。
- 下表中的域名跳过虚拟 IP。Loon 只将局域网名称交给系统 DNS，其他四份配置还将表中的运营商登录、银行域名交给系统 DNS。系统解析是否加密取决于设备和当前网络。DoH 保护客户端到解析服务之间的传输，解析服务本身仍可看到查询。
- Quantumult X、Loon、Clash 和 BoxProxy 用 `https://www.gstatic.com/generate_204` 检测节点，超时 3000 毫秒。Loon 的「♻️ 自动测速」每 30 分钟测试全部节点，未匹配流量默认使用延迟最低的节点。两份 YAML 在启用订阅后每天更新节点，按需每 30 分钟测速，使用规则模式、warning 日志、并发 TCP、统一延迟和 Fake IP，记住手选节点与地址映射，禁止局域网接入。Shadowrocket 的测速由客户端管理。
- Loon 需要 3.5.4 或更高版本。默认双 DoH 直连。命中[境外 DNS 插件](loon/plugins/DNS.plugin)时，Google DoH、AdGuard DoQ 和 Cloudflare DoH3 经「⚡ DNS」并发查询。ENET 订阅下载沿用默认 DNS 并精确直连，节点独立 DNS 见本机订阅示例。11 个[预置插件](loon/README.md#预置插件)均启用并允许更新。导入后需确认插件已加载、开启 DoH 参与分流、关闭查询回落。详见 [Loon DNS 分流](loon/README.md#dns-分流)。

| 真实 IP 例外 | 匹配范围 |
| --- | --- |
| 局域网 | `localhost`、`local`、`lan`、`home.arpa` 及后三者的子域名 |
| 运营商登录 | `*.10099.com.cn`、`*.cmpassport.com`、`*.jegotrip.com.cn`、`*.icitymobile.mobi`、`id6.me` |
| 银行 | `*.pingan.com.cn`、`*.cmbchina.com` |

BoxProxy 可使用本地添加或订阅提供的节点。未添加节点且订阅停用时，空节点组会拒绝连接。「📦 规则订阅」控制远程规则集的下载出口，默认为「🎯 本地直连」，可切换到「🚀 总模式」。启用 YAML 内置节点订阅后，其下载也使用该组。「🔗 DNS连接」可单独选出口，直连和节点解析使用直连 DoH。国内域名、GoogleFCM 等仍使用真实 IP。Clash 的隧道和监听由 App 管理。

## BoxProxy 的 WebRTC 防护

- 本地 `STUN_域` 匹配 `stun`、`stuns` 及其带数字的主机名标签。它与远程 `WebRTC_域` 都跳过 Fake IP，由 DNS 策略返回 `NXDOMAIN`。Mihomo 提示 classical 集合在 DNS 中只匹配域名时，属于预期行为，`STUN_域` 只含域名正则。
- 连接先检查这两个域名集，再匹配 TCP/UDP 3478、5349 和 UDP 19302。它们使用「🛑 WebRTC」组，默认拒绝连接。普通 UDP 443 不受端口规则限制。
- 这可能影响语音、视频通话及 TURN 中继。切换到 `PASS` 只会让连接继续匹配后续规则。要同时恢复域名解析，需移除对应的 `nameserver-policy` 项和两条 `fake-ip-filter` 例外。
- 导入后，确认「🛑 WebRTC」选择「⛔ 拒绝连接」。用 Mihomo DNS 查询 `stun.l.google.com` 应返回 `NXDOMAIN`，普通网站应能正常打开。用 [BrowserLeaks](https://browserleaks.com/webrtc) 检查浏览器是否暴露运营商地址。该测试只反映当前浏览器，应用绕过内核、使用未知域名或直接访问非常用端口时仍有泄露风险。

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

Loon 的[境外 DNS 插件](loon/README.md#更新境外-dns-插件)由 [GitHub Actions](.github/workflows/update-loon-dns.yml) 定时更新。手动运行 `uv run --locked scripts/generate_loon_dns.py` 会联网读取 19 份公开规则，合并本地代理域名后更新插件。

使用 `uv add` 和 `uv remove` 增删依赖。手动修改依赖后，运行 `uv lock` 更新锁文件，再用 `uv lock --check` 确认配置与锁文件一致。

修改共同设置时，同步更新受影响的主配置和检查脚本中的预期值。检查会核对 Loon 的新加坡首选项、地区筛选、策略组顺序、自动测速参数、DNS 分流、隐私规则、节点和订阅留空状态、境外 DNS 插件内容及全部 11 个插件的启用和版本锁定设置，验证 BoxProxy 的 WebRTC 拦截和 DNS 策略、日本网站默认出口与规则顺序，确认节点订阅已注释，并在内存中校验模板。检查不会访问订阅或修改配置。修改 DNS 例外时，同时核对系统解析和虚拟 IP 两处设置。

导入本机副本后，检查局域网设备名称、运营商一键登录、银行登录和普通网站解析。排查时先确认客户端选用的是文件内的 DNS 和规则，避免全局覆写改变实际行为。

## 特别感谢：
  * [Orz-3](https://github.com/Orz-3)

  * [KOP-XIAO](https://github.com/KOP-XIAO)

  * [w37fhy](https://github.com/w37fhy)

  * [nzw9314](https://github.com/nzw9314)

  * [@Semporia](https://github.com/Semporia)
