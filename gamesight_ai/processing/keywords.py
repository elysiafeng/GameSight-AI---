"""
关键词提取器
jieba + TF-IDF + TextRank
"""
import logging
from typing import List, Tuple, Optional

from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class KeywordExtractor:
    def __init__(self, stopwords_path: Optional[str] = None, game_dict_path: Optional[str] = None):
        self._stopwords = self._load_stopwords(stopwords_path)
        self._init_jieba(game_dict_path)

    def _init_jieba(self, game_dict_path: Optional[str] = None):
        try:
            import jieba
            self._jieba = jieba
            # 加载游戏词典
            dict_path = game_dict_path or str(config.RESOURCES_DIR / "game_dict.txt")
            try:
                jieba.load_userdict(dict_path)
                logger.info(f"加载游戏词典: {dict_path}")
            except FileNotFoundError:
                logger.warning(f"游戏词典未找到: {dict_path}")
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

    def _tokenize(self, text: str) -> List[str]:
        if not self._jieba:
            return text.split()
        words = self._jieba.lcut(text)
        return [w.strip() for w in words if w.strip() and len(w.strip()) > 1 and w.strip() not in self._stopwords]

    def extract_tfidf(self, texts: List[str], top_n: int = 50) -> List[Tuple[str, float]]:
        if not texts:
            return []

        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
        except ImportError:
            logger.warning("sklearn 未安装，无法提取 TF-IDF")
            return self.extract_textrank(texts, top_n)

        tokenized = [" ".join(self._tokenize(t)) for t in texts]
        tokenized = [t for t in tokenized if t.strip()]

        if not tokenized:
            return []

        vectorizer = TfidfVectorizer(max_features=5000, min_df=2, max_df=0.8)
        try:
            tfidf_matrix = vectorizer.fit_transform(tokenized)
        except ValueError:
            return self.extract_textrank(texts, top_n)

        feature_names = vectorizer.get_feature_names_out()
        scores = tfidf_matrix.mean(axis=0).A1
        ranked = sorted(zip(feature_names, scores), key=lambda x: x[1], reverse=True)

        return [(word, round(score, 4)) for word, score in ranked[:top_n]]

    def extract_textrank(self, texts: List[str], top_n: int = 50) -> List[Tuple[str, float]]:
        if not self._jieba:
            return []

        word_scores = {}
        for text in texts:
            try:
                keywords = self._jieba.analyse.textrank(text, topK=top_n, withWeight=True)
                for word, weight in keywords:
                    if word in word_scores:
                        word_scores[word] = max(word_scores[word], weight)
                    else:
                        word_scores[word] = weight
            except Exception:
                continue

        ranked = sorted(word_scores.items(), key=lambda x: x[1], reverse=True)
        return [(word, round(score, 4)) for word, score in ranked[:top_n]]

    def merge_rankings(
        self, texts: List[str], top_n: int = 50
    ) -> List[Tuple[str, float]]:
        tfidf = dict(self.extract_tfidf(texts, top_n * 2))
        textrank = dict(self.extract_textrank(texts, top_n * 2))

        combined = {}
        # 归一化并合并
        tfidf_max = max(tfidf.values()) if tfidf else 1.0
        tr_max = max(textrank.values()) if textrank else 1.0

        for word, score in tfidf.items():
            combined[word] = combined.get(word, 0) + score / tfidf_max
        for word, score in textrank.items():
            combined[word] = combined.get(word, 0) + score / tr_max

        ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)
        return [(word, round(score, 4)) for word, score in ranked[:top_n]]