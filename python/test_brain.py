"""カタログを使ったダミー脳のモデル選択を確認する。"""

import unittest

try:
    from .brain import decide
    from .catalog import MODELS, available_models
except ImportError:
    from brain import decide
    from catalog import MODELS, available_models


class DecideTests(unittest.TestCase):
    def setUp(self):
        self.room_state = {
            "bounds": {"x": [-3, 3], "z": [-3, 3]},
            "spawn_height": 2.0,
            "items": [],
        }

    def assert_selects(self, comment, model_name):
        decision = decide(comment, self.room_state)
        self.assertEqual(decision["action"], "spawn")
        self.assertEqual(decision["item"]["model"], model_name)
        self.assertEqual(
            decision["item"]["target_height_m"],
            MODELS[model_name]["default_height_m"],
        )

    def test_selects_box(self):
        self.assert_selects("箱を置いて", "Box")

    def test_selects_water_bottle(self):
        self.assert_selects("ボトル", "WaterBottle")

    def test_selects_avocado(self):
        self.assert_selects("アボカド", "Avocado")

    def test_selects_duck_case_insensitively(self):
        self.assert_selects("DUCK", "Duck")

    def test_earliest_keyword_wins(self):
        self.assert_selects("アヒルと箱", "Duck")

    def test_unmatched_comment_has_no_action(self):
        decision = decide("椅子を置いて", self.room_state)
        self.assertEqual(decision["action"], "none")
        self.assertNotIn("item", decision)

    def test_missing_model_file_is_not_selected(self):
        # 利用可能な実ファイルだけで選択することを確認する。
        available = available_models()
        for name, info in MODELS.items():
            if name not in available:
                decision = decide(info["keywords"][0], self.room_state)
                self.assertEqual(decision["action"], "none")


if __name__ == "__main__":
    unittest.main()
