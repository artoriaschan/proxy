# 自用代理配置

五份主配置共用可对应的基础设置。Loon 单独收紧 DNS 和 WebRTC 分流。代理组、分流顺序、规则源、隧道路由和重写按客户端维护。

- [Quantumult X 配置](quantumultx/quantumult.conf)
- [Loon 配置](loon/loon.conf) · [导入、隐私设置和验证](loon/README.md)
- [Clash 手机配置](clash/clash.yaml) · [导入、分流和内置懒人规则对照](clash/README.md)
- [BoxProxy / Mihomo 配置](BoxProxy/Mihomo.yaml)
- [Shadowrocket 配置](shadowrocket/shadowrocket.conf)

BoxProxy 默认停用节点订阅。要启用，在本机副本中将 `proxy-providers:` 到 `timeout: 3000` 这一段逐行去掉行首的 `# `，保留缩进并替换订阅 URL。Clash 导入后在「代理订阅」填写链接。Loon 导入后在 App 内添加本地节点或节点订阅。不要提交带私人订阅的副本。Quantumult X 示例、原始参考模板和 [TikTok 专用配置](shadowrocket/tiktok.conf) 单独维护。

## 共同设置

- 默认仅使用 IPv4 出站。除 Loon 外，普通域名默认使用 [阿里公共 DNS](https://alidns.com/) 和 [DNSPod](https://docs.dnspod.cn/notices/mian-fei-ban-dot-dohbu-zai-gong-kai-ipjie-ru-de-gong-gao/) 的 DoH 地址 `https://dns.alidns.com/dns-query`、`https://doh.pub/dns-query`。两份 YAML 还用 IP 形式的 DoH 解析这两个服务的主机名，节点域名也走 DoH。
- 下表中的域名跳过虚拟 IP。Loon 只将局域网名称交给系统 DNS，其他四份配置还将表中的运营商登录、银行域名交给系统 DNS。系统解析是否加密取决于设备和当前网络。DoH 保护客户端到解析服务之间的传输，解析服务本身仍可看到查询。
- Quantumult X、Loon、Clash 和 BoxProxy 用 `https://www.gstatic.com/generate_204` 检测节点，超时 3000 毫秒。两份 YAML 在启用订阅后每天更新节点，按需每 30 分钟测速，使用规则模式、warning 日志、并发 TCP、统一延迟和 Fake IP，记住手选节点与地址映射，禁止局域网接入。Shadowrocket 的测速由客户端管理。
- Loon 保留国内直连，使用单一阿里 DoH，接管 UDP 53 并拦截 STUN。导入后还需在 App 中关闭普通 DNS 回落。详见 [Loon 隐私设置](loon/README.md#隐私设置)。

| 真实 IP 例外 | 匹配范围 |
| --- | --- |
| 局域网 | `localhost`、`local`、`lan`、`home.arpa` 及后三者的子域名 |
| 运营商登录 | `*.10099.com.cn`、`*.cmpassport.com`、`*.jegotrip.com.cn`、`*.icitymobile.mobi`、`id6.me` |
| 银行 | `*.pingan.com.cn`、`*.cmbchina.com` |

BoxProxy 可使用本地添加或订阅提供的节点。未添加节点且订阅停用时，空节点组会拒绝连接。公共规则集仍默认直连更新。「🔗 DNS连接」可单独选出口，直连和节点解析使用直连 DoH。原有的广告、WebRTC 拦截和国内、GoogleFCM 等真实 IP 规则保留。Clash 的隧道和监听由 App 管理。

## YAML 缓存与自定义名单

| 客户端 | 节点订阅缓存 | 远程规则缓存目录 |
| --- | --- | --- |
| BoxProxy | `./providers/boxproxy.yaml` | `./rules/boxproxy/` |
| Clash | `./providers/clash.yaml` | `./rules/clash/` |

远程集合用 `path` 指定独立的相对路径。路径以客户端管理的工作目录为准。首次切换到新路径时可能需要重新下载，订阅缓存含节点信息，请勿分享或提交。

YAML 锚点首字母大写，引用与定义保持同样的大小写。BoxProxy 在 `rule-providers` 中用 `<<: *Local` 复用 `type: inline` 和 `behavior: classical`。直连名单与代理名单分别编辑自己的 `payload`，例如 `payload: ["DOMAIN-SUFFIX,example.org"]`，无需创建列表文件。

## 修改与验证

修改共同设置时，同步更新受影响的主配置和[离线检查](scripts/check_configs.rb)中的预期值。在仓库根目录执行 `ruby scripts/check_configs.rb`，只需 Ruby 标准库。检查会核对 Loon 的隐私规则、节点和订阅留空状态，确认 BoxProxy 的节点订阅已注释，并在内存中校验模板。检查不会访问订阅或修改配置。修改 DNS 例外时，同时核对系统解析和虚拟 IP 两处设置。

导入本机副本后，检查局域网设备名称、运营商一键登录、银行登录和普通网站解析。排查时先确认客户端选用的是文件内的 DNS 和规则，避免全局覆写改变实际行为。

#### 特别感谢：
  * [Orz-3](https://github.com/Orz-3)

  * [KOP-XIAO](https://github.com/KOP-XIAO)

  * [w37fhy](https://github.com/w37fhy)

  * [nzw9314](https://github.com/nzw9314)

  * [@Semporia](https://github.com/Semporia)
