"""AI Vision processing module for P&ID analysis using Google Gemini."""

import json
import os
from typing import Optional
from google import genai
from google.genai import types


VISION_PROMPT = """Analyze this hand-drawn P&ID (Piping and Instrumentation Diagram) and extract all components and connections.

Identify the following component types:
1. **Separators** (V-xxx): Vertical cylinders/vessels that separate gas from liquid
2. **Compressors** (C-xxx): Circles with arrows, used for gas compression
3. **Valves** (XV-xxx, FV-xxx): Bowtie/hourglass shapes that control flow
4. **Input points**: Where flow enters the system (usually labeled "INLET" or has an arrow pointing in)
5. **Output points**: Where flow exits (labeled "OUTLET", "GAS OUT", "OIL OUT", etc.)

For each component, determine:
- Its type
- A unique ID (use labels if visible, otherwise generate like SEP-1, COMP-1, VALVE-1)
- Approximate x,y position (assume canvas is 800x500 pixels, origin top-left)
- Any visible label

For connections (pipes):
- Identify which components are connected
- Determine flow direction (follow arrows)
- Identify fluid type based on context:
  - "mixed" for inlet streams before separation
  - "gas" for streams from top of separators or going to compressors
  - "liquid" for streams from bottom of separators
- For separators, specify if connection is from "top" (gas) or "bottom" (liquid) port

Return ONLY valid JSON in this exact format (no markdown, no explanation):
{
  "components": [
    {"id": "INPUT", "type": "input", "x": 50, "y": 200, "label": "Inlet", "fluid": "mixed"},
    {"id": "SEP-1", "type": "separator", "x": 200, "y": 200, "label": "V-101"},
    {"id": "COMP-1", "type": "compressor", "x": 400, "y": 100, "label": "C-101"},
    {"id": "VALVE-1", "type": "valve", "x": 120, "y": 200, "label": "XV-101"},
    {"id": "OUTPUT-GAS", "type": "output", "x": 550, "y": 100, "label": "Gas Out", "fluid": "gas"},
    {"id": "OUTPUT-OIL", "type": "output", "x": 400, "y": 350, "label": "Oil Out", "fluid": "liquid"}
  ],
  "connections": [
    {"from": "INPUT", "to": "VALVE-1", "fluid": "mixed"},
    {"from": "VALVE-1", "to": "SEP-1", "fluid": "mixed"},
    {"from": "SEP-1", "to": "COMP-1", "fluid": "gas", "port": "top"},
    {"from": "SEP-1", "to": "OUTPUT-OIL", "fluid": "liquid", "port": "bottom"},
    {"from": "COMP-1", "to": "OUTPUT-GAS", "fluid": "gas"}
  ]
}

Important:
- Always include at least one INPUT component where flow enters
- Always include OUTPUT components for each exit point
- Ensure every component is connected (no orphans)
- Position components logically based on the drawing layout
- Use reasonable spacing (components should be 100-200 pixels apart)
"""


def analyze_pid_image(image_bytes: bytes, api_key: Optional[str] = None) -> dict:
    """
    Analyze a P&ID image using Google Gemini Vision API.

    Args:
        image_bytes: The image file content as bytes
        api_key: Optional Gemini API key (uses GOOGLE_API_KEY env var if not provided)

    Returns:
        Dictionary containing components and connections
    """
    # Configure API
    key = api_key or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise ValueError("No API key provided. Set GOOGLE_API_KEY environment variable or pass api_key parameter.")

    # Create client with API key
    client = genai.Client(api_key=key)

    # Create image part using the new types
    image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/png")

    # Generate response using Gemini Flash for cost efficiency
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[VISION_PROMPT, image_part]
    )

    # Extract JSON from response
    response_text = response.text.strip()

    # Clean up response if it contains markdown code blocks
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        # Remove first and last lines (```json and ```)
        json_lines = []
        in_json = False
        for line in lines:
            if line.startswith("```") and not in_json:
                in_json = True
                continue
            elif line.startswith("```") and in_json:
                break
            elif in_json:
                json_lines.append(line)
        response_text = "\n".join(json_lines)

    # Parse JSON
    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse vision API response as JSON: {e}\nResponse: {response_text}")

    # Validate structure
    if "components" not in result or "connections" not in result:
        raise ValueError("Invalid response structure: missing 'components' or 'connections'")

    return result


def create_demo_system() -> dict:
    """Create a demo P&ID system for testing without API call."""
    return {
        "components": [
            {"id": "INPUT", "type": "input", "x": 50, "y": 250, "label": "Inlet", "fluid": "mixed"},
            {"id": "VALVE-1", "type": "valve", "x": 150, "y": 250, "label": "XV-101"},
            {"id": "SEP-1", "type": "separator", "x": 300, "y": 250, "label": "V-101"},
            {"id": "COMP-1", "type": "compressor", "x": 500, "y": 150, "label": "C-101"},
            {"id": "VALVE-2", "type": "valve", "x": 450, "y": 350, "label": "XV-102"},
            {"id": "OUTPUT-GAS", "type": "output", "x": 650, "y": 150, "label": "Gas Out", "fluid": "gas"},
            {"id": "OUTPUT-OIL", "type": "output", "x": 600, "y": 350, "label": "Oil Out", "fluid": "liquid"},
        ],
        "connections": [
            {"from": "INPUT", "to": "VALVE-1", "fluid": "mixed"},
            {"from": "VALVE-1", "to": "SEP-1", "fluid": "mixed"},
            {"from": "SEP-1", "to": "COMP-1", "fluid": "gas", "port": "top"},
            {"from": "SEP-1", "to": "VALVE-2", "fluid": "liquid", "port": "bottom"},
            {"from": "COMP-1", "to": "OUTPUT-GAS", "fluid": "gas"},
            {"from": "VALVE-2", "to": "OUTPUT-OIL", "fluid": "liquid"},
        ]
    }
