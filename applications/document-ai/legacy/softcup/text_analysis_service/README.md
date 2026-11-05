# 文本分析服务

FastAPI 后端 API 文档，可通过 `http://localhost:8000/docs` 访问 Swagger UI。

---

## 快速启动

```bash
pip install -r requirements.txt
python main.py
```

服务将在 `http://localhost:8000` 启动。

---

## 接口列表

### 健康检查

```
GET /health
```

返回服务状态和 API Key 配置情况。

---

### 论文查重

**检测相似度**

```
POST /api/plagiarism/detect
Body: {
  "text1": "待检测文本",
  "text2": "参考文本",
  "use_cosine_for_short": true
}
```

**查找相似句子对**

```
POST /api/plagiarism/similar-sentences
Body: {
  "text1": "待检测文本",
  "text2": "参考文本"
}
```

---

### AIGC 检测

**单条检测**

```
POST /api/aigc/detect
Body: {
  "text": "待检测文本（至少50字符）"
}
```

**批量检测**

```
POST /api/aigc/batch-detect
Body: {
  "texts": ["文本1", "文本2", ...]  // 最多20条
}
```

---

### 简历分析

**完整分析**

```
POST /api/resume/analyze
Body: {
  "resume_text": "简历内容",
  "target_position": "目标岗位（可选）"
}
```

**快速评分**

```
POST /api/resume/quick-score
Body: {
  "resume_text": "简历内容"
}
```

---

## 配置

在 `config.py` 中修改以下配置：

```python
DEEPSEEK_API_KEY = "CHANGE_ME"  # 必填
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
API_PORT = 8000
```

也支持环境变量覆盖，详见 `config.py`。