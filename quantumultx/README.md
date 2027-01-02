# Quantumult X

导入 [quantumult.conf](quantumult.conf)，在客户端添加节点或订阅，选择分流模式。模板含 31 个策略组，不含节点。切换旧配置后，重新连接隧道，让原来绕过的 Apple 网段进入规则匹配。检查资源是否加载成功，并核对之前手选的策略。

## 策略与分流

- 「全局代理」和「🤖 AI」首选「🇸🇬 新加坡」。地区组按节点名手选，支持中文、英文、地区码和旗帜。如果新加坡组为空，在这两个组分别切换出口。「全部节点」可手动选择单个节点。
- 「🕹️ 终极清单」默认指向「♻️ 自动测速」。它使用 `url-latency-benchmark` 测试所有节点，间隔 1800 秒，容差为 0，空闲时也会测试。测试网址为 `https://www.gstatic.com/generate_204`，超时为 3000 毫秒。参数见 [官方示例](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf)。
- 本地规则指定订阅主机、登录和银行域名直连，GitHub 关键词走 GitHub，`17.0.0.0/8` 走 Apple。远程清单每天更新，依次处理追踪和广告、AI、应用、流媒体、公共代理、微信、国内域名及国内 IPv4。国内 IP 清单采用 Quantumult X 格式，没有 Loon 的 `no-resolve` 标记。
- [AI 合集](https://github.com/fmz200/wool_scripts/blob/main/Loon/rule/AI.list)、流媒体、公共代理和国内域名清单经 [资源解析器](https://github.com/KOP-XIAO/QuantumultX/blob/master/Scripts/resource-parser.js)转换，策略由 `force-policy` 指定。解析器会跳过无法转换的组合规则，配置用两条本地通配符补充常见的 OpenAI 主机。更新失败时先检查解析器，再检查对应的远程资源。

## 局域网发现

`[general]` 的 [`excluded_routes`](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf#L22-L26) 只列出 SSDP 组播地址 `239.255.255.250/32` 和 IPv4 有限广播地址 `255.255.255.255/32`。所有 App 发往这两个地址的流量由系统处理。私网单播仍按规则直连，Apple 网段仍由 Apple 组处理。

更新配置后，关闭再开启 Quantumult X 隧道使路由生效。在同一局域网内重试微信聊天记录迁移，分别确认手机和电脑能发现对方、建立连接并完成传输。离线检查只验证配置范围，无法确认设备间的实际连通性。

## DNS 与隐私

默认同时使用阿里和 DNSPod 的 DoH。仅局域网名称显式使用系统 DNS。运营商登录和银行域名保留真实 IP，配置中不指定系统解析。

[Wi-Fi 认证检测](../README.md#wi-fi-认证检测)域名加入 `dns_exclusion_list` 保留真实 IP，在境外生成区之前用 `doh-server` 指定直连双 DoH。目标连接仍按原规则分流。`dns_exclusion_list` 中的域名可能绕过 `[dns]`，请在实机核对具体主机和境外通配规则的优先级。认证前网络若尚未开放公共 DoH，登录页仍可能打不开。

`[dns]` 的境外域名来自 [Loon 境外 DNS 插件](../loon/plugins/DNS.plugin)，按域指定 Cloudflare DoH。进入分流的 Google 和 Cloudflare 上游连接走「⚡ DNS」。内置 DNS 请求是否进入分流由客户端决定，代理目标也可能在节点上解析。此处没有启用全局 `prefer-doh3` 或配置并发的境外 DoQ。若直连境外 DoH 超时，检查上游可达性，切换「⚡ DNS」只能影响实际命中该组的连接。

常见 HTTPDNS 主机由本地规则拒绝，另保留 HTTPDNS 重写。文件没有配置对任意 53 端口的接管，也没有统一拦截 TCP 853 和自定义 HTTPS 解析。

### WebRTC 与 UDP 端口

「🛑 WebRTC」只控制 `[filter_local]` 中 `host` 精确匹配的 `stun.l.google.com`，默认 `REJECT`，可选「全局代理」或 `DIRECT`。**默认拒绝不涵盖其他主机。**

`[general]` 中的 [`udp_drop_list=853`](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf#L19) 只在分流前丢弃 UDP 853。其他主机的 UDP 3478、5349、19302 按原规则分流，切换「🛑 WebRTC」不会改变这些连接的出口。节点不支持 UDP 时仍拒绝转发。直连或未覆盖的 STUN 可能暴露本机公网地址。

## 重写与验证

保留原有的应用净化、网页重写和 TikTok 地区资源。TikTok 只有美国重写启用，出口仍由 TikTok 组选定。固定地区时只启用一个地区，并选择相应节点。HTTPS 重写需要在客户端检查脚本来源和域名，再按需配置信任证书。节点位置查询使用原有的 HTTP 服务，不需要时可将 `geo_location_checker` 设为 `disabled`。

1. 在仓库根目录运行 `uv run --locked --offline scripts/generate_loon_dns.py --from-plugin` 从现有插件重建 DNS 映射。请勿在生成标记之间加自定义配置。运行 `uv run --locked --offline scripts/check_configs.py` 检查主配置。
2. 导入后查看连接记录。`ad.12306.cn` 应直连，`gist.github.com` 进 GitHub，`chatgpt.com` 和 `gemini.google.com` 进 🤖 AI，`www.twitch.tv` 进 Twitch，`www.bilibili.tv` 进港台番剧，`api.bilibili.com` 进哔哩哔哩且默认直连。
3. 在没有 DNS 缓存时，分别核对局域网名称、登录和银行网站、`api.x.com` 的实际解析方式。检查 Wi-Fi 登录页能否打开，再核对 `connectivitycheck.gstatic.com` 是否用直连双 DoH，`www.gstatic.com` 是否仍用境外 DNS。再确认「♻️ 自动测速」列出节点并有有效结果。离线检查无法验证客户端的缓存、出站连接和远程资源更新情况。
4. 按 [STUN 验证示例](../README.md#五份配置的-stun-规则)检查默认设置。`stun.l.google.com` 的 TCP 443 应命中「🛑 WebRTC」并被拒绝。`stun1.l.google.com` 的 UDP 3478、5349、19302 应继续按原规则分流。切换该组后复查两个主机的连接记录，只有前者应受影响。另确认 UDP 853 仍被丢弃。分别验证语音视频和 WebRTC 公网地址。
