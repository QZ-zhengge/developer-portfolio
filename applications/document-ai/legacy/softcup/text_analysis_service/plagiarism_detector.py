"""论文查重模块 - 使用 SimHash + 余弦相似度实现文本相似度检测"""

import re
import math
from typing import List, Tuple, Dict, Any
from collections import Counter

import jieba
import numpy as np
from simhash import Simhash


class PlagiarismDetector:
    """
    论文查重检测器

    结合多种算法：
    1. SimHash + 海明距离：适用于长文本，效率高
    2. 余弦相似度：适用于短文本/段落级比较
    """

    def __init__(
            self,
            simhash_threshold: float = 0.75,
            cosine_threshold: float = 0.80,
    ):
        """
        初始化查重检测器

        Args:
            simhash_threshold: SimHash 相似度阈值，超过此值判定为高相似
            cosine_threshold: 余弦相似度阈值
        """
        self.simhash_threshold = simhash_threshold
        self.cosine_threshold = cosine_threshold

    def _segment_text(self, text: str) -> List[str]:
        """
        文本分词

        Args:
            text: 输入文本

        Returns:
            分词列表
        """
        # 清洗文本
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', ' ', text)
        # 使用 jieba 分词
        words = jieba.lcut(text)
        # 过滤停用词（可根据需要扩展停用词表）
        stopwords = set(
            ['的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到',
             '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'])
        words = [w for w in words if w not in stopwords and len(w) > 1]
        return words

    def compute_simhash_similarity(self, text1: str, text2: str) -> float:
        """
        使用 SimHash 计算两段文本的相似度

        SimHash 将文本映射为固定长度的二进制指纹，通过海明距离衡量相似度。
        适用于长文本的快速相似度比较。

        Args:
            text1: 文本1
            text2: 文本2

        Returns:
            相似度分数（0-1），越接近1表示越相似
        """
        if not text1 or not text2:
            return 0.0

        try:
            # 生成 SimHash 指纹
            hash1 = Simhash(self._segment_text(text1))
            hash2 = Simhash(self._segment_text(text2))

            # 计算海明距离
            distance = hash1.distance(hash2)

            # 将海明距离转换为相似度（最大距离为 64 位）
            max_distance = 64
            similarity = 1 - (distance / max_distance)
            return similarity
        except Exception as e:
            print(f"SimHash 计算失败: {e}")
            return 0.0

    def compute_cosine_similarity(self, text1: str, text2: str) -> float:
        """
        使用余弦相似度计算两段文本的相似度

        通过 TF-IDF 向量化，计算向量夹角余弦值。
        适用于短文本或段落级的精细比较。

        Args:
            text1: 文本1
            text2: 文本2

        Returns:
            相似度分数（0-1）
        """
        if not text1 or not text2:
            return 0.0

        words1 = self._segment_text(text1)
        words2 = self._segment_text(text2)

        if not words1 or not words2:
            return 0.0

        # 构建词频向量
        counter1 = Counter(words1)
        counter2 = Counter(words2)

        # 获取所有不重复的词
        all_words = set(counter1.keys()) | set(counter2.keys())

        # 构建向量
        vec1 = [counter1.get(word, 0) for word in all_words]
        vec2 = [counter2.get(word, 0) for word in all_words]

        # 转换为 numpy 数组并计算余弦相似度
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)

        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        cosine = np.dot(vec1, vec2) / (norm1 * norm2)
        return float(cosine)

    def detect_plagiarism(
            self,
            text1: str,
            text2: str,
            use_cosine_for_short: bool = True,
    ) -> Dict[str, Any]:
        """
        检测两段文本的相似程度，返回详细的相似度分析结果

        Args:
            text1: 第一段文本（如待检测论文）
            text2: 第二段文本（如参考来源）
            use_cosine_for_short: 当文本较短时是否使用余弦相似度

        Returns:
            包含各项相似度分数和判定的字典
        """
        len1, len2 = len(text1), len(text2)

        # 根据文本长度选择主要算法
        # 长文本优先使用 SimHash（效率高），短文本使用余弦相似度（精度高）
        if len1 < 500 or len2 < 500:
            # 短文本：主要使用余弦相似度
            cosine_sim = self.compute_cosine_similarity(text1, text2)
            simhash_sim = self.compute_simhash_similarity(text1, text2)
            primary_similarity = cosine_sim
            primary_method = "cosine"
        else:
            # 长文本：主要使用 SimHash
            simhash_sim = self.compute_simhash_similarity(text1, text2)
            cosine_sim = self.compute_cosine_similarity(text1, text2)
            primary_similarity = simhash_sim
            primary_method = "simhash"

        # 判定相似等级
        if primary_similarity >= self.simhash_threshold:
            level = "high"
            description = "高度相似，存在明显抄袭嫌疑"
        elif primary_similarity >= 0.5:
            level = "medium"
            description = "中度相似，部分内容存在重复"
        elif primary_similarity >= 0.3:
            level = "low"
            description = "低度相似，基本为原创内容"
        else:
            level = "negligible"
            description = "相似度极低，无明显重复"

        return {
            "similarity_score": round(primary_similarity, 4),
            "simhash_similarity": round(simhash_sim, 4),
            "cosine_similarity": round(cosine_sim, 4),
            "primary_method": primary_method,
            "similarity_level": level,
            "description": description,
            "text1_length": len1,
            "text2_length": len2,
        }

    def find_similar_sentences(
            self,
            text1: str,
            text2: str,
            threshold: float = 0.7,
    ) -> List[Dict[str, Any]]:
        """
        找出两段文本中相似的句子对

        Args:
            text1: 待检测文本
            text2: 参考文本
            threshold: 相似度阈值，高于此值标注为相似

        Returns:
            相似的句子对列表
        """
        # 按句号、问号、感叹号分句
        sentences1 = re.split(r'[。！？!?]', text1)
        sentences2 = re.split(r'[。！？!?]', text2)

        similar_pairs = []

        for i, sent1 in enumerate(sentences1):
            sent1 = sent1.strip()
            if len(sent1) < 10:  # 过短的句子跳过
                continue

            for j, sent2 in enumerate(sentences2):
                sent2 = sent2.strip()
                if len(sent2) < 10:
                    continue

                similarity = self.compute_cosine_similarity(sent1, sent2)
                if similarity >= threshold:
                    similar_pairs.append({
                        "sentence_index_in_text1": i,
                        "sentence_index_in_text2": j,
                        "text1_sentence": sent1,
                        "text2_sentence": sent2,
                        "similarity": round(similarity, 4),
                    })
                    break  # 找到匹配后跳出内层循环

        return similar_pairs