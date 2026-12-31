# frozen_string_literal: true

# 离线检查公共设置和客户端隐私规则。不要输出配置值，避免暴露私人订阅。
require 'yaml'

ROOT = File.expand_path('..', __dir__)
DOH = %w[https://dns.alidns.com/dns-query https://doh.pub/dns-query].freeze
BOOTSTRAP = %w[https://223.5.5.5/dns-query https://223.6.6.6/dns-query].freeze
LAN = %w[+.local +.lan +.home.arpa localhost].freeze
LOGIN = %w[*.10099.com.cn *.cmpassport.com *.jegotrip.com.cn *.icitymobile.mobi
           id6.me *.pingan.com.cn *.cmbchina.com].freeze
SYSTEM = (LAN + LOGIN).freeze
# YAML 的 +. 同时匹配根域和子域，INI 配置把两者分开列出。
INI_LAN = LAN.flat_map { |s| s.start_with?('+.') ? [s[2..-1], "*#{s[1..-1]}"] : [s] }.freeze
INI_SYSTEM = (INI_LAN + LOGIN).freeze
CHECK_URL = 'https://www.gstatic.com/generate_204'
HEALTH = { 'url' => CHECK_URL, 'interval' => 1800, 'timeout' => 3000, 'lazy' => true }.freeze

def check(file, field, valid)
  abort "#{file} 的 #{field} 与公共设置不符" unless valid
end

def check_providers(file, cfg)
  client = File.dirname(file).downcase
  paths = []
  %w[proxy-providers rule-providers].each do |section|
    cfg.fetch(section).each_value do |provider|
      if provider['type'] == 'inline'
        check(file, '内联名单', provider['payload'].is_a?(Array) && !provider.key?('path') && !provider.key?('url'))
        next
      end
      next unless provider['type'] == 'http'

      path = provider['path']
      prefix = section == 'proxy-providers' ? './providers/' : "./rules/#{client}/"
      check(file, "#{section} 缓存路径", path.is_a?(String) && path.start_with?(prefix) &&
            path.delete_prefix(prefix).match?(/\A[^.\/\\][^\/\\]*\.(yaml|mrs|txt)\z/))
      paths << path.downcase
    end
  end
  if client == 'boxproxy'
    %w[直连名单 代理名单].each do |name|
      check(file, name, cfg.dig('rule-providers', name, 'type') == 'inline')
    end
  end
  paths
end

def check_boxproxy_webrtc(file, cfg)
  group = cfg.fetch('proxy-groups').find { |g| g['name'] == '🛑 WebRTC' }
  check(file, 'WebRTC 策略组', group && group['type'] == 'select')
  default = group.fetch('proxies').first
  check(file, 'WebRTC 默认拒绝', cfg.fetch('proxies').any? { |p| p['name'] == default && p['type'] == 'reject' })

  domains = %w[STUN_域 WebRTC_域]
  guards = domains.map { |name| "RULE-SET,#{name},🛑 WebRTC" }
  guards += ['DST-PORT,3478/5349,🛑 WebRTC', 'AND,((NETWORK,UDP),(DST-PORT,19302)),🛑 WebRTC']
  check(file, 'WebRTC 域名和端口拦截优先级', cfg.fetch('rules').first(guards.size) == guards)
  dns = cfg.fetch('dns')
  filters = dns.fetch('fake-ip-filter')
  check(file, 'WebRTC 跳过 Fake IP', domains.all? { |name| filters.include?("rule-set:#{name}") })
  policy = dns.fetch('nameserver-policy')
  check(file, 'WebRTC DNS 拒绝', policy["RULE-SET:#{domains.join(',')}"] == ['rcode://name_error'])

  stun = cfg.fetch('rule-providers').fetch('STUN_域')
  check(file, 'STUN 内联域名规则', stun['type'] == 'inline' && stun['behavior'] == 'classical' &&
        stun.fetch('payload').size == 1 && stun['payload'].first.start_with?('DOMAIN-REGEX,'))
  pattern = Regexp.new(stun['payload'].first.delete_prefix('DOMAIN-REGEX,'), Regexp::IGNORECASE)
  blocked = %w[stun.cloudflare.com stun1.l.google.com global.stun.twilio.com stuns.example.org]
  allowed = %w[stunning.example.org antistun.example.org www.example.org]
  check(file, 'STUN 域名范围', blocked.all? { |s| pattern.match?(s) } && allowed.none? { |s| pattern.match?(s) })
end

def check_boxproxy_japan(file, cfg)
  group = cfg.fetch('proxy-groups').find { |g| g['name'] == '🗾 日本网站' }
  check(file, '日本网站默认出口', group && group['type'] == 'select' &&
        group['default-selected'] == '🇯🇵 日本节点' && group.fetch('proxies').include?('🇯🇵 日本节点'))

  local = cfg.fetch('rule-providers').fetch('日本网站_域')
  domains = local.fetch('payload')
  required = %w[+.dmm.com +.dmm.co.jp +.fanza.jp +.fc2.com +.fc2blog.net +.fc2web.com +.dlsite.com +.ci-en.net]
  check(file, '日本网站核心域名', local['type'] == 'inline' && local['behavior'] == 'domain' &&
        (required - domains).empty? && (domains & %w[+.jp +.co.jp +.akamaized.net +.cloudfront.net]).empty?)
  media = cfg.fetch('rule-providers').fetch('日本流媒体')
  check(file, '日本流媒体规则源', media['type'] == 'http' && media['behavior'] == 'classical' &&
        media['format'] == 'text' && media.fetch('url').end_with?('/Clash/non_ip/stream_jp.txt'))

  rules = cfg.fetch('rules')
  order = ['RULE-SET,直连名单,', 'RULE-SET,No-ads-all_IP,', 'RULE-SET,日本网站_域,🗾 日本网站',
           'RULE-SET,日本流媒体,🗾 日本网站', 'RULE-SET,CN_域,'].map do |prefix|
    rules.index { |r| r.start_with?(prefix) }
  end
  check(file, '日本网站分流顺序', order.all? && order == order.sort)
end

def check_yaml(file, placeholder)
  text = File.read(File.join(ROOT, file))
  YAML.parse(text).each do |node|
    next unless node.respond_to?(:anchor) && node.anchor

    check(file, '锚点首字母', node.anchor.match?(/\A[A-Z]/))
  end
  cfg = YAML.safe_load(text, aliases: true)
  if file == 'BoxProxy/Mihomo.yaml'
    check_boxproxy_webrtc(file, cfg)
    check_boxproxy_japan(file, cfg)
    # 只在内存中恢复模板，继续检查占位符、缓存路径和测速参数。
    check(file, '节点订阅应保持注释', !cfg.key?('proxy-providers'))
    template = text[/^# proxy-providers:\r?\n(?:#   .*\n)+/]
    check(file, '节点订阅模板', template)
    cfg['proxy-providers'] = YAML.safe_load(template.gsub(/^# /, '')).fetch('proxy-providers')
  end
  { 'mode' => 'rule', 'allow-lan' => false, 'ipv6' => false, 'log-level' => 'warning',
    'unified-delay' => true, 'tcp-concurrent' => true }.each do |key, value|
    check(file, key, cfg[key] == value)
  end
  %w[store-selected store-fake-ip].each { |key| check(file, key, cfg.dig('profile', key) == true) }

  providers = cfg.fetch('proxy-providers').values
  check(file, '订阅占位符', providers.map { |p| p['url'] } == [placeholder])
  provider = providers.first
  check(file, '订阅更新周期', provider['interval'] == 86_400)
  check(file, '订阅健康检查', provider.dig('health-check', 'enable') == true)
  tests = cfg.fetch('proxy-groups').select { |g| %w[url-test fallback load-balance].include?(g['type']) }
  [provider.fetch('health-check'), *tests].each do |test|
    HEALTH.each { |key, value| check(file, "测速 #{key}", test[key] == value) }
  end

  dns = cfg.fetch('dns')
  check(file, 'DNS IPv4', dns['enable'] == true && dns['ipv6'] == false)
  check(file, 'Fake IP', dns['enhanced-mode'] == 'fake-ip' && dns['fake-ip-range'] == '198.18.0.1/16')
  check(file, '引导 DNS', dns['default-nameserver'] == BOOTSTRAP)
  check(file, '默认 DoH', dns.fetch('nameserver').map { |s| s.partition('#').first } == DOH)
  check(file, '节点 DoH', dns['proxy-server-nameserver'] == DOH)
  if dns.key?('direct-nameserver')
    check(file, '直连 DoH', dns['direct-nameserver'] == DOH && dns['direct-nameserver-follow-policy'] == true)
  end
  check(file, '备用 DNS', !dns.key?('fallback'))
  policy = dns.fetch('nameserver-policy')
  exceptions = policy.select { |_, server| server == 'system' }.keys.flat_map { |s| s.split(',') }
  check(file, '系统解析例外', exceptions.sort == SYSTEM.sort)
  filters = dns.fetch('fake-ip-filter').reject { |s| s.start_with?('rule-set:') }
  check(file, 'Fake IP 例外', filters.sort == SYSTEM.sort && dns.fetch('fake-ip-filter-mode', 'blacklist') == 'blacklist')
  check_providers(file, cfg)
end

def section_lines(file, name)
  active = false
  lines = []
  File.foreach(File.join(ROOT, file)) do |line|
    line = line.strip
    if line.start_with?('[')
      active = line == "[#{name}]"
    elsif active && !line.empty? && !line.start_with?('#', ';', '//')
      lines << line
    end
  end
  lines
end

# 保留重复键。Quantumult X 每个例外使用一条 server 指令。
def section(file, name)
  entries = Hash.new { |h, k| h[k] = [] }
  section_lines(file, name).each do |line|
    key, _, value = line.partition('=')
    entries[key.strip] << value.strip
  end
  entries
end

def csv(entries, key)
  entries[key].flat_map { |value| value.split(',').map(&:strip) }
end

def check_quantumult(file)
  general = section(file, 'general')
  dns = section(file, 'dns')
  check(file, '节点测速', general['server_check_url'] == [CHECK_URL] && general['server_check_timeout'] == ['3000'])
  check(file, 'DNS 开关', dns['no-system'] == [''] && dns['no-ipv6'] == [''])
  check(file, 'DoH', dns['doh-server'].size == 1 && csv(dns, 'doh-server') == DOH && dns['doq-server'].empty?)
  check(file, '占位 IP 例外', csv(general, 'dns_exclusion_list').sort == INI_SYSTEM.sort)
  check(file, '系统解析例外', dns['server'].sort == INI_SYSTEM.map { |s| "/#{s}/system" }.sort)
end

def check_loon_groups(file)
  groups = section(file, 'Proxy Group')
  filters = section(file, 'Remote Filter')
  choices = groups.keys.to_h { |name| [name, csv(groups, name).reject { |item| item.include?('=') }] }
  check(file, '策略组名称', (groups.keys & ['PROXY', '🚀 全球加速', 'Twitter', '♻️ 自动选择']).empty? &&
        groups.values.all? { |entries| entries.size == 1 })
  targets = groups.keys + filters.keys + %w[DIRECT REJECT]
  valid_choices = choices.values.all? do |items|
    members = items.drop(1)
    !members.empty? && members.uniq == members && (members - targets).empty?
  end
  check(file, '策略组选项有效且无重复', valid_choices)
  ['全局代理', '🤖 AI'].each do |name|
    check(file, "#{name} 首选新加坡", choices.fetch(name, []).first(2) == ['select', '🇸🇬 新加坡'])
  end

  auto = '♻️ 自动测速'
  final = '🕹️ 终极清单'
  check(file, '末尾策略组顺序', groups.keys.last(2) == [auto, final])
  params = csv(groups, auto).grep(/^(?:url|interval|tolerance)=/)
  check(file, '自动测速节点与参数', choices[auto] == ['url-test', '全部节点'] &&
        params.sort == ['interval=1800', 'tolerance=0', "url=#{CHECK_URL}"])
  check(file, '终极清单默认自动测速', choices[final] == ['select', auto, '全局代理'])
  check(file, 'X 默认使用全局代理', choices.fetch('X', []).first(2) == ['select', '全局代理'])

  regions = ['🇸🇬 新加坡', '🇭🇰 香港', '🇨🇳 台湾', '🇲🇴 澳门', '🇺🇸 北美',
             '🇯🇵 日本', '🇰🇷 韩国', '🇪🇺 欧洲', '🇸🇬 东南亚', '🌐 其他地区']
  check(file, '全局代理地区和节点入口', filters.key?('全部节点') &&
        choices['全局代理'].drop(1).sort == (regions + [auto, '全部节点']).sort)
  regions.each do |name|
    filter = "#{name.partition(' ').last}节点"
    check(file, "#{name} 节点筛选", choices[name] == ['select', filter] && filters.key?(filter))
  end

  pattern = filters['其他地区节点'].first[/FilterKey="([^"]+)"/, 1]
  check(file, '其他地区筛选表达式', pattern)
  other = Regexp.new(pattern)
  included = %w[印度 孟加拉国 澳洲 新西兰 阿根廷 巴西 IN BD AU NZ AR BR]
  excluded = %w[印度尼西亚 印度尼西亞 Singapore Austria Barcelona]
  check(file, '其他地区筛选范围', included.all? { |s| other.match?(s) } && excluded.none? { |s| other.match?(s) })
end

def check_loon_rules(file)
  rules = section_lines(file, 'Rule')
  guards = ['PROTOCOL,STUN,REJECT', 'AND,((PROTOCOL,TCP),(DEST-PORT,53)),REJECT', 'DEST-PORT,853,REJECT']
  check(file, 'STUN 和 DNS 拦截优先级', rules.first(guards.length).sort == guards.sort)
  check(file, '本地 IP 规则按已有地址匹配',
        rules.grep(/\A(?:IP-CIDR6?|IP-ASN|GEOIP),/i).all? { |line| line.end_with?(',no-resolve') })
  login_rules = LOGIN.map do |host|
    host.start_with?('*.') ? "DOMAIN-SUFFIX,#{host[2..-1]},DIRECT" : "DOMAIN,#{host},DIRECT"
  end
  check(file, '登录域名直连', (login_rules - rules).empty?)
  check(file, 'Apple 网段归属', rules.include?('IP-CIDR,17.0.0.0/8,Apple,no-resolve'))
  remote = section_lines(file, 'Remote Rule')
  check(file, 'X 分流', remote.any? { |line| line.end_with?('/Twitter.list,policy=X,tag=X,enabled=true') })
  check(file, '全局代理分流', rules.include?('DOMAIN-SUFFIX,ddgksf2013.top,全局代理') &&
        remote.any? { |line| line.include?('/Proxy.list,policy=全局代理,') })
  direct = remote.select { |line| line.match?(/,\s*policy=DIRECT,/i) }
  check(file, '远程直连清单', direct.map { |line| File.basename(line.partition(',').first) }.sort ==
        %w[ChinaIPs_No_IPv6.list WeChat.list direct.txt] && direct.all? { |line| line.include?('enabled=true') })
  check(file, '未匹配流量走终极清单', rules.grep(/^FINAL,/i) == ['FINAL,🕹️ 终极清单'])
end

def check_loon_plugins(file)
  plugins = section_lines(file, 'Plugin').map { |line| line.split(',', -1).map(&:strip) }
  expected = %w[BlockHTTPDNS SafeRedirect bilibili youtube zhihu spotify TikTok-US TikTok-TW TikTok-JP TikTok-KR]
  names = plugins.map { |url, *_| File.basename(url) }
  check(file, '预置插件清单', names.sort == expected.map { |name| "#{name}.plugin" }.sort)
  plugins.each do |url, *options|
    check(file, '预置插件默认停用', options.grep(/^enabled\s*=/i) == ['enabled=false'])
    next unless File.basename(url).start_with?('TikTok-')

    check(file, 'TikTok 插件策略', options.grep(/^policy\s*=/i) == ['policy=TikTok'])
  end
end

def check_loon(file)
  general = section(file, 'General')
  check(file, 'IPv6 接管和 IPv4 出站', general['ip-mode'] == ['v4-only'] && general['ipv6-vif'] == ['always'])
  check(file, 'STUN 和 UDP', general['disable-stun'] == ['true'] && general['udp-fallback-mode'] == ['REJECT'])
  check(file, '隧道例外', general['bypass-tun'].empty? && general['skip-proxy'].empty?)
  check(file, '节点测速', general['proxy-test-url'] == [CHECK_URL] && general['test-timeout'] == ['3'])
  check(file, 'DoH 和 UDP DNS 接管', general['doh-server'] == [DOH.first] && general['hijack-dns'] == ['*:53'] &&
        %w[dns-server doq-server doh3-server].all? { |key| general[key].empty? })
  check(file, '真实 IP 例外', csv(general, 'real-ip').sort == INI_SYSTEM.sort)
  hosts = section(file, 'Host')
  check(file, 'DoH 初始地址', hosts.delete('dns.alidns.com') == ['"223.5.5.5,223.6.6.6"'])
  check(file, '仅局域网使用系统解析', hosts.keys.sort == INI_LAN.sort && hosts.values.all? { |v| v == ['server:system'] })
  check(file, '本地节点和订阅应留空', section(file, 'Proxy').empty? && section(file, 'Remote Proxy').empty?)
  check_loon_groups(file)
  check_loon_plugins(file)
  check_loon_rules(file)
end

def check_shadowrocket(file)
  general = section(file, 'General')
  check(file, 'IPv6', general['ipv6'] == ['false'])
  check(file, 'DoH', csv(general, 'dns-server') == DOH && general['dns-direct-system'] == ['false'])
  hosts = section(file, 'Host')
  check(file, '真实 IP 例外', csv(general, 'always-real-ip').sort == INI_SYSTEM.sort)
  check(file, '系统解析例外', hosts.select { |_, v| v == ['server:system'] }.keys.sort == INI_SYSTEM.sort)
end

begin
  paths = check_yaml('BoxProxy/Mihomo.yaml', 'https://example.invalid/REPLACE_WITH_SUBSCRIPTION_URL')
  paths += check_yaml('clash/clash.yaml', '')
  check('两份 YAML', '缓存路径唯一性', paths.uniq.size == paths.size)
  check_quantumult('quantumultx/quantumult.conf')
  check_loon('loon/loon.conf')
  check_shadowrocket('shadowrocket/shadowrocket.conf')
  puts '五份主配置的公共设置、BoxProxy 分流及 BoxProxy、Loon 隐私规则检查通过。'
rescue Psych::Exception, KeyError, TypeError, NoMethodError, RegexpError, SystemCallError => e
  abort "无法读取配置或缺少必要字段（#{e.class}）。"
end
