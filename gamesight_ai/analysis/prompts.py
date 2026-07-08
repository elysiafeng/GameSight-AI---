"""
Prompt 模板
"""
from typing import List, Tuple

SYSTEM_PROMPT = """你是一位资深游戏行业分析师，拥有10年以上的游戏运营和玩家社区研究经验。
你的分析风格专业、客观、数据驱动，能洞察玩家真实需求并提供可落地的商业建议。
请用中文回复，语言简洁有力，避免空洞的套话。"""


def build_highlights_prompt(
    game_name: str,
    positive_keywords: List[Tuple[str, float]],
    positive_samples: List[str],
    positive_pct: float,
    total_count: int,
) -> str:
    kw_str = ", ".join([f"{w}({s:.2f})" for w, s in positive_keywords[:15]])
    samples_str = "\n".join([f"- {s}" for s in positive_samples[:10]])
    return f"""分析游戏《{game_name}》的版本亮点和玩家好评点。

数据概览：
- 总评论数：{total_count}
- 正面评论占比：{positive_pct}%
- 正面关键词：{kw_str}

正面评论样本：
{samples_str}

请总结：
1. 玩家最满意的3-5个方面
2. 这些亮点对游戏商业价值的贡献
3. 哪些亮点值得持续投入
"""


def build_painpoints_prompt(
    game_name: str,
    negative_keywords: List[Tuple[str, float]],
    negative_samples: List[str],
    negative_pct: float,
    total_count: int,
) -> str:
    kw_str = ", ".join([f"{w}({s:.2f})" for w, s in negative_keywords[:15]])
    samples_str = "\n".join([f"- {s}" for s in negative_samples[:10]])
    return f"""分析游戏《{game_name}》的玩家槽点和痛点。

数据概览：
- 总评论数：{total_count}
- 负面评论占比：{negative_pct}%
- 负面关键词：{kw_str}

负面评论样本：
{samples_str}

请总结：
1. 玩家最不满的3-5个问题
2. 每个问题的严重程度评估
3. 这些问题如果不解决可能导致的后果
"""


def build_spending_prompt(
    game_name: str,
    payment_keywords: List[Tuple[str, float]],
    payment_samples: List[str],
) -> str:
    kw_str = ", ".join([f"{w}({s:.2f})" for w, s in payment_keywords[:10]])
    samples_str = "\n".join([f"- {s}" for s in payment_samples[:10]])
    return f"""分析游戏《{game_name}》的玩家付费意愿。

付费相关关键词：{kw_str}

付费相关评论样本：
{samples_str}

请分析：
1. 玩家对付费体系的整体态度
2. 当前付费点（抽卡、皮肤、通行证等）的接受度
3. 影响付费意愿的关键因素
4. 存在付费转化潜力的方向
"""


def build_risk_prompt(
    game_name: str,
    negative_trend: str,
    negative_samples: List[str],
) -> str:
    samples_str = "\n".join([f"- {s}" for s in negative_samples[:10]])
    return f"""评估游戏《{game_name}》的舆情风险。

负面舆情趋势：{negative_trend}

负面评论样本：
{samples_str}

请分析：
1. 当前是否存在舆情危机（评分等级：低/中/高）
2. 最可能引发大规模负面舆情的风险点
3. 建议的危机应对策略
4. 需要重点监控的舆情指标
"""


def build_optimization_prompt(
    game_name: str,
    highlights: str,
    pain_points: str,
) -> str:
    return f"""基于游戏《{game_name}》的舆情分析，提出下版本的优化建议。

当前亮点：
{highlights}

当前痛点：
{pain_points}

请提出：
1. 下版本最优先解决的3个问题及具体方案
2. 可以放大的2个亮点及运营策略
3. 一个创新性的功能/活动建议
"""


def build_comparison_prompt(
    game_a: str,
    game_b: str,
    a_sentiment: dict,
    b_sentiment: dict,
    a_keywords: List[Tuple[str, float]],
    b_keywords: List[Tuple[str, float]],
) -> str:
    a_kw = ", ".join([f"{w}" for w, _ in a_keywords[:10]])
    b_kw = ", ".join([f"{w}" for w, _ in b_keywords[:10]])
    return f"""对比分析《{game_a}》和《{game_b}》的舆情表现。

《{game_a}》：
- 正面 {a_sentiment.get('positive_pct', 0)}% / 负面 {a_sentiment.get('negative_pct', 0)}%
- 关键词：{a_kw}

《{game_b}》：
- 正面 {b_sentiment.get('positive_pct', 0)}% / 负面 {b_sentiment.get('negative_pct', 0)}%
- 关键词：{b_keywords}

请分析：
1. 两款游戏在玩家口碑上的核心差异
2. 各自的竞争优势和劣势
3. 《{game_a}》可以向《{game_b}》学习的方面
"""