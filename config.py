"""Configuration constants and default values for P&ID Simulator."""

# Fluid colors
FLUID_COLORS = {
    "mixed": "#FF8C00",    # Orange
    "gas": "#00BFFF",      # Light Blue
    "liquid": "#8B4513",   # Dark Brown
    "none": "#808080",     # Gray
}

# Animation speeds (particles per second)
ANIMATION_SPEEDS = {
    "mixed": 15,
    "gas": 25,
    "liquid": 8,
    "none": 0,
}

# Default component parameters
DEFAULT_SEPARATOR_GAS_FRACTION = 0.4
DEFAULT_SEPARATOR_MAX_CAPACITY = 1500  # m³/hr

DEFAULT_COMPRESSOR_MAX_FLOW = 800  # m³/hr
DEFAULT_COMPRESSOR_RATIO = 3.0

DEFAULT_VALVE_OPENING = 100  # percent

DEFAULT_INPUT_FLOW = 1000  # m³/hr

# Canvas dimensions
CANVAS_WIDTH = 800
CANVAS_HEIGHT = 500

# Component sizes
COMPONENT_SIZES = {
    "separator": {"width": 60, "height": 100},
    "compressor": {"width": 50, "height": 50},
    "valve": {"width": 40, "height": 30},
    "input": {"width": 30, "height": 30},
    "output": {"width": 30, "height": 30},
}

# UI Theme colors (dark theme)
THEME = {
    "background": "#1a1a2e",
    "surface": "#16213e",
    "primary": "#0f3460",
    "accent": "#e94560",
    "text": "#eaeaea",
    "text_dim": "#a0a0a0",
}
