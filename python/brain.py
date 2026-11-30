"""入力コメントを配置判断へ変換するルールベースのダミー脳。"""

import random

try:
    from .catalog import MODELS, available_models
except ImportError:
    from catalog import MODELS, available_models


def decide(comment: str, room_state: dict) -> dict:
    """配置判断関数。将来はこの関数だけをLLM呼び出しへ差し替える。"""
    lowered = comment.casefold()
    enabled_models = available_models()
    # 各キーワードの出現位置を調べ、コメント内で最初に現れるモデルを選ぶ。
    candidates = []
    for name, info in MODELS.items():
        if name not in enabled_models:
            continue
        for keyword in info["keywords"]:
            index = lowered.find(keyword.casefold())
            if index >= 0:
                candidates.append((index, name))

    if not candidates:
        return {"say": "それは置けないみたい", "action": "none"}

    _, model_name = min(candidates, key=lambda candidate: candidate[0])
    model_info = MODELS[model_name]
    bounds = room_state["bounds"]
    spawn_height = room_state["spawn_height"]
    return {
        "say": f"{model_info['label']}を置くね！",
        "action": "spawn",
        "item": {
            "model": model_name,
            "position": [
                random.uniform(bounds["x"][0], bounds["x"][1]),
                spawn_height,
                random.uniform(bounds["z"][0], bounds["z"][1]),
            ],
            "target_height_m": model_info["default_height_m"],
        },
    }
