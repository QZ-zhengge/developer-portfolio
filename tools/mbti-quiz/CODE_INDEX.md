# MBTI 问卷网页工具 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [main.py](main.py) | FastAPI 接口与 calculate_mbti。可从 `Answer` 、 `SubmitRequest` 、 `get_strength` 、 `calculate_mbti` 开始 |
| [questions.py](questions.py) | 题库和类型信息 |
| [static/app.js](static/app.js) | 答题与结果交互。可从 `showPage` 、 `showLoading` 、 `loadQuestions` 、 `renderQuestion` 开始 |
| [static/index.html](static/index.html) | 页面入口 |
| [static/style.css](static/style.css) | 定义界面样式与布局 |

本页列出 5 个可阅读的项目文件，以及 0 个第三方或生成文件。
