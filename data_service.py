"""Compatibility shim: historical CSV access is intentionally disabled at runtime."""


def load_properties():
    raise RuntimeError("Historical CSV access is disabled in live-only EstateAI mode. Use Square Yards MCP live listings.")


def filter_properties(*args, **kwargs):
    raise RuntimeError("Historical CSV filtering is disabled in live-only EstateAI mode. Use Square Yards MCP live listings.")


def records_for_display(*args, **kwargs):
    return []
