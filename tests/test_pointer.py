"""Tests for the pacing of pointer moves. Run: python -m unittest discover -s tests"""

import asyncio
import importlib.util
from pathlib import Path
import struct
import time
import unittest

PATH = Path(__file__).parents[1] / "custom_components/webostv_air_pointer/pointer.py"
spec = importlib.util.spec_from_file_location("pointer", PATH)
pointer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pointer)


async def play(script, settle=0.4):
    """Run a script against the pacer and return what the TV received."""
    sent = []

    async def move(x, y):
        sent.append((time.perf_counter(), x, y))

    async def click():
        sent.append((time.perf_counter(), "click", None))

    pacer = pointer.PointerPacer(move, click)
    task = asyncio.create_task(pacer.run())
    await script(pacer)
    await asyncio.sleep(settle)
    task.cancel()
    return sent


class PointerTest(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(pointer.decode(struct.pack("<hhB", -12, 300, 1)), (-12, 300, True))
        with self.assertRaises(struct.error):
            pointer.decode(b"abc")

    def test_burst_is_split_and_complete(self):
        async def script(pacer):
            pacer.push(100, -37)

        sent = asyncio.run(play(script))
        self.assertEqual((sum(s[1] for s in sent), sum(s[2] for s in sent)), (100, -37))
        self.assertGreater(len(sent), 4)
        self.assertLessEqual(max(abs(s[1]) for s in sent), 50)

    def test_click_comes_after_the_whole_move(self):
        async def script(pacer):
            pacer.push(40, 0)
            pacer.push(0, 0, True)

        sent = asyncio.run(play(script))
        self.assertEqual([s[1] for s in sent], [40, "click"])

    def test_clear_and_limit(self):
        async def script(pacer):
            pacer.push(30000, 0)
            pacer.push(30000, 0)
            self.assertEqual(pacer._x, pointer.MAX_PENDING)
            pacer.clear()

        self.assertEqual(asyncio.run(play(script)), [])

    def test_queued_clicks_are_limited(self):
        async def script(pacer):
            for _ in range(1000):
                pacer.push(0, 0, True)

        sent = asyncio.run(play(script))
        self.assertEqual([s[1] for s in sent], ["click"] * pointer.MAX_CLICKS)

    def test_idle_sends_nothing_and_resumes(self):
        async def script(pacer):
            pacer.push(1, 0)
            await asyncio.sleep(0.1)
            pacer.push(0, 1)

        self.assertEqual([s[1:] for s in asyncio.run(play(script))], [(1, 0), (0, 1)])


if __name__ == "__main__":
    unittest.main()
