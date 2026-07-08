"""
主题聚类器
基于 gensim LDA
"""
import logging
from typing import List, Tuple, Dict, Optional

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class TopicClusterer:
    MIN_CORPUS_SIZE = 50

    def __init__(self, num_topics: int = 5, stopwords_path: Optional[str] = None, game_dict_path: Optional[str] = None):
        self.num_topics = num_topics
        self._stopwords = self._load_stopwords(stopwords_path)
        self._init_jieba(game_dict_path)
        self._dictionary = None
        self._model = None
        self._topic_labels: Dict[int, str] = {}

    def _init_jieba(self, game_dict_path: Optional[str] = None):
        try:
            import jieba
            self._jieba = jieba
            dict_path = game_dict_path or str(config.RESOURCES_DIR / "game_dict.txt")
            try:
                jieba.load_userdict(dict_path)
            except FileNotFoundError:
                pass
        except ImportError:
            logger.warning("jieba 未安装")
            self._jieba = None

    def _load_stopwords(self, path: Optional[str] = None) -> set:
        path = path or str(config.RESOURCES_DIR / "stopwords.txt")
        try:
            with open(path, "r", encoding="utf-8") as f:
                return {line.strip() for line in f if line.strip()}
        except FileNotFoundError:
            return set()

    def _tokenize(self, texts: List[str]) -> List[List[str]]:
        if not self._jieba:
            return [t.split() for t in texts]
        result = []
        for text in texts:
            words = self._jieba.lcut(text)
            words = [w.strip() for w in words if w.strip() and len(w.strip()) > 1 and w.strip() not in self._stopwords]
            if words:
                result.append(words)
        return result

    def fit_assign(self, texts: List[str], num_topics: int = None) -> Tuple[List[int], Dict[int, str]]:
        if num_topics:
            self.num_topics = num_topics

        n = len(texts)
        if n < self.MIN_CORPUS_SIZE:
            logger.info(f"语料过少 ({n} < {self.MIN_CORPUS_SIZE})，所有文档归入单一话题")
            self._topic_labels = {0: "综合讨论"}
            return [0] * n, self._topic_labels

        tokenized = self._tokenize(texts)
        tokenized = [t for t in tokenized if t]
        if not tokenized:
            return [0] * n, {0: "综合讨论"}

        try:
            import gensim
            from gensim import corpora
        except ImportError:
            logger.warning("gensim 未安装，跳过主题聚类")
            self._topic_labels = {0: "综合讨论"}
            return [0] * n, self._topic_labels

        self._dictionary = corpora.Dictionary(tokenized)
        self._dictionary.filter_extremes(no_below=2, no_above=0.5)
        corpus = [self._dictionary.doc2bow(t) for t in tokenized]

        actual_topics = min(self.num_topics, len(self._dictionary))
        if actual_topics < 2:
            self._topic_labels = {0: "综合讨论"}
            return [0] * n, self._topic_labels

        self._model = gensim.models.LdaModel(
            corpus=corpus,
            num_topics=actual_topics,
            id2word=self._dictionary,
            passes=10,
            alpha="auto",
            random_state=42,
        )

        topic_ids = []
        for bow in corpus:
            topics = self._model.get_document_topics(bow)
            if topics:
                dominant = max(topics, key=lambda x: x[1])
                topic_ids.append(dominant[0])
            else:
                topic_ids.append(0)

        self._topic_labels = self._auto_label(actual_topics)
        return topic_ids, self._topic_labels

    def _auto_label(self, num_topics: int) -> Dict[int, str]:
        labels = {}
        if self._model is None:
            return {i: f"话题{i + 1}" for i in range(num_topics)}

        for topic_id in range(num_topics):
            words = self._model.show_topic(topic_id, topn=3)
            top_words = [w for w, _ in words]
            labels[topic_id] = "-".join(top_words[:3])
        return labels

    def get_topic_labels(self) -> Dict[int, str]:
        return self._topic_labels