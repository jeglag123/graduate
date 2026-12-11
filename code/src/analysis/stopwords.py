"""Maintainable stopword lists shared by text-analysis modules."""

from __future__ import annotations


ENGLISH_STOPWORDS = frozenset(
    """
    a about above after again against all almost along also although among an
    and another any are around as at be because been before being below between
    both but by can could did do does doing down during each either else enough
    etc even ever every few for from further had has have having he her here hers
    herself him himself his how however i if in into is it its itself just least
    less like may me might more most much must my myself near neither no nor not
    now of off on once one only or other our ours ourselves out over own per
    perhaps quite rather same shall she should since so some such than that the
    their theirs them themselves then there these they this those though through
    thus to too toward under until up upon us use used using via was we were what
    when where whether which while who whom whose why will with within without
    would yet you your yours yourself yourselves
    """.split()
)

CHINESE_STOPWORDS = frozenset(
    """
    一 一种 一些 以及 与其 为 为了 于 也 仍 从 以 及其 及 和 在 对 并 并且 当 或
    或者 把 是 更 最 有 本文 本研究 由于 的 地 得 等 而 而且 被 让 这 这个 这些
    那 那个 那些 通过 中 上 下 与 之 其 其中 基于 关于 研究 方法 问题 结果
    面向
    """.split()
)

CHINESE_ACADEMIC_TERMS = frozenset(
    """
    人工智能 优化 分析 可扩展性 可解释性 可靠性 安全 容器 应用 性能 推荐
    数据 数据库 机器学习 模型 深度学习 算法 系统 网络 自然语言处理 计算机视觉
    评估 调度 调度算法 软件 软件可靠性 软件工程 隐私 云计算 云原生 预测
    知识图谱 神经网络 计算机视觉 微服务 测试
    """.split()
)

ACADEMIC_STOPWORDS = frozenset(
    """
    based case cases different high low new paper papers research result results
    work works
    """.split()
)

DEFAULT_STOPWORDS = frozenset(
    ENGLISH_STOPWORDS | CHINESE_STOPWORDS | ACADEMIC_STOPWORDS
)

CHINESE_SEGMENTATION_TERMS = frozenset(
    CHINESE_STOPWORDS | CHINESE_ACADEMIC_TERMS
)
