"""Canonical input primitives (touch + keyboard)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Union


@dataclass
class Tap:
    x: int
    y: int
    ms: int = 80
    type: str = "TAP"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "x": int(self.x), "y": int(self.y), "ms": int(self.ms)}


@dataclass
class TouchDown:
    id: int
    x: int
    y: int
    type: str = "TOUCH_DOWN"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "id": int(self.id), "x": int(self.x), "y": int(self.y)}


@dataclass
class TouchMove:
    id: int
    x: int
    y: int
    type: str = "TOUCH_MOVE"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "id": int(self.id), "x": int(self.x), "y": int(self.y)}


@dataclass
class TouchUp:
    id: int
    type: str = "TOUCH_UP"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "id": int(self.id)}


@dataclass
class KeyDown:
    key: str
    type: str = "KEY_DOWN"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "key": str(self.key)}


@dataclass
class KeyUp:
    key: str
    type: str = "KEY_UP"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "key": str(self.key)}


@dataclass
class TypeText:
    text: str
    type: str = "TYPE"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "text": str(self.text)}


@dataclass
class Wait:
    ms: int
    type: str = "WAIT"

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "ms": int(self.ms)}


TouchPrimitive = Union[Tap, TouchDown, TouchMove, TouchUp, Wait]
KeyPrimitive = Union[KeyDown, KeyUp, TypeText, Wait]
Primitive = Union[TouchPrimitive, KeyPrimitive]


def primitive_to_dict(primitive: Primitive | dict[str, Any]) -> dict[str, Any]:
    if isinstance(primitive, dict):
        return dict(primitive)
    if hasattr(primitive, "to_dict"):
        return primitive.to_dict()  # type: ignore
    return {"type": "UNKNOWN"}


def serialize_primitives(primitives: Iterable[Primitive | dict[str, Any]]) -> list[dict[str, Any]]:
    return [primitive_to_dict(p) for p in primitives]
