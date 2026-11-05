# MBTI 问卷网页工具

用题库和维度评分生成问卷结果及说明。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [main.py](main.py) | FastAPI 接口与 calculate_mbti |
| [questions.py](questions.py) | 题库和类型信息 |
| [static/app.js](static/app.js) | 答题与结果交互 |
| [static/index.html](static/index.html) | 页面入口 |

## 一条业务链路

网页读取题目并提交答案，后端按维度计算倾向和强度，返回结果与相应类型说明。

## 运行与验证

安装 requirements.txt，使用 uvicorn main:app 在本地运行。测试完整、缺项和重复题号等输入。

## 面试可能会问

**评分怎样做得可复现？**

同一题库和同一输入应返回相同维度结果。用固定答案验证方向、阈值和恰好平分。

**结果能当心理诊断吗？**

这是基于题库的互动问卷，展示时解释评分规则与适用边界。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
