# 订阅转换报告

写入订阅 **26** 个数据源（候选 89 个，同站点合并后）。

检测出口：国内出口（代理 socks5h://127.0.0.1:7890），并用 GitHub 海外服务器直连也测了一遍（国内没通过、海外通过的照样采用，排名低一级），见「国内外出口对比」。


## 总览

| 项目 | 数量 |
|---|---|
| 订阅里的源 | 26 |
| 这次实测能播 | 13 |
| 按以前的成绩 / 海外结果算能用 | 6 |
| 能打开但播放没确认 | 2 |
| 这次看不到、也没有近期记录 | 5 |
| 检测失败 | 0 |
| 网页源里分了线路的 | 15 / 26 |
| 和官方订阅重复 | 7 |
| 长期失效、已移出 | 7 |

UA 体检全部通过。

## 需要关注

- **能打开但播放没确认（2）**：动漫KIKU、dalvdm (sbdl.cc)
- **这次看不到、也没有近期的通过记录（5）**：五弹幕 (5DM)、佩可爱动漫 (peko.love)、Anime7 动画线上看、NeoSekai (需要梯子访问)、mutefun (mutedm.com)
- **失败宽限中，再失败会降档（1）**：akianime（连续失败 1 次）

## 本次变化

**新增（1）**

- 动漫共和国 (应该只是个蹭热度的网站)（aniyuan-animeflow-dmghg，dmghg1.com）

**档位变化（4）**

- akianime：1 → 2
- 动漫KIKU：1 → 2
- 9ciyuan (jcydm1.com)：4 → 1
- dalvdm (sbdl.cc)：1 → 2

**换域名（1）**

- baimao (bmdmx.com)：www.bmddm.com → www.bmdmx.com

**线路写法变化（1）**

- 9ciyuan (jcydm1.com)：合并 → 分线路

## 订阅里的源

按档位排序（数字越小，Animeko 越优先）。

| 源 | 档位 | 现状 | 线路 | 官方同站源 |
|---|---|---|---|---|
| 9ciyuan (jcydm1.com) | 1 | ✅ 实测能播 | 3/3 能播 |  |
| AGE | 1 | 这次打不开，3.0 天前实测能播 | 合并 |  |
| Animoe动漫 | 1 | ✅ 实测能播 | 4/4 能播 |  |
| ant (mayi520.org) | 1 | 这次打不开，10.0 天前实测能播 | 合并 |  |
| baimao (bmdmx.com) | 1 | ✅ 实测能播 | 合并 |  |
| Fantuan (acgfta.com) | 1 | ✅ 实测能播 | 合并 |  |
| lzizy | 1 | ✅ 实测能播 | 合并 |  |
| MXdm (880nnn.com) | 1 | ✅ 实测能播 | 合并 |  |
| 大米星球 | 1 | ✅ 实测能播 | 3/4 能播（共 16 条） |  |
| 星之海动漫 | 1 | ✅ 实测能播 | 2/2 能播 |  |
| 月之祠 | 1 | 这次没抓到视频，以前能播（宽限中） | 1/2 能播 |  |
| 西瓜卡通 | 1 | 这次没抓到视频，以前能播（宽限中） | 合并 |  |
| akianime | 2 | 国内出口没通过，海外直连通过 | 2 条（未试播） |  |
| dalvdm (sbdl.cc) | 2 | ❓ 能搜到、能出剧集，没抓到视频地址 | 0/4 能播 |  |
| DM84 (dmbus.cc) | 2 | 国内出口没通过，海外直连通过 | 1 条 |  |
| 动漫KIKU | 2 | ❓ 能搜到、能出剧集，没抓到视频地址 | 合并 |  |
| NeoSekai (需要梯子访问) | 3 | ❔ 这次打不开，没有近期的通过记录 | 合并 |  |
| 五弹幕 (5DM) | 3 | ❔ 这次被拦，没有近期的通过记录 | 分线路 |  |
| 佩可爱动漫 (peko.love) | 3 | ❔ 这次被拦，没有近期的通过记录 | 合并 |  |
| Anime7 动画线上看 | 4 | ❔ 这次打不开，没有近期的通过记录 | 分线路 | Anime7 |
| mifun | 4 | ✅ 实测能播 | 4/4 能播（共 5 条） | MiFun |
| mutefun (mutedm.com) | 4 | ❔ 这次被拦，没有近期的通过记录 | 合并 | 2k动漫 |
| 七色番 | 4 | ✅ 实测能播 | 1/2 能播 | 七色番 |
| 动漫共和国 (应该只是个蹭热度的网站) | 4 | ✅ 实测能播 | 2/3 能播 | 动漫共和国 |
| 次元方舟 | 4 | ✅ 实测能播 | 2/3 能播 | 次元方舟 |
| 路漫漫动漫 | 4 | ✅ 实测能播 | 2/2 能播 | 路漫漫 |

## 与官方订阅的重叠

你同时订阅官方源时，同一个站会出现两次。这次入选的 26 个源里 **7 个**和官方订阅重复，**19 个**是官方没有的（自有独有）。处理方式：`official_dedupe` = `demote`。

| 自有源 | 官方同站源（档位） | 官方检测 | 处理 | 说明 |
|---|---|---|---|---|
| 七色番 | 七色番（T2） | ok | 已降档 | 官方同站源检测通过 |
| Anime7 动画线上看 | Anime7（T3） | unreachable | 已降档 | 官方同站源检测没有结论（unreachable） |
| 次元方舟 | 次元方舟（T2） | blocked | 已降档 | 官方同站源检测没有结论（blocked）；按搜索结果内容认出的镜像站 |
| 动漫共和国(应该只是个蹭热度的网站) | 动漫共和国（T3） | unreachable | 已降档 | 官方同站源检测没有结论（unreachable） |
| mifun | MiFun（T2） | ok | 已降档 | 官方同站源检测通过 |
| 路漫漫动漫 | 路漫漫（T2） | ok | 已降档 | 官方同站源检测通过；按搜索结果内容认出的镜像站 |
| mutefun | 2k动漫（T1） | ok | 已降档 | 官方同站源检测通过 |

## 长期失效、已自动移出订阅

这些站点连续 7 次以上明确检测失败（页面能打开但选不出结果，或直接 404）、之后一次都没通过过，已不写进订阅；它们仍会每次检测，通过一次就自动回到订阅里（只是变成打不开 / 被拦不算）。

| 来源:规则 | 站点 | 连续失败 | 原因 |
|---|---|---|---|
| anibaka:didahd | didahd.xyz | 75 | 返回的不是 JSON |
| anibaka:ezdmw | ezdmw.org | 12 | 请求失败：SSLError |
| anibaka:mgnacg | mgnacg.com | 12 | 返回的不是 JSON |
| anibaka:silisili | silisilifun.com | 95 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| animeflow:gpjda | gpjda.com | 9 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| easybangumi:kazumi-omofun03 | omofun03.top | 16 | 请求失败：SSLError |
| easybangumi:kazumi-ylsp | ylys.cc | 26 | HTTP 523 |

## 国内出口盲区

最终入选的源里，有 8 个这次在国内出口检测不出结论（被拦 / 打不开），不等于站点坏了：

| 候选 | 状态 | 排名依据 |
|---|---|---|
| anibaka:5dm | blocked | 从没检测通过过，没有可沿用的成绩 |
| kazumi:AGE | unreachable | 沿用 3.0 天前通过时的成绩 |
| anibaka:ani_pekolove | blocked | 从没检测通过过，没有可沿用的成绩 |
| anibaka:anime7 | unreachable | 以前通过过，但已超过沿用期限 |
| anibaka:dm84 | unreachable | 以前通过过，但已超过沿用期限 |
| animeflow:neosek | unreachable | 从没检测通过过，没有可沿用的成绩 |
| easybangumi:kazumi-ant | unreachable | 沿用 10.0 天前通过时的成绩 |
| kazumi:mutefun | blocked | 从没检测通过过，没有可沿用的成绩 |

## 同站点取舍

<details><summary>展开查看</summary>

只列有多个来源、需要挑一个的站点。

| 站点 | 最终 id | 采用 | 理由 | 候选（最后修改） |
|---|---|---|---|---|
| 7sefun.top | aniyuan-7sefun | anibaka:7sefun | 更新（2026-12-06） | anibaka:7sefun(2026-12-06)<br>animeflow:7sefun(2026-10-03)<br>kazumi:7sefun(2026-08-10)<br>easybangumi:kazumi-7sefun(2026-10-20) |
| 880nnn.com | aniyuan-mxdm | easybangumi:kazumi-mxdm | 更新（2026-10-20） | easybangumi:kazumi-mxdm(2026-10-20)<br>animeflow:mxdm(2026-10-03) |
| acgfta.com | aniyuan-fantuan | animeflow:fantuan | 更新（2026-12-16） | animeflow:fantuan(2026-12-16)<br>kazumi:Fantuan(2026-12-14) |
| agedm.io | aniyuan-age | kazumi:AGE | 最新的 anibaka:age 自动检测没有结论，改用检测结果更好的（unreachable） | kazumi:AGE(2026-10-28)<br>animeflow:age(2026-10-03)<br>anibaka:age(2026-12-26) |
| anime7.top | aniyuan-anime7 | anibaka:anime7 | 更新（2026-11-15） | anibaka:anime7(2026-11-15)<br>easybangumi:kazumi-anime7(2026-10-20) |
| didahd.xyz | aniyuan-didahd | anibaka:didahd | 更新（2026-12-06） | anibaka:didahd(2026-12-06)<br>animeflow:didahd(2026-10-06) |
| dmbus.cc | aniyuan-dm84 | anibaka:dm84 | 更新（2026-12-20） | anibaka:dm84(2026-12-20)<br>animeflow:dmbus(2026-10-03) |
| ios.mifun.org | aniyuan-ios-mifun | kazumi:mifun | 更新（2026-12-20） | kazumi:mifun(2026-12-20)<br>anibaka:ios_mifun(2026-11-15) |
| lmm21.com | aniyuan-lm6 | anibaka:lm6 | 更新（2026-12-28） | anibaka:lm6(2026-12-28)<br>kazumi:LMM(2026-12-13)<br>animeflow:lmm(2026-12-06) |
| mgnacg.com | aniyuan-mgnacg | anibaka:mgnacg | 更新（2026-12-20） | anibaka:mgnacg(2026-12-20)<br>animeflow:mgnacg(2026-10-03) |
| moonci.com | aniyuan-moonci | animeflow:moonci | 最新的 anibaka:moonci 自动检测没有结论，改用检测结果更好的（ok） | animeflow:moonci(2026-11-02)<br>kazumi:moonci(2026-10-19)<br>anibaka:moonci(2026-12-26) |
| mutedm.com | aniyuan-mutefun | kazumi:mutefun | 更新（2026-10-31） | kazumi:mutefun(2026-10-31)<br>animeflow:mutefun(2026-10-03) |

</details>

## 全部候选

<details><summary>展开查看</summary>

| 来源 | 规则 | 版本 | 修改日期（依据） | 转换 | 自动检测 | 播放 | 采用 | 备注 |
|---|---|---|---|---|---|---|---|---|
| kazumi | 7sefun | 1.3 | 2026-08-10（内容未变） | 有近似 | ok（海外：ok） | ok | 否 | 末尾 text() 已改为取元素全部文本；自动分线路（2 条：七色A线、七色B线）；逐线路播放检测：七色A线=none、七色B线=none；这次没抓到视频、但以前能播的线路暂不降级：七色B线（1/3）；播放检测这次没抓到视频地址（连续 1/3 次），以前能播，暂按能播排名 |
| kazumi | AGE | 1.6 | 2026-10-28（内容未变） | 完整 | unreachable（海外：blocked） | - | 是 | 国内出口检测打不开（连续 3 次），3 天前通过过，暂按上次的成绩排名；优先级自动设为 1（国内出口检测打不开，沿用 3.0 天前通过时的成绩，播放检测：ok）；请求失败：SSLError |
| kazumi | cyfz | 1.1 | 2026-12-14（内容未变） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式 |
| kazumi | dalvdm | 1.2 | 2026-10-15（内容未变） | 完整 | ok（海外：blocked） | none | 是 | 自动分线路（4 条：默认线路、高速线路、高速线路2、超清专线）；逐线路播放检测：默认线路=none、高速线路=none、高速线路2=none、超清专线=none；优先级自动设为 2（检测通过，播放检测：none）；等了 36 秒没有出现视频地址 |
| kazumi | DM84 | 1.5 | 2026-12-13（内容未变） | 无法转换 | - | - | 否 | 章节 XPath 无法转换：并集 / |
| kazumi | Fantuan | 3.0 | 2026-12-14（内容未变） | 完整 | ok（海外：ok） | ok | 否 |  |
| kazumi | giriGiriLove | 2.7 | 2026-11-13（内容未变） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式 |
| kazumi | LMM | 2.7 | 2026-12-13（内容未变） | 完整 | fail（海外：fail） | - | 否 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| kazumi | lzizy | 1.0.2 | 2026-12-21（内容未变） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式 |
| kazumi | mifun | 1.1 | 2026-12-20（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 自动分线路（5 条：畅享云、快看云、特快云、非凡云、柚子云）；逐线路播放检测：畅享云=ok、快看云=ok、特快云=ok、非凡云=none；这次没抓到视频、但以前能播的线路暂不降级：非凡云（1/3）；优先级自动设为 1（检测通过，播放检测：ok）；官方订阅里已有同一个站的源「MiFun」，优先级降到 4（官方同站源检测通过） |
| kazumi | moonci | 1.1 | 2026-10-19（内容未变） | 完整 | ok（海外：ok） | ok | 否 | 自动分线路（3 条：X.1、X.2、X.3）；逐线路播放检测：X.1=none、X.2=none、X.3=none；这次没抓到视频、但以前能播的线路暂不降级：X.1（2/3）；播放检测这次没抓到视频地址（连续 2/3 次），以前能播，暂按能播排名 |
| kazumi | mutefun | 1.6 | 2026-10-31（内容未变） | 完整 | blocked（海外：blocked） | - | 是 | 优先级自动设为 3（检测没有结论（blocked））；官方订阅里已有同一个站的源「2k动漫」，优先级降到 4（官方同站源检测通过）；HTTP 403 |
| kazumi | xzh | 1.0 | 2026-12-07（内容未变） | 无法转换 | - | - | 否 | 章节 XPath 无法转换：并集 / |
| kazumi | zakoway | 1.2 | 2026-12-13（内容未变） | 无法转换 | -（海外：ok） | - | 否 | 从播放页学习 play 失败：播放页没有发出带视频地址的 JSON 接口请求（共抓到 13 个 XHR/fetch；视频地址可能在页面 HTML / iframe 里，或需要登录 / 点击）；抓到的请求：GET https://zakoway.com/api/stats/online；GET https://zakoway.com/api/site/highlights；GET https://zakoway.com/api/stats/mappings/400602；GET https://zakoway.com/api/site/config；POST https://zakoway.com/api/stats/ping；GET https://data.zakoway.com/oped/400602.txt；json-api 数据源必须有 play（取视频地址的请求）：Kazumi 规则里没有，官方订阅里没有同一接口的源，也没能从播放页学出来，没法自动补 |
| anibaka | 7sefun | rev 11 | 2026-12-06（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 自动分线路（2 条：七色A线、七色B线）；逐线路播放检测：七色A线=none、七色B线=ok；优先级自动设为 1（检测通过，播放检测：ok）；官方订阅里已有同一个站的源「七色番」，优先级降到 4（官方同站源检测通过） |
| anibaka | cyfz | rev 11 | 2026-12-20（内容未变） | 完整 | ok（海外：blocked） | ok | 是 | 逐线路播放检测：次元番B=ok、次元番C=none、次元番G=ok；优先级自动设为 1（检测通过，播放检测：ok）；官方订阅里已有同一个站的源「次元方舟」，优先级降到 4（官方同站源检测没有结论（blocked）） |
| anibaka | 5dm | rev 2 | 2026-12-26（内容未变） | 完整 | blocked（海外：blocked） | - | 是 | 优先级自动设为 3（检测没有结论（blocked））；HTTP 403 |
| anibaka | ani_pekolove | rev 10 | 2026-11-15（内容未变） | 有近似 | blocked（海外：blocked） | - | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；XPath 里按文字过滤的条件（contains(text(), ..)）转不了，已去掉，可能多选到非剧集链接；AniBaka 规则没有线路名，所有线路合并为一条；AniBaka 播放步骤不是嗅探（fetch/query/regex/replace/select/setMediaHeaders/setVar），已改成 WebView 嗅探，请在 Animeko 里试播确认；优先级自动设为 3（检测没有结论（blocked））；搜索页出现验证码/环境检查（验证码 / 环境检查，Animeko 会弹验证浏览器让用户通过） |
| anibaka | lm6 | rev 9 | 2026-12-28（内容未变） | 有近似 | ok（海外：ok） | ok | 是 | AniBaka 播放步骤用了 crypto 取直链；Animeko 只能靠 WebView 嗅探，可能拿不到视频；逐线路播放检测：dev云播=ok、聚合线路=ok；和 kazumi:LMM 是镜像站（搜索结果的条目 id 和名称一致），合并为一个；优先级自动设为 1（检测通过，播放检测：ok）；官方订阅里已有同一个站的源「路漫漫」，优先级降到 4（官方同站源检测通过） |
| anibaka | aniwatch | rev 6 | 2026-12-06（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：jsonEpisodes, regex, replace）；无法转换，已跳过 |
| anibaka | akianime | rev 11 | 2026-12-20（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | animoe | rev 5 | 2026-11-01（内容未变） | 有近似 | ok（海外：blocked） | ok | 是 | AniBaka 播放步骤不是嗅探（playerAaaa/regex），已改成 WebView 嗅探，请在 Animeko 里试播确认；逐线路播放检测：字幕组=ok、动画疯=none、BiliBili国际=ok、其他=ok；这次没抓到视频、但以前能播的线路暂不降级：动画疯（1/3）；优先级自动设为 1（检测通过，播放检测：ok） |
| anibaka | tvtfun | rev 16 | 2026-12-06（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：fetch, jsonEpisodes, regex）；无法转换，已跳过 |
| anibaka | ios_mifun | rev 9 | 2026-11-15（内容未变） | 完整 | ok（海外：ok） | ok | 否 | 逐线路播放检测：快看云=ok、特快云=ok、非凡云=ok、柚子云=ok |
| anibaka | agekkkk | rev 4 | 2026-12-06（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | didahd | rev 8 | 2026-12-06（内容未变） | 有近似 | fail（海外：fail）（已剔除） | - | 是 | AniBaka 播放步骤用了 maccmsVerify 取直链；Animeko 只能靠 WebView 嗅探，可能拿不到视频；返回的不是 JSON |
| anibaka | anime7 | rev 6 | 2026-11-15（内容未变） | 有近似 | unreachable（海外：unreachable） | - | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；优先级自动设为 3（检测没有结论（unreachable））；官方订阅里已有同一个站的源「Anime7」，优先级降到 4（官方同站源检测没有结论（unreachable））；HTTP 500 |
| anibaka | hanimeone | rev 7 | 2026-11-01（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：jsonEpisodes, template）；无法转换，已跳过 |
| anibaka | girigirilove | rev 6 | 2026-12-26（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：fetch, maccmsApiEpisodes, regex）；无法转换，已跳过 |
| anibaka | girigirilove_beta | rev 3 | 2026-12-26（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：fetch, maccmsApiEpisodes, regex）；无法转换，已跳过 |
| anibaka | xifanacg | rev 6 | 2026-12-06（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | age | rev 8 | 2026-12-26（内容未变） | 有近似 | unreachable（海外：blocked） | - | 否 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；同站其它来源提供了 2 个结果选择器，检测时一并比较；请求失败：SSLError |
| anibaka | xigua | rev 10 | 2026-12-06（内容未变） | 有近似 | ok（海外：ok） | ok | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；AniBaka 播放步骤不是嗅探（json/query/regex/replace），已改成 WebView 嗅探，请在 Animeko 里试播确认；播放检测这次没抓到视频地址（连续 2/3 次），以前能播，暂按能播排名；优先级自动设为 1（检测通过，播放检测：ok） |
| anibaka | 2kdm | rev 10 | 2026-12-20（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | huazidm | rev 6 | 2026-12-20（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：fetch, jsonEpisodes, regex, replace, setVar）；无法转换，已跳过 |
| anibaka | dmhy | rev 5 | 2026-11-01（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | mikan | rev 6 | 2026-11-01（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | dm84 | rev 4 | 2026-12-20（内容未变） | 有近似 | unreachable（海外：ok） | - | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；AniBaka 播放步骤不是嗅探（fetch/json/regex/replace/select/setMediaHeaders/setVar/template），已改成 WebView 嗅探，请在 Animeko 里试播确认；同站其它来源提供了 1 个结果选择器，检测时一并比较；国内出口检测unreachable，但 GitHub 海外直连通过，照样采用（排名低一级）；优先级自动设为 2（国内出口unreachable，GitHub 海外直连通过，照样采用（排名低一级））；请求失败：SSLError |
| anibaka | fsdm02 | rev 8 | 2026-12-28（内容未变） | 无法转换 | - | - | 否 | 搜索步骤无法转换（POST/JSON 接口、磁力站、需要嗅探搜索页等）；无法转换，已跳过 |
| anibaka | mgnacg | rev 3 | 2026-12-20（内容未变） | 有近似 | fail（海外：fail）（已剔除） | - | 是 | AniBaka 播放步骤用了 playerDecrypt 取直链；Animeko 只能靠 WebView 嗅探，可能拿不到视频；返回的不是 JSON |
| anibaka | moonci | rev 8 | 2026-12-26（内容未变） | 有近似 | ok（海外：ok） | none | 否 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；AniBaka 播放步骤用了 crypto 取直链；Animeko 只能靠 WebView 嗅探，可能拿不到视频；同站其它来源提供了 1 个结果选择器，检测时一并比较；等了 36 秒没有出现视频地址 |
| anibaka | silisili | rev 2 | 2026-11-01（内容未变） | 有近似 | fail（海外：fail）（已剔除） | - | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；AniBaka 播放步骤用了 crypto 取直链；Animeko 只能靠 WebView 嗅探，可能拿不到视频；搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| anibaka | ezdmw | rev 5 | 2026-11-01（内容未变） | 有近似 | unreachable（海外：unreachable）（已剔除） | - | 是 | searchList 没有 detailPattern，条目里的所有链接都会被当作结果（已启用 preferShorterName）；AniBaka 规则没有线路名，所有线路合并为一条；AniBaka 播放步骤不是嗅探（fetch/query/regex/select/setMediaHeaders/videoUrl），已改成 WebView 嗅探，请在 Animeko 里试播确认；优先级自动设为 3（检测没有结论（unreachable））；请求失败：SSLError |
| anibaka | xzhacg | rev 3 | 2026-12-26（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 逐线路播放检测：线路 X.=ok、X.=ok；优先级自动设为 1（检测通过，播放检测：ok） |
| anibaka | bangumi_nl | rev 2 | 2026-12-20（内容未变） | 无法转换 | - | - | 否 | 章节步骤无法转换（需要 episodes 操作，实际是：fetch, jsonEpisodes, replace）；无法转换，已跳过 |
| easybangumi | Jellyfin_v1.8_lib7 | 1.7 | 2025-10-12（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | age | 1.0 | 2026-07-15（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | girigirilove-beta | 1.0 | 2026-10-14（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | girigirilove-v2 | 1.6 | 2026-10-25（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | girigirilove | 1.5 | 2026-07-15（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | kazumi-7sefun | 1.2.1 | 2026-10-20（内容未变） | 有近似 | ok（海外：ok） | none | 否 | 末尾 text() 已改为取元素全部文本；等了 36 秒没有出现视频地址 |
| easybangumi | kazumi-9ciyuan | 1.3.1 | 2026-10-20（内容未变） | 完整 | ok（海外：blocked） | ok | 是 | 已自动修复选择器：搜索选择器改为 .module-card-item-title a[href*='/vod/']（命中 3/3）；剧集选择器改为 #panel1 a（30 集）；自动分线路（3 条：囧动漫、线路4、线路3）；逐线路播放检测：囧动漫=ok、线路4=ok、线路3=none；这次没抓到视频、但以前能播的线路暂不降级：线路3（1/3）；优先级自动设为 1（检测通过，播放检测：ok） |
| easybangumi | kazumi-anime7 | 1.0.1 | 2026-10-20（内容未变） | 完整 | unreachable（海外：unreachable） | - | 否 | HTTP 500 |
| easybangumi | kazumi-ant | 0.0.3 | 2026-10-20（内容未变） | 完整 | unreachable（海外：unreachable） | - | 是 | 国内出口检测打不开（连续 11 次），10 天前通过过，暂按上次的成绩排名；优先级自动设为 1（国内出口检测打不开，沿用 10.0 天前通过时的成绩，播放检测：ok）；请求失败：SSLError |
| easybangumi | kazumi-baimao | 1.0.1 | 2026-10-20（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 域名已跳转，改用新域名 https://www.bmdmx.com（原 https://www.baimaodm.com）；优先级自动设为 1（检测通过，播放检测：ok） |
| easybangumi | kazumi-gpjda | 1.0 | 2026-07-10（内容未变） | 无法转换 | - | - | 否 | 规则使用 POST 搜索，Animeko 的 Web 数据源不支持 |
| easybangumi | kazumi-lmm | 2.2 | 2026-10-14（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | kazumi-mifun | 1.1.1 | 2026-10-20（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | kazumi-mxdm | 2.3.1 | 2026-10-20（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 域名已跳转，改用新域名 https://www.880nnn.com（原 https://www.dcc3.com）；优先级自动设为 1（检测通过，播放检测：ok） |
| easybangumi | kazumi-omofun03 | 1.1 | 2026-07-27（内容未变） | 完整 | unreachable（海外：unreachable）（已剔除） | - | 是 | 优先级自动设为 3（检测没有结论（unreachable））；请求失败：SSLError |
| easybangumi | kazumi-sorani | 1.0 | 2026-07-27（内容未变） | 无法转换 | - | - | 否 | 接口型，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | kazumi-tvtfun | 1.1 | 2026-07-27（内容未变） | 无法转换 | - | - | 否 | 接口型，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | kazumi-ylsp | 1.1 | 2026-07-27（内容未变） | 完整 | unreachable（海外：unreachable）（已剔除） | - | 是 | 优先级自动设为 3（检测没有结论（unreachable））；HTTP 523 |
| easybangumi | le | 1.0 | 2025-10-19（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | omofun | 1.3 | 2025-10-19（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | xifandm | 1.1 | 2026-07-15（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| easybangumi | yhw | 1.0 | 2025-10-11（内容未变） | 无法转换 | - | - | 否 | 手写 JS 逻辑，没有可提取的 Kazumi 规则常量（缺 SEARCH_URL/SEARCH_LIST_XPATH） |
| animeflow | zakoway | 1.0.0 | 2026-12-31（首次记录） | 无法转换 | - | - | 否 | 章节接口里没有找到条目 id 参数；无法转换，已跳过 |
| animeflow | cyfz | 1.0.0 | 2026-12-30（首次记录） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式；无法转换，已跳过 |
| animeflow | xfdmnext | 1.2.0 | 2026-12-30（首次记录） | 无法转换 | - | - | 否 | 章节接口里没有找到条目 id 参数；无法转换，已跳过 |
| animeflow | lzizy | 1.0.1 | 2026-12-18（内容未变） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式；无法转换，已跳过 |
| animeflow | neosek | 1.0.1 | 2026-12-18（内容未变） | 完整 | unreachable（海外：fail） | - | 是 | 优先级自动设为 3（检测没有结论（unreachable））；请求失败：SSLError |
| animeflow | dmxq | 1.0.0 | 2026-12-18（内容未变） | 完整 | ok（海外：unreachable） | ok | 是 | 自动分线路（16 条：极速蓝光-b、极速蓝光-R、极速蓝光、超清线路-dy、极速蓝光-f、极速蓝光-s、超清线路、备用线路4、超清线路2、超清线路3、超清线路1、极速蓝光- js、极速蓝光-j、极速蓝光- M、超清线路4、超清线路-mz）；逐线路播放检测：极速蓝光-b=ok、极速蓝光-R=none、极速蓝光=none、超清线路-dy=none；这次没抓到视频、但以前能播的线路暂不降级：极速蓝光（1/3）、超清线路-dy（1/3）；优先级自动设为 1（检测通过，播放检测：ok） |
| animeflow | fantuan | 1.0.0 | 2026-12-16（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 优先级自动设为 1（检测通过，播放检测：ok） |
| animeflow | lmm | 1.0.1 | 2026-12-06（内容未变） | 完整 | fail（海外：fail） | - | 否 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| animeflow | dmghg | 1.0.4 | 2026-12-06（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 已自动修复选择器：搜索选择器改为 .module-card-item-title a[href*='/vod/']（命中 3/3）；剧集选择器改为 #panel1 a（84 集）；自动分线路（3 条：副线、备用线、切片4K）；逐线路播放检测：副线=none、备用线=ok、切片4K=ok；优先级自动设为 1（检测通过，播放检测：ok）；官方订阅里已有同一个站的源「动漫共和国」，优先级降到 4（官方同站源检测没有结论（unreachable）） |
| animeflow | akianime | 1.0.0 | 2026-11-02（内容未变） | 完整 | fail（海外：ok） | - | 是 | 国内出口检测fail，但 GitHub 海外直连通过，照样采用（排名低一级）；自动分线路（2 条：超高画三线、中画-不要相信视频里的广告）；自动检测未通过（连续 1/2 次），以前通过过，暂不降级、不加警告；优先级自动设为 2（国内出口fail，GitHub 海外直连通过，照样采用（排名低一级））；详情页选择器没有选中剧集（https://www.akianime.cc/bgmsearch/-----%E6%96%8B%E8%97%A4%E5%9C%AD%E4%B8%80%E9%83%8E--------.html）（自动修复也失败：在真实详情页上没找到合适的剧集列表选择器） |
| animeflow | moonci | 1.0.0 | 2026-11-02（内容未变） | 完整 | ok（海外：ok） | ok | 是 | 自动分线路（2 条：X.3、X.4）；第一次打不开，整轮测完后补测通过；逐线路播放检测：X.3=none、X.4=none；这次没抓到视频、但以前能播的线路暂不降级：X.4（1/3）；播放检测这次没抓到视频地址（连续 1/3 次），以前能播，暂按能播排名；优先级自动设为 1（检测通过，播放检测：ok） |
| animeflow | girigiri | 1.2.1 | 2026-10-25（内容未变） | 无法转换 | - | - | 否 | 章节接口格式是 delimited（分隔字符串等），Animeko 的 json-api 没有对应的解析方式；无法转换，已跳过 |
| animeflow | didahd | 1.0.0 | 2026-10-06（内容未变） | 完整 | fail（海外：fail） | - | 否 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| animeflow | mxdm | 1.0.0 | 2026-10-03（内容未变） | 完整 | ok（海外：ok） | ok | 否 | 域名已跳转，改用新域名 https://www.880nnn.com（原 https://www.dcc3.com） |
| animeflow | 7sefun | 1.0.4 | 2026-10-03（内容未变） | 有近似 | ok（海外：ok） | ok | 否 | 末尾 text() 已改为取元素全部文本；自动分线路（2 条：七色A线、七色B线）；逐线路播放检测：七色A线=none、七色B线=ok |
| animeflow | gpjda | 1.0.0 | 2026-10-03（内容未变） | 完整 | fail（海外：fail）（已剔除） | - | 是 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| animeflow | yishijie | 1.0.0 | 2026-10-03（内容未变） | 完整 | ok（海外：ok） | none | 是 | 已自动修复选择器：搜索选择器改为 h4 a[href*='/vod/']（命中 1/1）；剧集选择器改为 .content_playlist a（12 集）；优先级自动设为 2（检测通过，播放检测：none）；等了 21 秒没有出现视频地址 |
| animeflow | dmbus | 1.0.1 | 2026-10-03（内容未变） | 完整 | unreachable（海外：ok） | - | 否 | 国内出口检测unreachable，但 GitHub 海外直连通过，照样采用（排名低一级）；请求失败：SSLError |
| animeflow | mgnacg | 1.0.1 | 2026-10-03（内容未变） | 完整 | fail（海外：fail） | - | 否 | 搜索页能打开，但选择器没有选中任何结果（自动修复也失败：在真实搜索页上没找到合适的结果链接选择器） |
| animeflow | mutefun | 1.0.2 | 2026-10-03（内容未变） | 完整 | blocked（海外：blocked） | - | 否 | 搜索页出现验证码/环境检查（网站防火墙的点击/滑块验证，Animeko 会弹验证浏览器让用户通过） |
| animeflow | age | 1.0.0 | 2026-10-03（内容未变） | 完整 | unreachable（海外：blocked） | - | 否 | 请求失败：SSLError |
| learned | lzizy | auto | 2026-12-31（自动学习） | 有近似 | ok（海外：ok） | ok | 是 | 自动学习：搜索 a[href*='/detail/']（命中 3/23），剧集 .playlist a（30 集），在国内出口学到（沿用上次学到的规则）；优先级自动设为 1（检测通过，播放检测：ok） |

</details>

## 国内外出口对比

<details><summary>展开查看</summary>

同一批候选分别用国内出口（代理）和 GitHub 海外服务器直连各测了一遍；表中「自动检测」列括号里是海外直连的结果。国内出口通过的按国内成绩排名；国内没通过、只有海外直连通过的也照样采用，只是排名和分档低一级。

| 国内 / 海外 | 个数 |
|---|---|
| 两边都通过 | 20 |
| 只有国内通过 | 5 |
| 只有海外通过 | 3 |
| 两边都没通过 | 22 |

| 候选 | 国内 | 海外 | 说明 | 入选 |
|---|---|---|---|---|
| anibaka:dm84 | unreachable | ok | 海外通过、国内出口没通过：已按海外直连的结果采用（排名低一级）；可能是代理线路问题，也可能站点限制国内访问，值得留意 | 是 |
| animeflow:akianime | fail | ok | 海外通过、国内出口没通过：已按海外直连的结果采用（排名低一级）；可能是代理线路问题，也可能站点限制国内访问，值得留意 | 是 |
| animeflow:neosek | unreachable | fail | 两边都没通过，但原因不同 | 是 |
| kazumi:AGE | unreachable | blocked | 两边都没通过，但原因不同 | 是 |
| anibaka:animoe | ok | blocked | 国内通过、海外被拦（海外服务器常被站点拦，符合预期） | 是 |
| anibaka:cyfz | ok | blocked | 国内通过、海外被拦（海外服务器常被站点拦，符合预期） | 是 |
| animeflow:dmxq | ok | unreachable | 国内通过、海外打不开 | 是 |
| easybangumi:kazumi-9ciyuan | ok | blocked | 国内通过、海外被拦（海外服务器常被站点拦，符合预期） | 是 |
| kazumi:dalvdm | ok | blocked | 国内通过、海外被拦（海外服务器常被站点拦，符合预期） | 是 |
| anibaka:age | unreachable | blocked | 两边都没通过，但原因不同 | 否 |
| animeflow:age | unreachable | blocked | 两边都没通过，但原因不同 | 否 |
| animeflow:dmbus | unreachable | ok | 海外通过、国内出口没通过：已按海外直连的结果采用（排名低一级）；可能是代理线路问题，也可能站点限制国内访问，值得留意 | 否 |

</details>

## UA 体检

<details><summary>展开查看</summary>

| 检查项 | 结果 | 说明 |
|---|---|---|
| requests 的 UA 与统一 UA 一致 | 通过 | 发出：Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/161.0.0.0 Safari/537.36 |
| 浏览器的 UA 与统一 UA 一致 | 通过 | 发出：Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/161.0.0.0 Safari/537.36 |
| 浏览器的客户端提示（Sec-CH-UA）版本与 UA 一致 | 通过 | UA 写 Chrome/161，Sec-CH-UA 写 "Chromium";v="161", "Google Chrome";v="161", "Not_A Brand";v="24" |
| 浏览器没有暴露 HeadlessChrome 品牌 | 通过 | "Chromium";v="161", "Google Chrome";v="161", "Not_A Brand";v="24" |

</details>

## 站点图标

<details><summary>展开查看</summary>

18 个没变；下面只列有变化或没取到的。

| 源 | 结果 | 说明 |
|---|---|---|
| aniyuan-animeflow-akianime | 没取到（保留原地址） | 试了 3 个候选地址都不是可用的图片，保留原来的 iconUrl |
| aniyuan-ant | 沿用上次 | 这次没取到，沿用上次存的图标（试了 1 个候选地址都不是可用的图片） |
| aniyuan-cyfz | 没取到（保留原地址） | 试了 2 个候选地址都不是可用的图片，保留原来的 iconUrl |
| aniyuan-dm84 | 沿用上次 | 这次没取到，沿用上次存的图标（试了 1 个候选地址都不是可用的图片） |
| aniyuan-fantuan | 沿用上次 | 这次没取到，沿用上次存的图标（这次只取到比上次小的图） |
| aniyuan-ios-mifun | 没取到（保留原地址） | 试了 2 个候选地址都不是可用的图片，保留原来的 iconUrl |
| aniyuan-mutefun | 没取到（保留原地址） | 试了 2 个候选地址都不是可用的图片，保留原来的 iconUrl |
| aniyuan-animeflow-dmghg | 新存 | https://dmghg1.com/upload/mxprocms/20260122-1/f24134dbcd82032b474c2915663c698a.jpg（256×256） |

</details>
