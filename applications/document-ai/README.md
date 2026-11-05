# 简历优化与文档分析平台

为简历提供结构化分析和改写建议，并提供论文 AIGC 分析页面。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [run.py](run.py) | 应用启动 |
| [app/routes/resume.py](app/routes/resume.py) | 简历流程 |
| [app/routes/paper.py](app/routes/paper.py) | 论文流程 |
| [app/services/ai_service.py](app/services/ai_service.py) | 模型调用 |
| [app/utils/file_handler.py](app/utils/file_handler.py) | 文件读写与解析 |
| [tests](tests) | 测试 |

## 一条业务链路

上传经校验和解析后交给对应服务，服务构造分析输入并组织结果供页面展示。可以用自己编写的测试文档追踪这条链路。

## 运行与验证

安装 requirements.txt，参照 .env.example 配置数据库和测试模型，按 run.py 或原说明运行。归档未验证真实文档和线上模型。

## 面试可能会问

**怎样避免泄露简历数据？**

用合成样本演示，限制上传类型和大小，控制访问和保留时间，对第三方发送范围做最小化。

**AIGC 检测准确吗？**

把结果解释为风险线索。阈值、误报率和适用文体需要用独立标注样本评估，代码本身不能证明准确率。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
