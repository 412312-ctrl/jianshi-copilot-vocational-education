# 匠师 Copilot 面试作品展示 · 设计规范

## ① 画布与安全区
- 画布 1280×720，padding 上下左右各 60px，内容区 1160×600（y 60–660）
- 页眉区 60–84 ｜ 标题区 108–165 ｜ 正文区 189–646 ｜ 页脚区 670–700

## ② 配色（教育培训行业）
- 底色 #FFFFFF ｜ 正文色 #16211C ｜ muted #5A665F
- 主色 #2EC58C ｜ 辅色 #5BEAB4 ｜ 强调色 #0E7A52
- 浅色 #E8F5EF ｜ 分隔色 #CFE9DD ｜ accent_t #1E805B
- 深底 #16211C（仅封面/封底）｜ 满底字 #FFFFFF
- 主色 Hero 页 15–20%，其余页 ≤5%；强调色一页 ≤1 处

## ③ 字体系统
- 中文 Microsoft YaHei（西文 Arial）
- 封面主标 88 ｜ 页面主标 36 ｜ 卡片小标 24 ｜ 正文 18-20 ｜ 锚点数字 88 ｜ 注释 14-16

## ④ 视觉母题
- 内容页标题下 1px 贯通细线（#CFE9DD），仅主标题一处
- 页脚左下品牌署名、右下页码，封面/目录/封底不出现

## ⑤ 配图清单
- 不使用外部图片：以排版、色块、结构化图形表达，保证离线可打开

## 页面规划
| 页 | 标题 | type | role | rhythm | layout | anti_pattern |
|---|---|---|---|---|---|---|
| 01 | 匠师 Copilot 封面 | cover | hero | peak | 大字报式 | 禁图标拼贴 |
| 02 | 目录 | catalog | transition | transition | 经典纵排 | 禁卡片容器 |
| 03 | 职教备课的四个痛点 | content | supporting | valley | 四卡横排 | 禁50:50对分 |
| 04 | 一个懂职教的 Agent | content | hero | peak | 巨型数字+洞察 | 禁等宽卡横排 |
| 05 | 四大功能 | content | supporting | valley | 编号清单 | 禁三栏等分 |
| 06 | 技术架构 | content | supporting | valley | 分层结构 | 禁并列卡片 |
| 07 | 专业内核 | content | supporting | valley | 六项方法论矩阵 | 禁大段文字 |
| 08 | 透明可信的 Agent | content | supporting | valley | 流程链 | 禁等高卡均分 |
| 09 | 三大亮点 | content | supporting | valley | 纵向编号块 | 禁横向三等分 |
| 10 | Q&A 封底 | ending | hero | peak | 金句+落款 | 禁只写"谢谢" |
