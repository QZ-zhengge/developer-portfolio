# SoftCup 文本分析早期实现

保存登录注册原型、简历分析、AIGC 与文本相似度代码。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [app/Register.py](app/Register.py) | 登录注册原型 |
| [web/login.html](web/login.html) | 页面 |
| [text_analysis_service/main.py](text_analysis_service/main.py) | 独立分析服务 |
| [text_analysis_service/resume_analyzer.py](text_analysis_service/resume_analyzer.py) | 简历分析 |
| [text_analysis_service/plagiarism_detector.py](text_analysis_service/plagiarism_detector.py) | 相似度分析 |
| [text_analysis_service/aigc_detector.py](text_analysis_service/aigc_detector.py) | AIGC 分析 |

## 一条业务链路

早期实现将页面、注册和分析服务分开放置。阅读分析入口可以区分不同请求由哪个模块负责。

## 运行与验证

按 text_analysis_service/requirements.txt 安装依赖，用隔离环境配置测试模型。历史注册页的实际业务集成需另行核对。

## 面试可能会问

**这个和文档分析主版的关系是什么？**

这里展示拆分的早期实现，主版展示上传、路由、服务、持久化和页面的一体化组织。

**相似度和 AIGC 判断有什么区别？**

相似度比较文本之间的重合或语义接近程度，AIGC 分析依赖特征或模型判断生成风险，评价数据与指标不同。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../../../docs/INTERVIEW.md)
