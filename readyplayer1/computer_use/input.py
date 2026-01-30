"""Input injection abstraction."""
from __future__ import annotations

import logging
import os
import shutil
import time
from typing import Any, Iterable

from ..controller.primitives import serialize_primitives


class InputController:
    def __init__(self, screen_size: tuple[int, int] | None = None) -> None:
        self._mouse = None
        self._keyboard = None
        self._screen_size = screen_size or (1920, 1080)
        try:  # pragma: no cover - optional
            from pynput import mouse, keyboard  # type: ignore

            self._mouse = mouse.Controller()
            self._keyboard = keyboard.Controller()
            self._button = mouse.Button
            self._keys = keyboard.Key
        except Exception:
            self._mouse = None
            self._keyboard = None
            self._button = None
            self._keys = None

    def apply(self, action: dict[str, Any]) -> None:
        action_type = action.get("type")
        if action_type == "move":
            self.move(action.get("x"), action.get("y"))
        elif action_type == "click":
            self.click(action.get("x"), action.get("y"))
        elif action_type == "key":
            self.key(action.get("key"))

    def move(self, x: float | int | None, y: float | int | None) -> None:
        if self._mouse is None or x is None or y is None:
            return
        px, py = self._resolve_xy(x, y)
        try:
            self._mouse.position = (px, py)
        except Exception:
            return

    def click(self, x: float | int | None, y: float | int | None, button: str = "left") -> None:
        if self._mouse is None:
            return
        if x is not None and y is not None:
            self.move(x, y)
        btn = self._button.left if self._button and button == "left" else self._button.right if self._button else None
        if btn:
            try:
                self._mouse.click(btn, 1)
            except Exception:
                return

    def key(self, key_name: str | None) -> None:
        if self._keyboard is None or not key_name:
            return
        key_name = key_name.lower()
        key = None
        if self._keys:
            key = getattr(self._keys, key_name, None)
        try:
            if key is not None:
                self._keyboard.press(key)
                self._keyboard.release(key)
            else:
                self._keyboard.type(key_name)
        except Exception:
            return

    def key_down(self, key_name: str | None) -> None:
        if self._keyboard is None or not key_name:
            return
        key_name = key_name.lower()
        key = None
        if self._keys:
            key = getattr(self._keys, key_name, None)
        try:
            if key is not None:
                self._keyboard.press(key)
            else:
                self._keyboard.type(key_name)
        except Exception:
            return

    def key_up(self, key_name: str | None) -> None:
        if self._keyboard is None or not key_name:
            return
        key_name = key_name.lower()
        key = None
        if self._keys:
            key = getattr(self._keys, key_name, None)
        try:
            if key is not None:
                self._keyboard.release(key)
        except Exception:
            return

    def mouse_down(self, button: str = "left") -> None:
        if self._mouse is None or not self._button:
            return
        btn = self._button.left if button == "left" else self._button.right
        try:
            self._mouse.press(btn)
        except Exception:
            return

    def mouse_up(self, button: str = "left") -> None:
        if self._mouse is None or not self._button:
            return
        btn = self._button.left if button == "left" else self._button.right
        try:
            self._mouse.release(btn)
        except Exception:
            return

    def _resolve_xy(self, x: float | int, y: float | int) -> tuple[int, int]:
        width, height = self._screen_size
        if 0.0 <= float(x) <= 1.0 and 0.0 <= float(y) <= 1.0:
            return int(float(x) * width), int(float(y) * height)
        return int(x), int(y)


def apply_primitives(
    primitives: Iterable[dict[str, Any]] | None,
    *,
    backend: str = "noop",
    dry_run: bool = False,
    controller: InputController | None = None,
    logger: logging.Logger | None = None,
) -> list[dict[str, Any]]:
    if primitives is None:
        return []
    serialized = serialize_primitives(primitives)

    if logger:
        logger.info("primitives: %s", serialized)

    if dry_run or backend == "noop":
        return serialized

    if backend == "pynput":
        controller = controller or InputController()
        for prim in serialized:
            _apply_pynput(controller, prim)
        return serialized

    if backend == "xdotool":
        if not shutil.which("xdotool"):
            if logger:
                logger.warning("xdotool not available")
            return serialized
        if os.getenv("WAYLAND_DISPLAY") and not os.getenv("DISPLAY"):
            if logger:
                logger.warning("xdotool requires X11; Wayland detected")
            return serialized
        for prim in serialized:
            _apply_xdotool(prim)
        return serialized

    return serialized


def _apply_pynput(controller: InputController, prim: dict[str, Any]) -> None:
    ptype = prim.get("type")
    if ptype == "WAIT":
        time.sleep(float(prim.get("ms", 0)) / 1000.0)
        return
    if ptype == "KEY_DOWN":
        controller.key_down(prim.get("key"))
        return
    if ptype == "KEY_UP":
        controller.key_up(prim.get("key"))
        return
    if ptype == "TYPE":
        controller.key(prim.get("text"))
        return
    if ptype == "TAP":
        controller.move(prim.get("x"), prim.get("y"))
        controller.mouse_down()
        time.sleep(float(prim.get("ms", 50)) / 1000.0)
        controller.mouse_up()
        return
    if ptype == "TOUCH_DOWN":
        controller.move(prim.get("x"), prim.get("y"))
        controller.mouse_down()
        return
    if ptype == "TOUCH_MOVE":
        controller.move(prim.get("x"), prim.get("y"))
        return
    if ptype == "TOUCH_UP":
        controller.mouse_up()
        return


def _apply_xdotool(prim: dict[str, Any]) -> None:
    import subprocess

    ptype = prim.get("type")
    if ptype == "WAIT":
        time.sleep(float(prim.get("ms", 0)) / 1000.0)
        return
    if ptype == "KEY_DOWN":
        subprocess.run(["xdotool", "keydown", str(prim.get("key"))], check=False)
        return
    if ptype == "KEY_UP":
        subprocess.run(["xdotool", "keyup", str(prim.get("key"))], check=False)
        return
    if ptype == "TYPE":
        subprocess.run(["xdotool", "type", "--delay", "1", str(prim.get("text"))], check=False)
        return
    if ptype == "TAP":
        subprocess.run(["xdotool", "mousemove", str(prim.get("x")), str(prim.get("y"))], check=False)
        subprocess.run(["xdotool", "click", "1"], check=False)
        return
    if ptype == "TOUCH_DOWN":
        subprocess.run(["xdotool", "mousemove", str(prim.get("x")), str(prim.get("y"))], check=False)
        subprocess.run(["xdotool", "mousedown", "1"], check=False)
        return
    if ptype == "TOUCH_MOVE":
        subprocess.run(["xdotool", "mousemove", str(prim.get("x")), str(prim.get("y"))], check=False)
        return
    if ptype == "TOUCH_UP":
        subprocess.run(["xdotool", "mouseup", "1"], check=False)
        return
