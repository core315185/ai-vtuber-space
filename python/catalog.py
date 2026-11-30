"""配置可能なモデルの情報とモデルファイルの場所をまとめて管理する。"""

from pathlib import Path


MODELS = {
    "Duck": {
        "label": "アヒル",
        "keywords": ("アヒル", "ダック", "duck"),
        "default_height_m": 0.5,
        "file": "Duck.glb",
    },
    "Box": {
        "label": "箱",
        "keywords": ("箱", "ボックス", "box"),
        "default_height_m": 0.4,
        "file": "Box.glb",
    },
    "WaterBottle": {
        "label": "ボトル",
        "keywords": ("ボトル", "水筒", "bottle"),
        "default_height_m": 0.3,
        "file": "WaterBottle.glb",
    },
    "Avocado": {
        "label": "アボカド",
        "keywords": ("アボカド", "avocado"),
        "default_height_m": 0.15,
        "file": "Avocado.glb",
    },
}


def _model_paths() -> dict[str, Path]:
    """モデル名からリポジトリ内のGLBパスを組み立てる。"""
    models_dir = Path(__file__).resolve().parent.parent / "models"
    return {name: models_dir / info["file"] for name, info in MODELS.items()}


def available_models() -> dict[str, str]:
    """実ファイルが存在するモデルだけを名前と絶対パスで返す。"""
    return {
        name: str(path.resolve())
        for name, path in _model_paths().items()
        if path.is_file()
    }


def missing_models() -> list[str]:
    """GLBファイルが見つからないモデル名を一覧で返す。"""
    return [name for name, path in _model_paths().items() if not path.is_file()]
