"""
FastAPI 后端入口 - 文本分析服务
支持：论文查重 / AIGC检测 / 简历分析
"""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from text_analysis_service import (
    create_detector,
    config,
    PlagiarismDetector,
    AIGCDetector,
    ResumeAnalyzer,
)


# ============================================================
# Pydantic 请求/响应模型
# ============================================================

class PlagiarismRequest(BaseModel):
    text1: str = Field(..., min_length=10, description="待检测文本1")
    text2: str = Field(..., min_length=10, description="待检测文本2")
    use_cosine_for_short: bool = Field(default=True, description="短文本是否使用余弦相似度")


class AIGCRequest(BaseModel):
    text: str = Field(..., min_length=50, description="待检测文本（至少50字符）")


class ResumeRequest(BaseModel):
    resume_text: str = Field(..., min_length=50, description="简历文本（至少50字符）")
    target_position: Optional[str] = Field(default=None, description="目标岗位")


class BatchAIGCRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=20, description="批量文本列表")


# ============================================================
# 生命周期管理
# ============================================================

_detectors: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时初始化所有检测器"""
    global _detectors
    _detectors = create_detector()
    print(f"[启动] 文本分析服务初始化完成，API Key: {'已配置' if config.DEEPSEEK_API_KEY != 'CHANGE_ME' else '未配置（请修改 config.py）'}")
    yield
    print("[关闭] 文本分析服务已关闭")


# ============================================================
# FastAPI 应用
# ============================================================

app = FastAPI(
    title="文本分析服务",
    description="论文查重 + AIGC检测 + 简历分析",
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================
# 健康检查
# ============================================================

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "ok",
        "version": "1.0.0",
        "api_key_configured": config.DEEPSEEK_API_KEY != "CHANGE_ME",
    }


# ============================================================
# 论文查重接口
# ============================================================

@app.post("/api/plagiarism/detect")
async def detect_plagiarism(req: PlagiarismRequest):
    """
    检测两段文本的相似度

    - 使用 SimHash（长文本）和余弦相似度（短文本）双重算法
    - 返回相似度分数、相似等级和详细分析
    """
    try:
        detector: PlagiarismDetector = _detectors["plagiarism"]
        result = detector.detect_plagiarism(
            text1=req.text1,
            text2=req.text2,
            use_cosine_for_short=req.use_cosine_for_short,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查重失败: {str(e)}")


@app.post("/api/plagiarism/similar-sentences")
async def find_similar_sentences(req: PlagiarismRequest):
    """
    找出两段文本中相似的句子对

    - 按句子级别逐一比对，找出高相似度的句子组合
    """
    try:
        detector: PlagiarismDetector = _detectors["plagiarism"]
        result = detector.find_similar_sentences(
            text1=req.text1,
            text2=req.text2,
            threshold=0.7,
        )
        return {"similar_pairs": result, "count": len(result)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"句子匹配失败: {str(e)}")


# ============================================================
# AIGC 检测接口
# ============================================================

@app.post("/api/aigc/detect")
async def detect_aigc(req: AIGCRequest):
    """
    检测文本是否为 AI 生成，并给出修改建议

    - 返回 AI 概率、置信度、问题分析和修改建议
    """
    try:
        detector: AIGCDetector = _detectors["aigc"]
        result = detector.detect_and_advise(req.text)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AIGC检测失败: {str(e)}")


@app.post("/api/aigc/batch-detect")
async def batch_detect_aigc(req: BatchAIGCRequest):
    """
    批量检测多段文本

    - 最多支持 20 条文本批量检测
    """
    try:
        detector: AIGCDetector = _detectors["aigc"]
        results = detector.batch_detect(req.texts)
        return {"results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量检测失败: {str(e)}")


# ============================================================
# 简历分析接口
# ============================================================

@app.post("/api/resume/analyze")
async def analyze_resume(req: ResumeRequest):
    """
    分析简历并给出优化建议

    - 综合评分（0-100）、分维度评分、详细修改建议
    - 可选目标岗位，针对性优化关键词
    """
    try:
        detector: ResumeAnalyzer = _detectors["resume"]
        result = detector.analyze(
            resume_text=req.resume_text,
            target_position=req.target_position,
        )
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"简历分析失败: {str(e)}")


@app.post("/api/resume/quick-score")
async def quick_score_resume(req: ResumeRequest):
    """
    快速评分模式

    - 返回综合评分和简要分析，适合快速筛选
    """
    try:
        detector: ResumeAnalyzer = _detectors["resume"]
        result = detector.quick_score(req.resume_text)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速评分失败: {str(e)}")


# ============================================================
# 全局异常处理
# ============================================================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": f"服务端内部错误: {str(exc)}"},
    )


# ============================================================
# 启动命令
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=True,
    )