# Shadowrocket

导入 [shadowrocket.conf](shadowrocket.conf)，在客户端添加节点或节点订阅，将全局路由切到「配置」。主配置含 31 个策略组，首次使用需下载远程规则集。只需 TikTok 专用配置时见 [tiktok.conf](tiktok.conf)，它独立维护。

## 策略与分流

「全局代理」和「🤖 AI」首选「🇸🇬 新加坡」。十个地区组使用节点名筛选，支持中文、英文、旗帜和地区代码。新加坡组为空时，分别为全局和 AI 选择其他地区，或先在「全部节点」中手选节点再调整全局代理。「🕹️ 终极清单」首选「♻️ 自动测速」，由 `url-test` 从所有节点中选择低延迟节点。测试地址为 `https://www.gstatic.com/generate_204`，间隔 1800 秒，超时 3 秒，容差为 0。

1. 本地规则先处理 DNS 和 STUN、订阅下载、登录与银行直连、误拦截修正、GitHub、AI、TikTok、局域网和 Apple 网段。保留 `log.cmbchina.com`、`ads-sg.tiktok.com` 两条广告子域拒绝规则，排在父域之前。
2. 保留 [静态广告清单](https://github.com/h2y/Shadowrocket-ADBlock-Rules)的 2021 年快照，并用远程隐私、劫持和广告清单补充。`ad.12306.cn` 已从旧拦截表移除，并显式直连。远程隐私和 Apple 规则分别包含一份 `DOMAIN-SET` 和一份 `RULE-SET`，请同时启用。
3. AI 合集排在 Google 和 X 前。应用、地区和流媒体规则优先于手工代理补充及公共代理清单。GitHub 关键词归 GitHub，Apple 域名和 `17.0.0.0/8` 归 Apple。取消旧 Top500 直连表，避免覆盖境外应用。微信、保留的手工直连网站、国内域名和 IPv4 清单排在公共代理之后。没有匹配时走终极清单。

## DNS 与隐私

默认使用阿里、DNSPod 双 DoH，关闭系统 DNS 回落和直连解析失败后切到代理。局域网名称指定系统 DNS，登录和银行域名保留真实 IP 并使用默认 DoH。

[Wi-Fi 认证检测](../README.md#wi-fi-认证检测)域名通过 `always-real-ip` 保留真实 IP。`[Host]` 在境外生成区之前为这些域名指定直连双 DoH，多服务器映射需 [Shadowrocket 2.2.92](https://t.me/ShadowrocketNews/1630) 或更高版本。目标连接沿用原有分流，`captive.apple.com` 仍在 `skip-proxy` 中。具体主机和境外通配映射的优先级请在实机核对。若认证前无法访问公共 DoH，登录页仍可能打不开。

`[Host]` 的境外域名来自 [Loon 境外 DNS 插件](../loon/plugins/DNS.plugin)，指定 Cloudflare DoH。`#proxy` 选择客户端默认代理节点，见 [Shadowrocket 的 DNS 代理说明](https://t.me/s/ShadowrocketNews/864)。导入后检查当前版本是否在逐域映射中识别该参数。「⚡ DNS」只控制参与分流的上游连接。默认节点、策略组、节点远端解析可能不同，需分别查看 DNS 和连接记录。这里使用单个境外 DoH 上游，没有同时向 Google 和 AdGuard 发起查询。

保留私网和系统联网检测所需的绕过项。配置接管指向 Google、Cloudflare 四个常用 IPv4 地址的 53 端口查询，拒绝进入分流的其他 53 和 853 端口连接，并拒绝六个常见 HTTPDNS 主机。

「🛑 WebRTC」默认 `REJECT`，可选「全局代理」或 `DIRECT`。`DOMAIN` 精确匹配 `stun.l.google.com`，三条 `AND` 规则分别匹配发往 UDP 端口 3478、5349、19302 的连接，均交给该组。代理不支持 UDP 时拒绝转发。默认拒绝可能影响通话和中继。直连、其他地址或端口的 STUN 以及绕过隧道的流量都可能暴露本机公网地址。

## 脚本与验证

保留 BoxJS 脚本、Google 跳转和 TikTok 美国地区重写。需要固定美国地区时，在 TikTok 组手选美国节点。京东 Cookie 脚本已注释，`me-api.jd.com` 不在 MITM 列表中。模板未提供证书，启用 HTTPS 解密前请核对脚本来源及域名。

1. 在仓库根目录运行 `uv run --locked --offline scripts/generate_loon_dns.py --from-plugin` 从现有插件重建 DNS 映射。生成标记之间只保留脚本输出。运行 `uv run --locked --offline scripts/check_configs.py` 做静态检查。
2. 在客户端确认远程清单下载成功。检查 `ad.12306.cn` 直连，`gist.github.com` 进 GitHub，`news-events.apple.com` 进 Apple，`chatgpt.com` 进 🤖 AI，`www.twitch.tv` 进 Twitch，`www.bilibili.tv` 进港台番剧。若结果不符合预期，检查模块规则及已保存的策略选择。
3. 无缓存时核对局域网名称、银行与登录服务、`api.x.com` 的解析。检查 Wi-Fi 登录页能否打开，再核对 `connectivitycheck.gstatic.com` 是否用直连双 DoH，`www.gstatic.com` 是否仍用境外 DNS。境外请求超时时，检查默认代理节点和 DNS 请求记录。离线校验无法确认设备行为。
4. 按 [STUN 验证示例](../README.md#五份配置的-stun-规则)核对默认选项。`stun.l.google.com` 的 TCP 443 和 `stun1.l.google.com` 的 UDP 19302 应命中「🛑 WebRTC」并被拒绝，后者的 TCP 19302 和 UDP 443 应继续分流。分别检查语音视频和 WebRTC 公网地址。
