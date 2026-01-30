"""Profile loading and validation for controller mappings."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .action import VALID_BUTTONS


SUPPORTED_VERSION = 1


class ProfileError(ValueError):
    pass


def load_profile(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise ProfileError(f"profile not found: {path}")

    if path.suffix.lower() in {".json"}:
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        try:
            import yaml  # type: ignore
        except Exception as exc:
            raise ProfileError("pyyaml not installed; cannot load YAML profiles") from exc
        data = yaml.safe_load(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ProfileError("profile must be a mapping")

    errors = validate_profile(data)
    if errors:
        raise ProfileError("; ".join(errors))
    return data


def validate_profile(profile: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    version = profile.get("version")
    if version != SUPPORTED_VERSION:
        errors.append("unsupported version")
    if not profile.get("profile_name"):
        errors.append("missing profile_name")

    touch = profile.get("touch")
    keyboard = profile.get("keyboard")

    if touch is None and keyboard is None:
        errors.append("profile must include touch or keyboard mapping")

    if isinstance(touch, dict):
        _validate_touch(touch, errors)
    elif touch is not None:
        errors.append("touch must be a dict")

    if isinstance(keyboard, dict):
        _validate_keyboard(keyboard, errors)
    elif keyboard is not None:
        errors.append("keyboard must be a dict")

    screen = profile.get("screen")
    if screen is not None:
        if not isinstance(screen, dict):
            errors.append("screen must be a dict")
        else:
            if "width" in screen and int(screen["width"]) <= 0:
                errors.append("screen width must be positive")
            if "height" in screen and int(screen["height"]) <= 0:
                errors.append("screen height must be positive")

    return errors


def profile_screen_size(profile: dict[str, Any], fallback: tuple[int, int] | None = None) -> tuple[int, int]:
    screen = profile.get("screen") or {}
    if "width" in screen and "height" in screen:
        return int(screen["width"]), int(screen["height"])
    if fallback:
        return fallback
    raise ProfileError("screen size not specified")


def normalized_point_to_px(x: float, y: float, width: int, height: int) -> tuple[int, int]:
    _validate_norm(x)
    _validate_norm(y)
    return int(x * width), int(y * height)


def normalized_region_to_px(region: dict[str, Any], width: int, height: int) -> tuple[int, int, int, int]:
    return (
        int(region["x0"] * width),
        int(region["y0"] * height),
        int(region["x1"] * width),
        int(region["y1"] * height),
    )


def profile_name_version(profile: dict[str, Any]) -> tuple[str, int]:
    return str(profile.get("profile_name")), int(profile.get("version", SUPPORTED_VERSION))


def _validate_touch(touch: dict[str, Any], errors: list[str]) -> None:
    has_mapping = False
    if "left_stick_region" in touch:
        _validate_region(touch["left_stick_region"], "left_stick_region", errors)
        has_mapping = True
    if "right_stick_region" in touch:
        _validate_region(touch["right_stick_region"], "right_stick_region", errors)
        has_mapping = True

    buttons = touch.get("buttons")
    if buttons is not None:
        if not isinstance(buttons, dict):
            errors.append("touch.buttons must be a dict")
        else:
            if buttons:
                has_mapping = True
            for name, point in buttons.items():
                if name not in VALID_BUTTONS:
                    errors.append(f"unknown button: {name}")
                if not isinstance(point, dict):
                    errors.append(f"button {name} must be a dict")
                    continue
                _validate_point(point, f"button {name}", errors)

    dpad = touch.get("dpad")
    if dpad is not None and not isinstance(dpad, dict):
        errors.append("touch.dpad must be a dict")
    if isinstance(dpad, dict) and dpad.get("enabled"):
        has_mapping = True

    deadzone = touch.get("deadzone")
    if deadzone is not None:
        _validate_range(deadzone, 0.0, 1.0, "touch.deadzone", errors)

    stick_max_radius = touch.get("stick_max_radius")
    if stick_max_radius is not None:
        _validate_range(stick_max_radius, 0.0, 1.0, "touch.stick_max_radius", errors)

    if not has_mapping:
        errors.append("touch mapping requires stick regions, buttons, or dpad")


def _validate_keyboard(keyboard: dict[str, Any], errors: list[str]) -> None:
    mapping = keyboard.get("stick_to_wasd")
    if mapping is None:
        errors.append("keyboard.stick_to_wasd required")
        return
    if not isinstance(mapping, dict):
        errors.append("keyboard.stick_to_wasd must be a dict")
        return

    for key in ("up", "down", "left", "right"):
        if key not in mapping:
            errors.append(f"keyboard.stick_to_wasd missing {key}")

    deadzone = mapping.get("deadzone")
    if deadzone is not None:
        _validate_range(deadzone, 0.0, 1.0, "keyboard.stick_to_wasd.deadzone", errors)

    buttons = keyboard.get("buttons")
    if buttons is not None:
        if not isinstance(buttons, dict):
            errors.append("keyboard.buttons must be a dict")
        else:
            for name in buttons.keys():
                if name not in VALID_BUTTONS:
                    errors.append(f"unknown button: {name}")


def _validate_region(region: Any, label: str, errors: list[str]) -> None:
    if not isinstance(region, dict):
        errors.append(f"{label} must be a dict")
        return
    for key in ("x0", "y0", "x1", "y1"):
        if key not in region:
            errors.append(f"{label} missing {key}")
            return
        _validate_norm(region[key], f"{label}.{key}", errors)

    if region["x0"] >= region["x1"]:
        errors.append(f"{label} x0 must be < x1")
    if region["y0"] >= region["y1"]:
        errors.append(f"{label} y0 must be < y1")


def _validate_point(point: dict[str, Any], label: str, errors: list[str]) -> None:
    for key in ("x", "y"):
        if key not in point:
            errors.append(f"{label} missing {key}")
            return
        _validate_norm(point[key], f"{label}.{key}", errors)


def _validate_range(value: Any, low: float, high: float, label: str, errors: list[str]) -> None:
    try:
        val = float(value)
    except Exception:
        errors.append(f"{label} must be numeric")
        return
    if val < low or val > high:
        errors.append(f"{label} must be between {low} and {high}")


def _validate_norm(value: Any, label: str = "", errors: list[str] | None = None) -> None:
    try:
        val = float(value)
    except Exception as exc:
        if errors is None:
            raise ProfileError(f"{label} must be numeric") from exc
        errors.append(f"{label} must be numeric")
        return
    if val < 0.0 or val > 1.0:
        if errors is None:
            raise ProfileError(f"{label} must be between 0 and 1")
        errors.append(f"{label} must be between 0 and 1")
