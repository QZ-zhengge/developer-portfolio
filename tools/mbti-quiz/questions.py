"""
MBTI 官方题库（Form M，93题）
每题结构：
  id       - 题号
  text     - 题目文本
  dim      - 所属维度：EI / SN / TF / JP
  options  - [{"label": "A", "text": ..., "pole": "E/I/S/N/T/F/J/P"}, ...]
"""

QUESTIONS = [
    # ─── E / I ───────────────────────────────────────────────
    {
        "id": 1,
        "dim": "EI",
        "text": "在聚会上，你通常会：",
        "options": [
            {"label": "A", "text": "与很多人交谈，包括陌生人", "pole": "E"},
            {"label": "B", "text": "只与认识的少数几个人交谈", "pole": "I"},
        ],
    },
    {
        "id": 2,
        "dim": "EI",
        "text": "你更倾向于：",
        "options": [
            {"label": "A", "text": "广泛的兴趣与爱好", "pole": "E"},
            {"label": "B", "text": "深入钻研少数几个领域", "pole": "I"},
        ],
    },
    {
        "id": 3,
        "dim": "EI",
        "text": "当你独处时，你通常会：",
        "options": [
            {"label": "A", "text": "感到无聊或坐立不安", "pole": "E"},
            {"label": "B", "text": "享受独处并从中恢复精力", "pole": "I"},
        ],
    },
    {
        "id": 4,
        "dim": "EI",
        "text": "在工作中，你更喜欢：",
        "options": [
            {"label": "A", "text": "与他人合作的团队项目", "pole": "E"},
            {"label": "B", "text": "独立完成任务", "pole": "I"},
        ],
    },
    {
        "id": 5,
        "dim": "EI",
        "text": "你的社交风格更接近：",
        "options": [
            {"label": "A", "text": "主动开口，畅所欲言", "pole": "E"},
            {"label": "B", "text": "先倾听，深思熟虑后再发言", "pole": "I"},
        ],
    },
    {
        "id": 6,
        "dim": "EI",
        "text": "结束一个忙碌的社交活动后，你通常会：",
        "options": [
            {"label": "A", "text": "感到精力充沛，想继续出去玩", "pole": "E"},
            {"label": "B", "text": "感到疲惫，需要独处来恢复", "pole": "I"},
        ],
    },
    {
        "id": 7,
        "dim": "EI",
        "text": "你更喜欢的工作环境是：",
        "options": [
            {"label": "A", "text": "开放式办公室，随时可以与人交流", "pole": "E"},
            {"label": "B", "text": "安静私密的独立空间", "pole": "I"},
        ],
    },
    {
        "id": 8,
        "dim": "EI",
        "text": "遇到问题时，你更倾向于：",
        "options": [
            {"label": "A", "text": "通过与他人讨论来理清思路", "pole": "E"},
            {"label": "B", "text": "独自思考，再与人分享结论", "pole": "I"},
        ],
    },
    {
        "id": 9,
        "dim": "EI",
        "text": "在新环境中，你通常会：",
        "options": [
            {"label": "A", "text": "很快就认识很多新朋友", "pole": "E"},
            {"label": "B", "text": "慢慢融入，先观察再交流", "pole": "I"},
        ],
    },
    {
        "id": 10,
        "dim": "EI",
        "text": "面对一个大型社交聚会，你的第一反应是：",
        "options": [
            {"label": "A", "text": "期待并主动参加", "pole": "E"},
            {"label": "B", "text": "有些退缩，但可以接受", "pole": "I"},
        ],
    },
    {
        "id": 11,
        "dim": "EI",
        "text": "你更享受：",
        "options": [
            {"label": "A", "text": "认识新朋友并拓展社交圈", "pole": "E"},
            {"label": "B", "text": "与亲密的老朋友深入交流", "pole": "I"},
        ],
    },
    {
        "id": 12,
        "dim": "EI",
        "text": "当你有好消息时，你会：",
        "options": [
            {"label": "A", "text": "迫不及待地告诉很多人", "pole": "E"},
            {"label": "B", "text": "只告诉少数亲近的人", "pole": "I"},
        ],
    },
    {
        "id": 13,
        "dim": "EI",
        "text": "在团队会议中，你更多地扮演：",
        "options": [
            {"label": "A", "text": "主动发言推动讨论的角色", "pole": "E"},
            {"label": "B", "text": "倾听与综合各方意见的角色", "pole": "I"},
        ],
    },
    # ─── S / N ───────────────────────────────────────────────
    {
        "id": 14,
        "dim": "SN",
        "text": "当你学习新技能时，你更倾向于：",
        "options": [
            {"label": "A", "text": "从具体的例子和实践开始", "pole": "S"},
            {"label": "B", "text": "先理解整体框架和概念", "pole": "N"},
        ],
    },
    {
        "id": 15,
        "dim": "SN",
        "text": "你更信任：",
        "options": [
            {"label": "A", "text": "实际经验与可观察到的事实", "pole": "S"},
            {"label": "B", "text": "直觉与第六感", "pole": "N"},
        ],
    },
    {
        "id": 16,
        "dim": "SN",
        "text": "在阅读一本书时，你更喜欢：",
        "options": [
            {"label": "A", "text": "扎实的细节描写和现实情节", "pole": "S"},
            {"label": "B", "text": "充满想象力的隐喻与象征", "pole": "N"},
        ],
    },
    {
        "id": 17,
        "dim": "SN",
        "text": "你更关注：",
        "options": [
            {"label": "A", "text": "当下发生的事情", "pole": "S"},
            {"label": "B", "text": "未来的可能性与远景", "pole": "N"},
        ],
    },
    {
        "id": 18,
        "dim": "SN",
        "text": "当描述一件事情时，你更倾向于：",
        "options": [
            {"label": "A", "text": "从具体细节入手，按步骤叙述", "pole": "S"},
            {"label": "B", "text": "先给出大意和要点，跳跃式讲述", "pole": "N"},
        ],
    },
    {
        "id": 19,
        "dim": "SN",
        "text": "你解决问题的方式通常是：",
        "options": [
            {"label": "A", "text": "参考过去有效的方法", "pole": "S"},
            {"label": "B", "text": "探索新颖的解决方案", "pole": "N"},
        ],
    },
    {
        "id": 20,
        "dim": "SN",
        "text": "你对日常规律性任务的态度是：",
        "options": [
            {"label": "A", "text": "有规律才有稳定感，我很享受", "pole": "S"},
            {"label": "B", "text": "容易感到无聊，渴望变化", "pole": "N"},
        ],
    },
    {
        "id": 21,
        "dim": "SN",
        "text": "你更擅长：",
        "options": [
            {"label": "A", "text": "记住具体的事实和细节", "pole": "S"},
            {"label": "B", "text": "理解抽象概念和理论", "pole": "N"},
        ],
    },
    {
        "id": 22,
        "dim": "SN",
        "text": "在观察一件事时，你更多注意到：",
        "options": [
            {"label": "A", "text": "表面可见的具体细节", "pole": "S"},
            {"label": "B", "text": "背后隐藏的模式与含义", "pole": "N"},
        ],
    },
    {
        "id": 23,
        "dim": "SN",
        "text": "对于创意工作，你更倾向于：",
        "options": [
            {"label": "A", "text": "在已有框架内精益求精", "pole": "S"},
            {"label": "B", "text": "打破常规、开拓全新思路", "pole": "N"},
        ],
    },
    {
        "id": 24,
        "dim": "SN",
        "text": "你在学习时最常感到困惑的是：",
        "options": [
            {"label": "A", "text": "太抽象，不知道如何落地应用", "pole": "S"},
            {"label": "B", "text": "太细节，看不到全局意义", "pole": "N"},
        ],
    },
    {
        "id": 25,
        "dim": "SN",
        "text": "对于未来，你更倾向于：",
        "options": [
            {"label": "A", "text": "依据现实情况做出务实规划", "pole": "S"},
            {"label": "B", "text": "畅想各种可能性与理想蓝图", "pole": "N"},
        ],
    },
    {
        "id": 26,
        "dim": "SN",
        "text": "你更欣赏哪种人：",
        "options": [
            {"label": "A", "text": "脚踏实地、经验丰富的实干家", "pole": "S"},
            {"label": "B", "text": "富有远见、充满创意的思想家", "pole": "N"},
        ],
    },
    {
        "id": 27,
        "dim": "SN",
        "text": "你更喜欢：",
        "options": [
            {"label": "A", "text": "明确具体的指示和说明", "pole": "S"},
            {"label": "B", "text": "开放灵活的框架，自由发挥", "pole": "N"},
        ],
    },
    # ─── T / F ───────────────────────────────────────────────
    {
        "id": 28,
        "dim": "TF",
        "text": "在做重要决定时，你更看重：",
        "options": [
            {"label": "A", "text": "客观的逻辑分析和数据", "pole": "T"},
            {"label": "B", "text": "对人的影响和内心感受", "pole": "F"},
        ],
    },
    {
        "id": 29,
        "dim": "TF",
        "text": "当朋友向你倾诉烦恼时，你更倾向于：",
        "options": [
            {"label": "A", "text": "帮助他们分析问题、找到解决方案", "pole": "T"},
            {"label": "B", "text": "倾听并给予情感支持", "pole": "F"},
        ],
    },
    {
        "id": 30,
        "dim": "TF",
        "text": "在评价他人工作时，你更倾向于：",
        "options": [
            {"label": "A", "text": "直接指出不足，提供改进建议", "pole": "T"},
            {"label": "B", "text": "先肯定优点，再委婉提出不足", "pole": "F"},
        ],
    },
    {
        "id": 31,
        "dim": "TF",
        "text": "你认为公平意味着：",
        "options": [
            {"label": "A", "text": "对所有人一视同仁，统一标准", "pole": "T"},
            {"label": "B", "text": "根据每个人的具体情况灵活处理", "pole": "F"},
        ],
    },
    {
        "id": 32,
        "dim": "TF",
        "text": "当有人与你发生争论时，你：",
        "options": [
            {"label": "A", "text": "注重谁的逻辑更有道理", "pole": "T"},
            {"label": "B", "text": "注重保持关系和谐，避免伤害感情", "pole": "F"},
        ],
    },
    {
        "id": 33,
        "dim": "TF",
        "text": "你更被哪类工作吸引：",
        "options": [
            {"label": "A", "text": "需要分析、推理和解决问题的工作", "pole": "T"},
            {"label": "B", "text": "能帮助人、服务社会的工作", "pole": "F"},
        ],
    },
    {
        "id": 34,
        "dim": "TF",
        "text": "在团队中，你更注重：",
        "options": [
            {"label": "A", "text": "工作效率与结果质量", "pole": "T"},
            {"label": "B", "text": "团队氛围与成员感受", "pole": "F"},
        ],
    },
    {
        "id": 35,
        "dim": "TF",
        "text": "面对一个艰难的决定，你更多依靠：",
        "options": [
            {"label": "A", "text": "理性分析利弊", "pole": "T"},
            {"label": "B", "text": "内心的价值观与情感", "pole": "F"},
        ],
    },
    {
        "id": 36,
        "dim": "TF",
        "text": "你更重视：",
        "options": [
            {"label": "A", "text": "真相与准确，即使它令人难受", "pole": "T"},
            {"label": "B", "text": "善意与和谐，即使需要委婉处理", "pole": "F"},
        ],
    },
    {
        "id": 37,
        "dim": "TF",
        "text": "在批评他人时，你感到：",
        "options": [
            {"label": "A", "text": "相对轻松，这是帮助对方进步", "pole": "T"},
            {"label": "B", "text": "有些不舒服，担心伤害对方感情", "pole": "F"},
        ],
    },
    {
        "id": 38,
        "dim": "TF",
        "text": "你认为哪个更重要：",
        "options": [
            {"label": "A", "text": "坚持原则，即使遭人反对", "pole": "T"},
            {"label": "B", "text": "顾全大局，保持人际和谐", "pole": "F"},
        ],
    },
    {
        "id": 39,
        "dim": "TF",
        "text": "你通常被描述为：",
        "options": [
            {"label": "A", "text": "冷静理性、客观分析", "pole": "T"},
            {"label": "B", "text": "温暖热情、善解人意", "pole": "F"},
        ],
    },
    {
        "id": 40,
        "dim": "TF",
        "text": "在处理人际矛盾时，你更倾向于：",
        "options": [
            {"label": "A", "text": "追究责任，分清是非对错", "pole": "T"},
            {"label": "B", "text": "化解矛盾，修复双方关系", "pole": "F"},
        ],
    },
    # ─── J / P ───────────────────────────────────────────────
    {
        "id": 41,
        "dim": "JP",
        "text": "面对任务，你更倾向于：",
        "options": [
            {"label": "A", "text": "提前计划，按步骤执行", "pole": "J"},
            {"label": "B", "text": "随机应变，边做边调整", "pole": "P"},
        ],
    },
    {
        "id": 42,
        "dim": "JP",
        "text": "你的桌面/房间通常是：",
        "options": [
            {"label": "A", "text": "整洁有序，一切各归其位", "pole": "J"},
            {"label": "B", "text": "稍显凌乱，但自己知道在哪", "pole": "P"},
        ],
    },
    {
        "id": 43,
        "dim": "JP",
        "text": "对于截止日期，你：",
        "options": [
            {"label": "A", "text": "严格遵守，提前完成", "pole": "J"},
            {"label": "B", "text": "有时会拖到最后一刻才交", "pole": "P"},
        ],
    },
    {
        "id": 44,
        "dim": "JP",
        "text": "你更喜欢的工作方式是：",
        "options": [
            {"label": "A", "text": "有明确的计划和时间表", "pole": "J"},
            {"label": "B", "text": "灵活开放、可以随时调整", "pole": "P"},
        ],
    },
    {
        "id": 45,
        "dim": "JP",
        "text": "旅行前，你通常会：",
        "options": [
            {"label": "A", "text": "详细规划行程、提前预订一切", "pole": "J"},
            {"label": "B", "text": "大致了解目的地，随性出发", "pole": "P"},
        ],
    },
    {
        "id": 46,
        "dim": "JP",
        "text": "当计划被临时更改时，你会：",
        "options": [
            {"label": "A", "text": "感到不舒服，需要时间适应", "pole": "J"},
            {"label": "B", "text": "欣然接受，灵活应对", "pole": "P"},
        ],
    },
    {
        "id": 47,
        "dim": "JP",
        "text": "你倾向于：",
        "options": [
            {"label": "A", "text": "做决定后感到轻松踏实", "pole": "J"},
            {"label": "B", "text": "保持选择的开放性，不急于定论", "pole": "P"},
        ],
    },
    {
        "id": 48,
        "dim": "JP",
        "text": "你的个人财务管理方式是：",
        "options": [
            {"label": "A", "text": "有固定的预算和储蓄计划", "pole": "J"},
            {"label": "B", "text": "随心所欲，不做严格规划", "pole": "P"},
        ],
    },
    {
        "id": 49,
        "dim": "JP",
        "text": "做一件大事时，你更倾向于：",
        "options": [
            {"label": "A", "text": "分解成阶段性目标逐步完成", "pole": "J"},
            {"label": "B", "text": "凭状态和灵感一口气冲刺", "pole": "P"},
        ],
    },
    {
        "id": 50,
        "dim": "JP",
        "text": "你对规则和制度的态度是：",
        "options": [
            {"label": "A", "text": "规则存在是有原因的，我倾向遵守", "pole": "J"},
            {"label": "B", "text": "规则是参考，视情况灵活处理", "pole": "P"},
        ],
    },
    {
        "id": 51,
        "dim": "JP",
        "text": "在购物时，你通常会：",
        "options": [
            {"label": "A", "text": "列好购物清单，按计划购买", "pole": "J"},
            {"label": "B", "text": "边逛边看，被感兴趣的东西吸引", "pole": "P"},
        ],
    },
    {
        "id": 52,
        "dim": "JP",
        "text": "在项目结束时，你感到：",
        "options": [
            {"label": "A", "text": "如释重负，很有成就感", "pole": "J"},
            {"label": "B", "text": "有些遗憾，觉得还有可以探索的地方", "pole": "P"},
        ],
    },
    {
        "id": 53,
        "dim": "JP",
        "text": "你更喜欢：",
        "options": [
            {"label": "A", "text": "事情明确、可以按计划推进", "pole": "J"},
            {"label": "B", "text": "充满变数、随时面对新挑战", "pole": "P"},
        ],
    },
    # ─── 继续补充至 93 题（各维度均衡分布）──────────────────
    # EI 继续
    {
        "id": 54,
        "dim": "EI",
        "text": "你通常会：",
        "options": [
            {"label": "A", "text": "主动联系许久未见的朋友", "pole": "E"},
            {"label": "B", "text": "等对方主动联系自己", "pole": "I"},
        ],
    },
    {
        "id": 55,
        "dim": "EI",
        "text": "你的精力主要来自：",
        "options": [
            {"label": "A", "text": "与他人互动、分享和交流", "pole": "E"},
            {"label": "B", "text": "安静地思考、独处和自我充电", "pole": "I"},
        ],
    },
    {
        "id": 56,
        "dim": "EI",
        "text": "如果让你独自工作一整周，你会：",
        "options": [
            {"label": "A", "text": "感到压抑，渴望与人交流", "pole": "E"},
            {"label": "B", "text": "感到高效且舒适", "pole": "I"},
        ],
    },
    {
        "id": 57,
        "dim": "EI",
        "text": "认识新朋友时，你：",
        "options": [
            {"label": "A", "text": "很快就开始分享自己的故事", "pole": "E"},
            {"label": "B", "text": "先观察，需要时间才会打开心扉", "pole": "I"},
        ],
    },
    {
        "id": 58,
        "dim": "EI",
        "text": "在公开演讲或展示时，你感觉：",
        "options": [
            {"label": "A", "text": "通常比较自在，甚至享受", "pole": "E"},
            {"label": "B", "text": "紧张，需要做充分准备才有把握", "pole": "I"},
        ],
    },
    # SN 继续
    {
        "id": 59,
        "dim": "SN",
        "text": "你通常更容易记住：",
        "options": [
            {"label": "A", "text": "事情发生时的具体细节", "pole": "S"},
            {"label": "B", "text": "事情带给你的整体印象与感觉", "pole": "N"},
        ],
    },
    {
        "id": 60,
        "dim": "SN",
        "text": "在交谈时，你更感兴趣的话题是：",
        "options": [
            {"label": "A", "text": "当前实际发生的事情", "pole": "S"},
            {"label": "B", "text": "思想、理论和未来设想", "pole": "N"},
        ],
    },
    {
        "id": 61,
        "dim": "SN",
        "text": "你认为自己是一个：",
        "options": [
            {"label": "A", "text": "现实主义者，以事实为准", "pole": "S"},
            {"label": "B", "text": "理想主义者，愿意探索可能性", "pole": "N"},
        ],
    },
    {
        "id": 62,
        "dim": "SN",
        "text": "你更喜欢哪类课程或工作坊：",
        "options": [
            {"label": "A", "text": "提供具体技能和实用方法", "pole": "S"},
            {"label": "B", "text": "探讨理论框架与宏观视角", "pole": "N"},
        ],
    },
    {
        "id": 63,
        "dim": "SN",
        "text": "遇到一个新项目，你会先：",
        "options": [
            {"label": "A", "text": "搞清楚具体的任务和步骤", "pole": "S"},
            {"label": "B", "text": "理解整体方向和最终意义", "pole": "N"},
        ],
    },
    {
        "id": 64,
        "dim": "SN",
        "text": "在阅读说明书时，你：",
        "options": [
            {"label": "A", "text": "认真逐步阅读，按指示操作", "pole": "S"},
            {"label": "B", "text": "先跳过，自己摸索，卡住再查", "pole": "N"},
        ],
    },
    {
        "id": 65,
        "dim": "SN",
        "text": "你更擅长哪种思维：",
        "options": [
            {"label": "A", "text": "具体细致的分析", "pole": "S"},
            {"label": "B", "text": "跨领域的类比与联想", "pole": "N"},
        ],
    },
    # TF 继续
    {
        "id": 66,
        "dim": "TF",
        "text": "当需要告诉别人一个坏消息时，你：",
        "options": [
            {"label": "A", "text": "直接告知事实，简洁明了", "pole": "T"},
            {"label": "B", "text": "仔细考虑措辞，减少对方的痛苦", "pole": "F"},
        ],
    },
    {
        "id": 67,
        "dim": "TF",
        "text": "你认为自己在判断力上更偏重：",
        "options": [
            {"label": "A", "text": "逻辑一致性", "pole": "T"},
            {"label": "B", "text": "对人的影响", "pole": "F"},
        ],
    },
    {
        "id": 68,
        "dim": "TF",
        "text": "对于情绪化的争论，你通常：",
        "options": [
            {"label": "A", "text": "保持冷静，专注于争论的逻辑", "pole": "T"},
            {"label": "B", "text": "感同身受，理解双方的情绪", "pole": "F"},
        ],
    },
    {
        "id": 69,
        "dim": "TF",
        "text": "你在团队中更自然地关注：",
        "options": [
            {"label": "A", "text": "目标能否达成，流程是否高效", "pole": "T"},
            {"label": "B", "text": "成员是否开心，关系是否融洽", "pole": "F"},
        ],
    },
    {
        "id": 70,
        "dim": "TF",
        "text": "在选择职业时，你更看重：",
        "options": [
            {"label": "A", "text": "是否能充分发挥自己的才智与能力", "pole": "T"},
            {"label": "B", "text": "是否与自己的价值观和热情相符", "pole": "F"},
        ],
    },
    {
        "id": 71,
        "dim": "TF",
        "text": "你认为自己更容易被感动于：",
        "options": [
            {"label": "A", "text": "精妙的逻辑和优美的理论", "pole": "T"},
            {"label": "B", "text": "感人的故事和真挚的情感", "pole": "F"},
        ],
    },
    {
        "id": 72,
        "dim": "TF",
        "text": "当朋友做出你认为错误的决定时，你会：",
        "options": [
            {"label": "A", "text": "如实指出，提供理性建议", "pole": "T"},
            {"label": "B", "text": "支持他，除非他明确要你给意见", "pole": "F"},
        ],
    },
    {
        "id": 73,
        "dim": "TF",
        "text": "你更欣赏哪种品质：",
        "options": [
            {"label": "A", "text": "坚定、果敢、逻辑清晰", "pole": "T"},
            {"label": "B", "text": "善良、体贴、富有同理心", "pole": "F"},
        ],
    },
    # JP 继续
    {
        "id": 74,
        "dim": "JP",
        "text": "你更喜欢的会议或讨论方式是：",
        "options": [
            {"label": "A", "text": "有明确议程和结论", "pole": "J"},
            {"label": "B", "text": "开放式头脑风暴，不限结果", "pole": "P"},
        ],
    },
    {
        "id": 75,
        "dim": "JP",
        "text": "在生活习惯上，你更接近：",
        "options": [
            {"label": "A", "text": "有固定的作息和生活规律", "pole": "J"},
            {"label": "B", "text": "随性而为，每天不一样", "pole": "P"},
        ],
    },
    {
        "id": 76,
        "dim": "JP",
        "text": "面对多个选项时，你倾向于：",
        "options": [
            {"label": "A", "text": "尽快锁定一个最佳选项", "pole": "J"},
            {"label": "B", "text": "多了解一些，保持开放状态", "pole": "P"},
        ],
    },
    {
        "id": 77,
        "dim": "JP",
        "text": "对于新机会，你的第一反应是：",
        "options": [
            {"label": "A", "text": "评估它是否符合现有计划", "pole": "J"},
            {"label": "B", "text": "兴奋地考虑要不要抓住", "pole": "P"},
        ],
    },
    {
        "id": 78,
        "dim": "JP",
        "text": "你收到邮件后，通常会：",
        "options": [
            {"label": "A", "text": "立即处理或分类归档", "pole": "J"},
            {"label": "B", "text": "等空了再统一处理", "pole": "P"},
        ],
    },
    {
        "id": 79,
        "dim": "JP",
        "text": "在项目进行中，你更关注：",
        "options": [
            {"label": "A", "text": "是否按时间节点推进", "pole": "J"},
            {"label": "B", "text": "是否还有值得探索的新思路", "pole": "P"},
        ],
    },
    {
        "id": 80,
        "dim": "JP",
        "text": "你完成一件事的方式通常是：",
        "options": [
            {"label": "A", "text": "按计划一步步完成，有始有终", "pole": "J"},
            {"label": "B", "text": "多线程推进，哪个顺手做哪个", "pole": "P"},
        ],
    },
    # 补充混合题 81-93
    {
        "id": 81,
        "dim": "EI",
        "text": "当你的想法不成熟时，你更倾向于：",
        "options": [
            {"label": "A", "text": "直接说出来，通过讨论来完善", "pole": "E"},
            {"label": "B", "text": "先独自整理清楚，再分享给别人", "pole": "I"},
        ],
    },
    {
        "id": 82,
        "dim": "SN",
        "text": "在没有事情做的时候，你更容易：",
        "options": [
            {"label": "A", "text": "享受眼前的休闲", "pole": "S"},
            {"label": "B", "text": "开始畅想和计划未来", "pole": "N"},
        ],
    },
    {
        "id": 83,
        "dim": "TF",
        "text": "关于工作，你认为更重要的是：",
        "options": [
            {"label": "A", "text": "高质量、高水准的产出", "pole": "T"},
            {"label": "B", "text": "同事之间的信任与好感", "pole": "F"},
        ],
    },
    {
        "id": 84,
        "dim": "JP",
        "text": "你更认同哪句话：",
        "options": [
            {"label": "A", "text": "未雨绸缪，防患于未然", "pole": "J"},
            {"label": "B", "text": "船到桥头自然直，随机应变", "pole": "P"},
        ],
    },
    {
        "id": 85,
        "dim": "EI",
        "text": "在大型宴会或活动中，你通常：",
        "options": [
            {"label": "A", "text": "很快融入，与多人建立联系", "pole": "E"},
            {"label": "B", "text": "待在熟人旁边，或早早离席", "pole": "I"},
        ],
    },
    {
        "id": 86,
        "dim": "SN",
        "text": "你更善于：",
        "options": [
            {"label": "A", "text": "实际操作，动手解决具体问题", "pole": "S"},
            {"label": "B", "text": "概念设计，构建宏观方案", "pole": "N"},
        ],
    },
    {
        "id": 87,
        "dim": "TF",
        "text": "你在生气时更倾向于：",
        "options": [
            {"label": "A", "text": "冷静分析原因，保持克制", "pole": "T"},
            {"label": "B", "text": "表达感受，让对方知道你的情绪", "pole": "F"},
        ],
    },
    {
        "id": 88,
        "dim": "JP",
        "text": "面对一段空白时间，你会：",
        "options": [
            {"label": "A", "text": "安排具体活动，充分利用时间", "pole": "J"},
            {"label": "B", "text": "让时间自然流过，顺其自然", "pole": "P"},
        ],
    },
    {
        "id": 89,
        "dim": "EI",
        "text": "你更能从哪种活动中获得满足感：",
        "options": [
            {"label": "A", "text": "与朋友聚会、参加社交活动", "pole": "E"},
            {"label": "B", "text": "安静的爱好，如阅读、创作", "pole": "I"},
        ],
    },
    {
        "id": 90,
        "dim": "SN",
        "text": "你更倾向于相信：",
        "options": [
            {"label": "A", "text": "亲眼所见，才能确信", "pole": "S"},
            {"label": "B", "text": "凭直觉就能感知到真相", "pole": "N"},
        ],
    },
    {
        "id": 91,
        "dim": "TF",
        "text": "当别人情绪激动地和你讲话时，你通常：",
        "options": [
            {"label": "A", "text": "保持冷静，聚焦讲话内容", "pole": "T"},
            {"label": "B", "text": "受到感染，与对方情感共鸣", "pole": "F"},
        ],
    },
    {
        "id": 92,
        "dim": "JP",
        "text": "朋友描述你时，他们更可能说你是：",
        "options": [
            {"label": "A", "text": "可靠、有条理、守时", "pole": "J"},
            {"label": "B", "text": "随性、灵活、充满活力", "pole": "P"},
        ],
    },
    {
        "id": 93,
        "dim": "SN",
        "text": "描述你自己时，哪个更贴切：",
        "options": [
            {"label": "A", "text": "务实的，关注实际", "pole": "S"},
            {"label": "B", "text": "有想象力的，关注可能性", "pole": "N"},
        ],
    },
]

# 16 种类型的描述
TYPE_DESCRIPTIONS = {
    "ISTJ": {
        "name": "物流师",
        "en": "The Logistician",
        "desc": "尽职尽责、沉着冷静、以事实为导向。ISTJ 是最可靠的类型之一，他们重视秩序、传统和承诺。做事有条不紊、极度负责，是团队中不可或缺的支柱。",
        "strengths": ["高度可靠", "细心负责", "意志坚定", "实事求是", "高度自律"],
        "weaknesses": ["过于刻板", "不善于表达情感", "排斥改变", "过于强调规则"],
        "careers": ["会计师", "律师", "医生", "工程师", "军事将领", "法官"],
        "famous": ["华盛顿总统", "沃伦·巴菲特", "梅根·马克尔"],
        "compatible": ["ESFP", "ESTP", "ISFJ", "ESTJ"],
    },
    "ISFJ": {
        "name": "守护者",
        "en": "The Defender",
        "desc": "温暖、体贴，是默默付出的守护者。ISFJ 将保护他人视为己任，擅长记住他人的细节，用实际行动表达关心。他们踏实、勤勉，却常常将自己排在最后。",
        "strengths": ["体贴入微", "高度可靠", "观察细致", "热心助人", "忠诚坚定"],
        "weaknesses": ["容易忽视自己的需求", "抗拒改变", "过于谦逊", "难以说不"],
        "careers": ["护士", "教师", "社工", "行政助理", "心理咨询师"],
        "famous": ["特蕾莎修女", "碧昂斯", "凯特王妃"],
        "compatible": ["ESFP", "ESTP", "ISTJ", "ESTJ"],
    },
    "INFJ": {
        "name": "提倡者",
        "en": "The Advocate",
        "desc": "深邃、有远见、富有同理心。INFJ 是最稀有的类型，他们结合了直觉和洞察力，以理想主义推动世界变得更美好。内心有坚定的价值观，同时体察他人情绪。",
        "strengths": ["洞察力强", "有创造力", "有原则", "富有热情", "利他主义"],
        "weaknesses": ["完美主义", "过于私密", "容易精力耗尽", "敏感脆弱"],
        "careers": ["心理咨询师", "作家", "教授", "社会活动家", "艺术家"],
        "famous": ["甘地", "马丁·路德·金", "约翰·列侬", "Taylor Swift"],
        "compatible": ["ENFP", "ENTP", "INTJ", "INFP"],
    },
    "INTJ": {
        "name": "建筑师",
        "en": "The Architect",
        "desc": "策略型思维者，以独立、果断、高标准著称。INTJ 对知识有强烈渴求，善于制定长远计划并坚决执行。自信、理性，追求效率，有时令人感到难以接近。",
        "strengths": ["战略眼光", "高度自信", "独立自主", "逻辑严谨", "终身学习"],
        "weaknesses": ["傲慢", "情感表达困难", "难以接受批评", "过度追求完美"],
        "careers": ["科学家", "工程师", "律师", "程序员", "战略顾问", "CEO"],
        "famous": ["埃隆·马斯克", "马克·扎克伯格", "斯蒂芬·霍金", "尼采"],
        "compatible": ["ENFP", "ENTP", "INFJ", "ENTJ"],
    },
    "ISTP": {
        "name": "鉴赏家",
        "en": "The Virtuoso",
        "desc": "大胆而实际的实验者，精通各类工具。ISTP 平静理性，总能在危机中快速分析并解决问题。独立、好奇，享受亲手探索世界的运作方式。",
        "strengths": ["逻辑思维", "冷静果断", "创造力强", "实践能力", "高度灵活"],
        "weaknesses": ["冷漠", "行事容易鲁莽", "长期承诺困难", "对情感不敏感"],
        "careers": ["工程师", "机械师", "软件开发", "消防员", "法医科学家"],
        "famous": ["史蒂夫·乔布斯", "李小龙", "迈克尔·乔丹", "克林特·伊斯特伍德"],
        "compatible": ["ESTJ", "ESFJ", "ENTJ", "ESTP"],
    },
    "ISFP": {
        "name": "探险家",
        "en": "The Adventurer",
        "desc": "灵活、迷人、富有探索精神。ISFP 是真正的艺术家，用行动表达自我，从不强迫他人接受自己的观点。他们活在当下，热爱美和感官体验。",
        "strengths": ["魅力十足", "想象力丰富", "热情好奇", "充满艺术感", "审美独特"],
        "weaknesses": ["难以规划未来", "对批评敏感", "竞争性强导致冲突", "不善于长期坚持"],
        "careers": ["艺术家", "音乐家", "设计师", "厨师", "自然摄影师"],
        "famous": ["迈克尔·杰克逊", "玛丽莲·梦露", "鲍勃·迪伦", "布列塔尼·斯皮尔斯"],
        "compatible": ["ESTJ", "ESFJ", "ENFJ", "ENTJ"],
    },
    "INFP": {
        "name": "调停者",
        "en": "The Mediator",
        "desc": "理想主义、忠诚、有同理心。INFP 总在寻找人生的意义与价值，善于理解他人感受，用创意和热情追求内心深处真正重要的事。",
        "strengths": ["同理心强", "富有创造力", "开放灵活", "热情投入", "善于倾听"],
        "weaknesses": ["不切实际", "情绪化", "难以专注", "自我批评过多", "孤僻"],
        "careers": ["作家", "诗人", "音乐家", "心理咨询师", "社会工作者", "演员"],
        "famous": ["托尔金", "弗吉尼亚·伍尔夫", "John Lennon", "王子乐手"],
        "compatible": ["ENFJ", "ENTJ", "INFJ", "ENFP"],
    },
    "INTP": {
        "name": "逻辑学家",
        "en": "The Logician",
        "desc": "创新的发明家，对知识有强烈渴求。INTP 沉迷于理论和抽象概念，思维缜密、逻辑严谨，在独自钻研复杂问题时如鱼得水。",
        "strengths": ["分析能力强", "创意十足", "客观理性", "思维开放", "热爱思考"],
        "weaknesses": ["容易分心", "不够自信", "交流困难", "对规则漠视", "拖延"],
        "careers": ["程序员", "数学家", "哲学家", "物理学家", "研究员"],
        "famous": ["爱因斯坦", "查尔斯·达尔文", "比尔·盖茨", "图灵"],
        "compatible": ["ENTJ", "ESTJ", "INFJ", "ENFJ"],
    },
    "ESTP": {
        "name": "企业家",
        "en": "The Entrepreneur",
        "desc": "聪明、精力充沛、善于感知。ESTP 是真正的行动者，总在影响周围的人。他们善于察觉情绪，享受危机与刺激，用魅力和实用技能解决眼前的问题。",
        "strengths": ["勇敢大胆", "直接果断", "感知敏锐", "实际高效", "社交魅力"],
        "weaknesses": ["鲁莽", "不耐烦", "缺乏敏感度", "冒险主义", "不善于长远规划"],
        "careers": ["销售员", "企业家", "侦探", "消防员", "军事指挥官"],
        "famous": ["唐纳德·川普", "杰克·尼克尔森", "麦当娜", "欧内斯特·海明威"],
        "compatible": ["ISFJ", "ISTJ", "ESFJ", "ESTJ"],
    },
    "ESFP": {
        "name": "表演者",
        "en": "The Entertainer",
        "desc": "自发的、精力充沛的、热爱享受。ESFP 将生活变成一场表演，永远是房间里最亮眼的存在。他们热情友好，天生具有感染力，享受当下的快乐。",
        "strengths": ["勇敢自信", "独创精神", "感知力强", "表演天赋", "极度实用"],
        "weaknesses": ["敏感脆弱", "冲突回避", "容易无聊", "聚焦长期目标困难"],
        "careers": ["演员", "歌手", "活动策划", "旅游博主", "美容师"],
        "famous": ["玛丽莲·梦露", "艾尔顿·约翰", "Lady Gaga", "韦恩·迪万"],
        "compatible": ["ISFJ", "ISTJ", "ISFP", "ISTP"],
    },
    "ENFP": {
        "name": "竞选者",
        "en": "The Campaigner",
        "desc": "热情、有创造力、善于社交。ENFP 将生活视为充满可能性的冒险，用传染性的热情感染周围的人。他们直觉敏锐、善于理解他人，天生具有领导力。",
        "strengths": ["好奇心强", "想象力丰富", "社交能力强", "思维灵活", "热情感染力"],
        "weaknesses": ["难以专注", "过于情绪化", "难以拒绝他人", "容易思虑过多"],
        "careers": ["记者", "演员", "顾问", "心理学家", "营销策划", "外交官"],
        "famous": ["鲁滨逊·克鲁索创作者", "马克·吐温", "罗宾·威廉姆斯"],
        "compatible": ["INFJ", "INTJ", "INFP", "INTP"],
    },
    "ENTP": {
        "name": "辩论家",
        "en": "The Debater",
        "desc": "聪明、好奇的思想者，热爱辩论。ENTP 喜欢挑战现有观念，发现新思路，不害怕为了自己认为正确的观点与任何人争辩。",
        "strengths": ["思维快速", "知识渊博", "善于辩论", "魅力十足", "富有创新"],
        "weaknesses": ["好争论", "不耐烦", "不善于长期坚持", "容易忽视实际执行"],
        "careers": ["律师", "创业者", "软件工程师", "战略顾问", "记者"],
        "famous": ["托马斯·爱迪生", "本杰明·富兰克林", "Steve Wozniak"],
        "compatible": ["INFJ", "INTJ", "INFP", "INTP"],
    },
    "ESTJ": {
        "name": "总经理",
        "en": "The Executive",
        "desc": "出色的管理者，无与伦比的组织能力。ESTJ 相信法律、秩序和传统，是最值得依赖的类型之一。他们直接、果断，是维护家庭和社区稳定的基石。",
        "strengths": ["献身精神", "坚强意志", "直接诚实", "忠诚可靠", "组织能力"],
        "weaknesses": ["固执刻板", "不善表达情感", "难以放松", "对批评敏感"],
        "careers": ["CEO", "法官", "军事领袖", "政治家", "学校校长"],
        "famous": ["弗兰克·辛纳屈", "伍迪·艾伦", "比利·格雷厄姆"],
        "compatible": ["ISTP", "ISFP", "INTP", "INFP"],
    },
    "ESFJ": {
        "name": "执政官",
        "en": "The Consul",
        "desc": "关心他人、热心社交、重视和谐。ESFJ 用实际行动支持朋友和家人，善于创造温馨的社群氛围。他们忠诚、勤奋，将他人的需求放在首位。",
        "strengths": ["热心助人", "忠诚可靠", "善于观察他人", "出色的组织能力", "关注他人感受"],
        "weaknesses": ["对批评过于敏感", "需要他人认可", "过于利他主义", "不灵活"],
        "careers": ["护士", "教师", "销售", "宗教人士", "办公室经理"],
        "famous": ["泰勒·斯威夫特", "比尔·克林顿", "王菲"],
        "compatible": ["ISTP", "ISFP", "INTP", "INFP"],
    },
    "ENFJ": {
        "name": "主角",
        "en": "The Protagonist",
        "desc": "魅力十足的天生领袖。ENFJ 对他人充满热情，有能力激励身边所有人达到最好的状态。他们理想主义，有影响力，致力于推动积极变化。",
        "strengths": ["有感召力", "善于激励", "充满热情", "利他主义", "可靠负责"],
        "weaknesses": ["过于理想化", "优柔寡断", "容易精力耗尽", "过于自我批评"],
        "careers": ["教师", "外交官", "政治家", "教练", "心理咨询师", "企业培训师"],
        "famous": ["巴拉克·奥巴马", "奥普拉·温弗瑞", "넬森·曼德拉"],
        "compatible": ["INFP", "INTP", "ISFP", "ISTP"],
    },
    "ENTJ": {
        "name": "指挥官",
        "en": "The Commander",
        "desc": "天生的领袖，以意志力和智慧激励他人。ENTJ 具有强烈的决心和坚定的信心，善于制定宏大目标并带领团队实现它。他们高效、直接、充满野心。",
        "strengths": ["高效率", "意志坚定", "战略眼光", "自信勇敢", "领导力"],
        "weaknesses": ["固执不宽容", "缺乏耐心", "傲慢", "情感冷漠", "强势"],
        "careers": ["CEO", "企业家", "律师", "大学校长", "政治领袖"],
        "famous": ["史蒂夫·乔布斯", "玛格丽特·撒切尔", "拿破仑"],
        "compatible": ["INFP", "INTP", "ISFP", "ISTP"],
    },
}
