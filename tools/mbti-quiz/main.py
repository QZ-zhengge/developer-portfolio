"""
MBTI 测试 FastAPI 后端
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
import math

from questions import QUESTIONS, TYPE_DESCRIPTIONS

app = FastAPI(title="MBTI 人格测试", version="1.0.0")

# ─── 数据模型 ─────────────────────────────────────────────────
class Answer(BaseModel):
    question_id: int
    selected_label: str  # "A" 或 "B"（前端传来的选项标签）

class SubmitRequest(BaseModel):
    answers: List[Answer]

# ─── 评分算法（官方加权评分思路）──────────────────────────────
#
# 官方 MBTI Form M 使用 Item Response Theory (IRT) 加权评分，
# 每道题的权重不同。由于原始 IRT 参数属于 CPP 商业资产，
# 这里采用学术界广泛使用的"等权重分类法"：
#   - 统计每个维度两端各自得到的票数
#   - 得票多的一端决定类型字母
#   - 额外计算偏好强度（0-100），代表确定性
#
# 偏好强度计算：
#   pct = (多数票 / 总票数) * 100
#   strength_pct 映射到标签：
#     50-60  → 轻微 (Slight)
#     60-75  → 中等 (Moderate)
#     75-90  → 明显 (Clear)
#     90+    → 非常明显 (Distinctive)

STRENGTH_LABELS = [
    (90, "非常明显"),
    (75, "明显"),
    (60, "中等"),
    (50, "轻微"),
    (0,  "轻微"),
]

def get_strength(pct: float) -> str:
    for threshold, label in STRENGTH_LABELS:
        if pct >= threshold:
            return label
    return "轻微"

def calculate_mbti(answers: List[Answer]) -> dict:
    scores: dict[str, dict[str, int]] = {
        "EI": {"E": 0, "I": 0},
        "SN": {"S": 0, "N": 0},
        "TF": {"T": 0, "F": 0},
        "JP": {"J": 0, "P": 0},
    }
    # 构建题目映射：id -> 题目完整信息（含 options 里的 pole）
    question_map = {q["id"]: q for q in QUESTIONS}

    for ans in answers:
        q = question_map.get(ans.question_id)
        if q is None:
            continue
        dim: str = q["dim"]
        # 根据 label (A/B) 找到对应的 pole
        label = ans.selected_label.upper()
        pole = None
        for opt in q["options"]:
            if opt["label"].upper() == label:
                pole = opt["pole"]
                break
        if pole and pole in scores[dim]:
            scores[dim][pole] += 1

    dims = [
        ("EI", "E", "I"),
        ("SN", "S", "N"),
        ("TF", "T", "F"),
        ("JP", "J", "P"),
    ]

    result_type = ""
    details = {}
    for dim, p1, p2 in dims:
        c1 = scores[dim][p1]
        c2 = scores[dim][p2]
        total = c1 + c2
        if total == 0:
            winner = p1
            pct = 50.0
        else:
            winner = p1 if c1 >= c2 else p2
            pct = (max(c1, c2) / total) * 100

        result_type += winner
        details[dim] = {
            "winner": winner,
            "loser": p2 if winner == p1 else p1,
            "winner_count": max(c1, c2),
            "loser_count": min(c1, c2),
            "total": total,
            "pct": round(pct, 1),
            "strength": get_strength(pct),
        }

    type_info = TYPE_DESCRIPTIONS.get(result_type, {})
    return {
        "type": result_type,
        "details": details,
        "type_info": type_info,
    }

# ─── 路由 ─────────────────────────────────────────────────────
@app.get("/api/questions")
def get_questions():
    """返回全部题目（不含答案信息）"""
    simplified = []
    for q in QUESTIONS:
        simplified.append({
            "id": q["id"],
            "text": q["text"],
            "options": [
                {"label": opt["label"], "text": opt["text"]}
                for opt in q["options"]
            ],
        })
    return {"total": len(simplified), "questions": simplified}

@app.post("/api/submit")
def submit_answers(body: SubmitRequest):
    """提交答案，返回 MBTI 类型与分析"""
    if not body.answers:
        return {"error": "未收到任何答案"}
    result = calculate_mbti(body.answers)
    return result

@app.get("/api/types/{mbti_type}")
def get_type_info(mbti_type: str):
    """查询特定 MBTI 类型的详细信息"""
    info = TYPE_DESCRIPTIONS.get(mbti_type.upper())
    if not info:
        return {"error": f"未知类型 {mbti_type}"}
    return {"type": mbti_type.upper(), **info}

# ─── 前端静态资源 ─────────────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
