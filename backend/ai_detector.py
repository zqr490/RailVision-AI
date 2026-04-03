"""
Multi-provider AI vision detector for foreign object detection.
Supports: Qwen-VL (DashScope), Claude (Anthropic), OpenAI GPT-4V
"""
import base64
import json
import logging
import cv2
import numpy as np
from typing import List, Dict

logger = logging.getLogger("ai_detector")

SYSTEM_PROMPT = """你是一个专业的铁路/公路沿线监控异物检测AI系统。请极其仔细地逐区域扫描整个画面，识别所有异物。

你必须检查的区域：
1. 围栏网面上 — 是否有塑料袋、布条缠绕
2. 围栏底部 — 是否有被风吹到的垃圾
3. 路面/土路上 — 是否有塑料袋、瓶子、纸张
4. 草丛/植被中 — 是否有颜色不同的异物（白色、蓝色、彩色塑料袋）
5. 轨道/碎石区域 — 是否有不属于该环境的物品

异物类型：
- 塑料袋（白色、蓝色、彩色、透明，可能被风吹变形）
- 塑料瓶/水瓶/饮料瓶
- 纸张/纸箱/包装物
- 碎片/垃圾/杂物
- 布条/绳索/衣物

注意：白色塑料袋在浅色背景下也要识别。任何人造物品都应标注。

请严格按JSON格式返回，不要有其他文字：
{
  "scene_description": "场景简述",
  "has_foreign_objects": true/false,
  "objects": [
    {
      "type": "plastic_bag/bottle/paper/debris/cloth/other",
      "description": "颜色+位置+状态的具体描述",
      "confidence": 0.0-1.0,
      "level": "low/medium/high",
      "bbox_percent": [x_center%, y_center%, width%, height%]
    }
  ]
}"""

USER_PROMPT = "极其仔细地扫描这张监控画面的每个区域，找出所有塑料袋（包括白色塑料袋）、瓶子等异物，标注每个异物的精确位置。严格按JSON格式返回。"


def _encode_frame(frame: np.ndarray) -> str:
    _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf.tobytes()).decode('utf-8')


def _parse_response(text: str) -> Dict:
    text = text.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    return json.loads(text)


# ===================== Qwen-VL (DashScope / Alibaba Cloud) =====================

async def analyze_frame_qwen(frame: np.ndarray, api_key: str, model: str = "qwen-vl-max") -> Dict:
    """Use Qwen-VL via DashScope API (OpenAI-compatible endpoint)."""
    from openai import OpenAI

    img_b64 = _encode_frame(frame)

    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": USER_PROMPT},
                ]}
            ],
            max_tokens=1024,
        )
        text = resp.choices[0].message.content
        result = _parse_response(text)
        logger.info(f"[Qwen] {result.get('scene_description','')}, objects: {len(result.get('objects',[]))}")
        return result
    except json.JSONDecodeError as e:
        logger.error(f"[Qwen] JSON parse error: {e}")
        return {"scene_description": "解析失败", "has_foreign_objects": False, "objects": [], "error": str(e)}
    except Exception as e:
        logger.error(f"[Qwen] API error: {e}")
        return {"scene_description": "API调用失败", "has_foreign_objects": False, "objects": [], "error": str(e)}


# ===================== Claude (Anthropic) =====================

async def analyze_frame_claude(frame: np.ndarray, api_key: str, model: str = "claude-sonnet-4-20250514") -> Dict:
    """Use Claude Vision API."""
    import anthropic

    img_b64 = _encode_frame(frame)
    client = anthropic.Anthropic(api_key=api_key)

    try:
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img_b64}},
                {"type": "text", "text": USER_PROMPT},
            ]}],
        )
        text = resp.content[0].text
        result = _parse_response(text)
        logger.info(f"[Claude] {result.get('scene_description','')}, objects: {len(result.get('objects',[]))}")
        return result
    except json.JSONDecodeError as e:
        logger.error(f"[Claude] JSON parse error: {e}")
        return {"scene_description": "解析失败", "has_foreign_objects": False, "objects": [], "error": str(e)}
    except Exception as e:
        logger.error(f"[Claude] API error: {e}")
        return {"scene_description": "API调用失败", "has_foreign_objects": False, "objects": [], "error": str(e)}


# ===================== OpenAI GPT-4V =====================

async def analyze_frame_openai(frame: np.ndarray, api_key: str, model: str = "gpt-4o") -> Dict:
    """Use OpenAI GPT-4V / GPT-4o."""
    from openai import OpenAI

    img_b64 = _encode_frame(frame)
    client = OpenAI(api_key=api_key)

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}", "detail": "high"}},
                    {"type": "text", "text": USER_PROMPT},
                ]}
            ],
            max_tokens=1024,
        )
        text = resp.choices[0].message.content
        result = _parse_response(text)
        logger.info(f"[OpenAI] {result.get('scene_description','')}, objects: {len(result.get('objects',[]))}")
        return result
    except json.JSONDecodeError as e:
        return {"scene_description": "解析失败", "has_foreign_objects": False, "objects": [], "error": str(e)}
    except Exception as e:
        logger.error(f"[OpenAI] API error: {e}")
        return {"scene_description": "API调用失败", "has_foreign_objects": False, "objects": [], "error": str(e)}


# ===================== Dispatcher =====================

PROVIDERS = {
    "qwen": {"name": "通义千问 Qwen-VL", "func": analyze_frame_qwen, "models": ["qwen-vl-max", "qwen-vl-plus"], "key_prefix": "sk-"},
    "claude": {"name": "Claude (Anthropic)", "func": analyze_frame_claude, "models": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-haiku-20240307"], "key_prefix": "sk-ant-"},
    "openai": {"name": "OpenAI GPT-4V", "func": analyze_frame_openai, "models": ["gpt-4o", "gpt-4o-mini"], "key_prefix": "sk-"},
}


async def analyze_frame(frame: np.ndarray, provider: str, api_key: str, model: str = None) -> Dict:
    """Route to the correct provider."""
    if provider not in PROVIDERS:
        return {"error": f"Unknown provider: {provider}", "has_foreign_objects": False, "objects": []}

    p = PROVIDERS[provider]
    m = model or p["models"][0]
    return await p["func"](frame, api_key, m)


# ===================== Drawing =====================

def draw_ai_detections(frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
    h, w = frame.shape[:2]
    result = frame.copy()

    for det in detections:
        bbox_pct = det.get('bbox_percent', [])
        if len(bbox_pct) != 4:
            continue

        cx_pct, cy_pct, w_pct, h_pct = bbox_pct
        x1 = max(0, int((cx_pct - w_pct / 2) / 100 * w))
        y1 = max(0, int((cy_pct - h_pct / 2) / 100 * h))
        x2 = min(w, int((cx_pct + w_pct / 2) / 100 * w))
        y2 = min(h, int((cy_pct + h_pct / 2) / 100 * h))

        conf = det.get('confidence', 0.5)
        level = det.get('level', 'medium')
        obj_type = det.get('type', 'unknown')

        color = {'high': (0, 0, 255), 'medium': (0, 140, 255), 'low': (0, 200, 255)}.get(level, (0, 200, 255))

        corner = min(20, (x2 - x1) // 3, (y2 - y1) // 3)
        thick = 3 if level == 'high' else 2
        for (px, py), (dx, dy) in [
            ((x1, y1), (corner, 0)), ((x1, y1), (0, corner)),
            ((x2, y1), (-corner, 0)), ((x2, y1), (0, corner)),
            ((x1, y2), (corner, 0)), ((x1, y2), (0, -corner)),
            ((x2, y2), (-corner, 0)), ((x2, y2), (0, -corner)),
        ]:
            cv2.line(result, (px, py), (px + dx, py + dy), color, thick, cv2.LINE_AA)

        for i in range(x1 + corner, x2 - corner, 6):
            cv2.line(result, (i, y1), (i + 3, y1), color, 1)
            cv2.line(result, (i, y2), (i + 3, y2), color, 1)
        for i in range(y1 + corner, y2 - corner, 6):
            cv2.line(result, (x1, i), (x1, i + 3), color, 1)
            cv2.line(result, (x2, i), (x2, i + 3), color, 1)

        type_names = {'plastic_bag': 'Plastic Bag', 'bottle': 'Bottle', 'paper': 'Paper',
                      'debris': 'Debris', 'cloth': 'Cloth', 'other': 'Object'}
        label = f"{type_names.get(obj_type, obj_type)} {conf:.0%}"
        (lw, lh), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        overlay = result.copy()
        cv2.rectangle(overlay, (x1, y1 - lh - 10), (x1 + lw + 10, y1), color, -1)
        cv2.addWeighted(overlay, 0.8, result, 0.2, 0, result)
        cv2.putText(result, label, (x1 + 5, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

        bar_w = x2 - x1
        cv2.rectangle(result, (x1, y2 + 3), (x1 + bar_w, y2 + 7), (40, 40, 40), -1)
        cv2.rectangle(result, (x1, y2 + 3), (x1 + int(bar_w * conf), y2 + 7), color, -1)

    overlay = result.copy()
    cv2.rectangle(overlay, (0, 0), (w, 32), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.5, result, 0.5, 0, result)
    cv2.putText(result, "AI VISION", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1, cv2.LINE_AA)
    n = len(detections)
    status = f"Detected: {n} object{'s' if n != 1 else ''}" if n > 0 else "No foreign objects"
    cv2.putText(result, status, (w - 300, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255) if n > 0 else (0, 255, 0), 1, cv2.LINE_AA)

    return result
