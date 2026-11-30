"""VOICEVOXワーカーをネットワークや実音声なしで確認するテスト。"""

import asyncio
import threading
import unittest

try:
    from .voice import Voice
except ImportError:
    from voice import Voice


class VoiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_items_are_processed_in_order(self):
        synthesized = []
        played = []

        def synth(text, speaker, base_url, timeout):
            synthesized.append(text)
            return text.encode("utf-8")

        voice = Voice(synth=synth, player=played.append, mode="play")
        await voice.start()
        voice.say("one")
        voice.say("two")
        voice.say("three")
        await voice.stop()

        self.assertEqual(synthesized, ["one", "two", "three"])
        self.assertEqual(played, [b"one", b"two", b"three"])

    async def test_full_queue_discards_oldest_waiting_item(self):
        started = threading.Event()
        release = threading.Event()
        played = []

        def synth(text, speaker, base_url, timeout):
            if text == "first":
                started.set()
                release.wait(timeout=2)
            return text.encode("utf-8")

        voice = Voice(synth=synth, player=played.append, mode="play")
        await voice.start()
        voice.say("first")
        self.assertTrue(await asyncio.to_thread(started.wait, 1))

        voice.say("old")
        voice.say("third")
        voice.say("fourth")
        voice.say("newest")
        release.set()
        await voice.stop()

        self.assertEqual(
            played, [b"first", b"third", b"fourth", b"newest"]
        )

    async def test_synthesis_error_does_not_stop_worker_or_escape_say(self):
        synthesized = []
        played = []

        def synth(text, speaker, base_url, timeout):
            synthesized.append(text)
            if text == "fails":
                raise RuntimeError("engine unavailable")
            return text.encode("utf-8")

        voice = Voice(synth=synth, player=played.append, mode="play")
        await voice.start()
        voice.say("fails")
        voice.say("continues")
        await voice.stop()

        self.assertEqual(synthesized, ["fails", "continues"])
        self.assertEqual(played, [b"continues"])

    async def test_off_mode_does_not_call_synth_or_player(self):
        calls = []
        voice = Voice(
            synth=lambda *args: calls.append("synth"),
            player=lambda *args: calls.append("player"),
            mode="off",
        )
        await voice.start()
        voice.say("hello")
        await voice.stop()
        self.assertEqual(calls, [])

    async def test_empty_and_whitespace_text_are_ignored(self):
        synthesized = []
        voice = Voice(
            synth=lambda text, *args: synthesized.append(text) or b"wav",
            player=lambda wav: None,
            mode="play",
        )
        await voice.start()
        voice.say("")
        voice.say("   \t  ")
        await voice.stop()
        self.assertEqual(synthesized, [])

    async def test_long_text_is_truncated(self):
        synthesized = []
        voice = Voice(
            synth=lambda text, *args: synthesized.append(text) or b"wav",
            player=lambda wav: None,
            mode="play",
        )
        await voice.start()
        voice.say("x" * 150)
        await voice.stop()
        self.assertEqual(synthesized, ["x" * 100])


if __name__ == "__main__":
    unittest.main()
