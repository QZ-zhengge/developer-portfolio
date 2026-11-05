# SoftCup 文本分析早期实现 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [app/Register.py](app/Register.py) | 登录注册原型。可从 `User` 、 `UserRegister` 、 `username_valid` 、 `phone_valid` 开始 |
| [text_analysis_service/__init__.py](text_analysis_service/__init__.py) | 该目录下的业务实现或工具代码。可从 `create_detector` 开始 |
| [text_analysis_service/aigc_detector.py](text_analysis_service/aigc_detector.py) | AIGC 分析。可从 `AIGCDetector` 、 `__init__` 、 `detect_and_advise` 、 `batch_detect` 开始 |
| [text_analysis_service/config.py](text_analysis_service/config.py) | 配置构建、应用启动或环境参数 |
| [text_analysis_service/deepseek_client.py](text_analysis_service/deepseek_client.py) | 该目录下的业务实现或工具代码。可从 `DeepSeekClient` 、 `__init__` 、 `chat` 、 `chat_json` 开始 |
| [text_analysis_service/main.py](text_analysis_service/main.py) | 独立分析服务。可从 `PlagiarismRequest` 、 `AIGCRequest` 、 `ResumeRequest` 、 `BatchAIGCRequest` 开始 |
| [text_analysis_service/plagiarism_detector.py](text_analysis_service/plagiarism_detector.py) | 相似度分析。可从 `PlagiarismDetector` 、 `__init__` 、 `_segment_text` 、 `compute_simhash_similarity` 开始 |
| [text_analysis_service/resume_analyzer.py](text_analysis_service/resume_analyzer.py) | 简历分析。可从 `ResumeAnalyzer` 、 `__init__` 、 `analyze` 、 `quick_score` 开始 |
| [web/login.html](web/login.html) | 页面 |

本页列出 9 个可阅读的项目文件，以及 0 个第三方或生成文件。
