"""Pace pointer moves so that the cursor glides on the TV.

Phones deliver motion in bursts (Wi-Fi power saving, browser timers). Forwarding
each burst as one jump looks jerky, so moves are queued here and sent to the TV
in small steps at a steady rate.
"""

import asyncio
from collections.abc import Awaitable, Callable
import struct

PERIOD = 1 / 60
SHARE = 0.5  # part of the remaining distance covered by each step
MAX_PENDING = 2000  # pixels; more than a screen width means the link is stuck
MAX_CLICKS = 5  # a burst of taps; more means the TV does not follow
FLAG_CLICK = 1

FRAME = struct.Struct("<hhB")


def decode(payload: bytes) -> tuple[int, int, bool]:
    """Decode a frame from the card: dx, dy (int16, little endian) and flags."""
    d_x, d_y, flags = FRAME.unpack(payload)
    return d_x, d_y, bool(flags & FLAG_CLICK)


def next_step(remaining: int) -> int:
    """Return the whole number of pixels to cover now."""
    step = int(remaining * SHARE)
    if step == 0 and remaining:
        return 1 if remaining > 0 else -1
    return step


class PointerPacer:
    """Send queued moves and clicks to one TV."""

    def __init__(
        self,
        move: Callable[[int, int], Awaitable[None]],
        click: Callable[[], Awaitable[None]],
    ) -> None:
        """Initialize the pacer."""
        self._move = move
        self._click = click
        self._x = 0
        self._y = 0
        self._clicks = 0
        self._wake = asyncio.Event()

    def push(self, d_x: int, d_y: int, click: bool = False) -> None:
        """Queue a move, followed by a click if requested."""
        self._x = max(-MAX_PENDING, min(MAX_PENDING, self._x + d_x))
        self._y = max(-MAX_PENDING, min(MAX_PENDING, self._y + d_y))
        self._clicks = min(MAX_CLICKS, self._clicks + click)
        self._wake.set()

    def clear(self) -> None:
        """Drop everything that was queued."""
        self._x = self._y = self._clicks = 0
        self._wake.clear()

    async def run(self) -> None:
        """Send what is queued, until cancelled."""
        loop = asyncio.get_running_loop()
        due = 0.0
        while True:
            await self._wake.wait()
            if (delay := due - loop.time()) > 0:
                await asyncio.sleep(delay)
            due = max(due, loop.time() - PERIOD) + PERIOD
            if self._clicks:
                # Click where the user aimed: finish the move first.
                d_x, d_y, self._x, self._y = self._x, self._y, 0, 0
                self._clicks -= 1
                if d_x or d_y:
                    await self._move(d_x, d_y)
                await self._click()
            elif self._x or self._y:
                d_x, d_y = next_step(self._x), next_step(self._y)
                self._x -= d_x
                self._y -= d_y
                await self._move(d_x, d_y)
            if not (self._x or self._y or self._clicks):
                self._wake.clear()
