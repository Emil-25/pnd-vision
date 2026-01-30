"""SVG rendering module for P&ID visualization with animations."""

from typing import Optional
from components import PIDSystem, Separator, Compressor, Valve, InputNode, OutputNode
from config import FLUID_COLORS, COMPONENT_SIZES


def get_fluid_color(fluid_type: str, flow: float = 1) -> str:
    """Get color for fluid type, gray if no flow."""
    if flow <= 0:
        return FLUID_COLORS["none"]
    return FLUID_COLORS.get(fluid_type, FLUID_COLORS["mixed"])


def _compute_viewbox(system: PIDSystem) -> tuple:
    """Compute a viewBox that fits all components with padding."""
    if not system.components:
        return (0, 0, 800, 500)

    xs = [c.x for c in system.components.values()]
    ys = [c.y for c in system.components.values()]

    min_x = min(xs) - 120
    min_y = min(ys) - 120
    max_x = max(xs) + 120
    max_y = max(ys) + 120

    w = max(max_x - min_x, 400)
    h = max(max_y - min_y, 300)

    return (min_x, min_y, w, h)


def render_separator_svg(comp: Separator, warning: bool = False) -> str:
    size = COMPONENT_SIZES["separator"]
    w, h = size["width"], size["height"]

    glow = 'filter="url(#glow)"' if warning else ""
    stroke = "#e94560" if warning else "#00BFFF"

    return f'''
    <g class="component" data-id="{comp.id}" data-type="separator" transform="translate({comp.x}, {comp.y})">
        <rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="10" ry="10"
              fill="#16213e" stroke="{stroke}" stroke-width="2" {glow}/>
        <ellipse cx="0" cy="{-h/2}" rx="{w/2}" ry="10"
                 fill="#16213e" stroke="{stroke}" stroke-width="2"/>
        <ellipse cx="0" cy="{h/2}" rx="{w/2}" ry="10"
                 fill="#16213e" stroke="{stroke}" stroke-width="2"/>
        <rect x="{-w/2 + 5}" y="10" width="{w-10}" height="{h/2 - 15}" rx="3"
              fill="{FLUID_COLORS['liquid']}" opacity="0.5"/>
        <rect x="{-w/2 + 5}" y="{-h/2 + 15}" width="{w-10}" height="{h/2 - 20}" rx="3"
              fill="{FLUID_COLORS['gas']}" opacity="0.3"/>
        <text x="0" y="{h/2 + 28}" text-anchor="middle" fill="#eaeaea" font-size="12"
              font-family="monospace">{comp.label}</text>
        <!-- Hit area for click -->
        <rect x="{-w/2 - 5}" y="{-h/2 - 5}" width="{w+10}" height="{h+10}"
              fill="transparent" class="click-target"/>
    </g>
    '''


def render_compressor_svg(comp: Compressor, warning: bool = False) -> str:
    size = COMPONENT_SIZES["compressor"]
    r = size["width"] / 2

    glow = 'filter="url(#glow)"' if warning else ""
    stroke = "#e94560" if warning else "#00BFFF"

    return f'''
    <g class="component" data-id="{comp.id}" data-type="compressor" transform="translate({comp.x}, {comp.y})">
        <circle cx="0" cy="0" r="{r}" fill="#16213e" stroke="{stroke}" stroke-width="2" {glow}/>
        <path d="M -12 0 L 8 0 M 3 -7 L 13 0 L 3 7"
              stroke="{FLUID_COLORS['gas']}" stroke-width="2.5" fill="none"/>
        <!-- Dashed ring with SVG animateTransform (no CSS transform-origin issues) -->
        <circle cx="0" cy="0" r="{r-5}" fill="none" stroke="{FLUID_COLORS['gas']}"
                stroke-width="1.5" stroke-dasharray="8 12" opacity="0.6">
            <animateTransform attributeName="transform" type="rotate"
                              from="0" to="360" dur="3s" repeatCount="indefinite"/>
        </circle>
        <text x="0" y="{r + 20}" text-anchor="middle" fill="#eaeaea" font-size="12"
              font-family="monospace">{comp.label}</text>
        <rect x="{-r}" y="{-r}" width="{r*2}" height="{r*2}" fill="transparent" class="click-target"/>
    </g>
    '''


def render_valve_svg(comp: Valve, warning: bool = False) -> str:
    size = COMPONENT_SIZES["valve"]
    w, h = size["width"], size["height"]

    if comp.opening_percent == 0:
        fill = FLUID_COLORS["none"]
    elif comp.opening_percent < 50:
        fill = "#ff6b6b"
    else:
        fill = "#4ecdc4"

    return f'''
    <g class="component" data-id="{comp.id}" data-type="valve" transform="translate({comp.x}, {comp.y})">
        <polygon points="{-w/2},0 0,{-h/2} {w/2},0 0,{h/2}"
                 fill="#16213e" stroke="{fill}" stroke-width="2"/>
        <line x1="{-w/4}" y1="0" x2="{w/4}" y2="0"
              stroke="{fill}" stroke-width="{comp.opening_percent / 20 + 1}"/>
        <text x="0" y="{h/2 + 18}" text-anchor="middle" fill="#eaeaea" font-size="11"
              font-family="monospace">{comp.label}</text>
        <text x="0" y="{h/2 + 32}" text-anchor="middle" fill="#a0a0a0" font-size="10"
              font-family="monospace">{comp.opening_percent:.0f}%</text>
        <rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="transparent" class="click-target"/>
    </g>
    '''


def render_input_svg(comp: InputNode) -> str:
    color = get_fluid_color(comp.fluid_type)

    return f'''
    <g class="component" data-id="{comp.id}" data-type="input" transform="translate({comp.x}, {comp.y})">
        <polygon points="-20,0 0,-15 0,-5 20,-5 20,5 0,5 0,15"
                 fill="{color}" stroke="#eaeaea" stroke-width="1"/>
        <text x="0" y="30" text-anchor="middle" fill="#eaeaea" font-size="12"
              font-family="monospace">{comp.label}</text>
        <text x="0" y="44" text-anchor="middle" fill="#a0a0a0" font-size="10"
              font-family="monospace">{comp.flow_rate:.0f} m³/hr</text>
    </g>
    '''


def render_output_svg(comp: OutputNode, flow: float = 0) -> str:
    color = get_fluid_color(comp.fluid_type, flow)

    return f'''
    <g class="component" data-id="{comp.id}" data-type="output" transform="translate({comp.x}, {comp.y})">
        <polygon points="-20,-5 0,-5 0,-15 20,0 0,15 0,5 -20,5"
                 fill="{color}" stroke="#eaeaea" stroke-width="1"/>
        <text x="0" y="30" text-anchor="middle" fill="#eaeaea" font-size="12"
              font-family="monospace">{comp.label}</text>
        <text x="0" y="44" text-anchor="middle" fill="{color}" font-size="10"
              font-family="monospace">{flow:.0f} m³/hr</text>
    </g>
    '''


def render_pipe_svg(
    from_x: float, from_y: float,
    to_x: float, to_y: float,
    pipe_id: str,
    fluid_type: str,
    flow: float,
    from_port: str = "main",
    to_port: str = "main"
) -> str:
    color = get_fluid_color(fluid_type, flow)

    dx = to_x - from_x
    dy = to_y - from_y
    mid_x = (from_x + to_x) / 2
    mid_y = (from_y + to_y) / 2

    if abs(dx) > 50 and abs(dy) > 50:
        ctrl1_x = from_x + dx * 0.5
        ctrl1_y = from_y
        ctrl2_x = from_x + dx * 0.5
        ctrl2_y = to_y
        path = f"M {from_x} {from_y} C {ctrl1_x} {ctrl1_y}, {ctrl2_x} {ctrl2_y}, {to_x} {to_y}"
    else:
        path = f"M {from_x} {from_y} L {to_x} {to_y}"

    speed = max(0.5, min(4, flow / 500))

    if flow <= 0:
        return f'''
        <g class="pipe" data-id="{pipe_id}">
            <path d="{path}" stroke="{FLUID_COLORS['none']}" stroke-width="4" fill="none" stroke-linecap="round"/>
        </g>
        '''

    return f'''
    <g class="pipe" data-id="{pipe_id}">
        <path d="{path}" stroke="#0f3460" stroke-width="8" fill="none" stroke-linecap="round"/>
        <path d="{path}" stroke="{color}" stroke-width="4" fill="none" stroke-linecap="round"
              stroke-dasharray="10 15">
            <animate attributeName="stroke-dashoffset" from="0" to="-50"
                     dur="{speed}s" repeatCount="indefinite"/>
        </path>
        <text x="{mid_x}" y="{mid_y - 10}" text-anchor="middle" fill="#a0a0a0" font-size="10"
              font-family="monospace">{flow:.0f}</text>
    </g>
    '''


def get_component_port_position(comp, port: str) -> tuple:
    if isinstance(comp, Separator):
        size = COMPONENT_SIZES["separator"]
        if port == "top":
            return (comp.x, comp.y - size["height"]/2 - 15)
        elif port == "bottom":
            return (comp.x, comp.y + size["height"]/2 + 15)
        else:
            return (comp.x - size["width"]/2 - 5, comp.y)
    elif isinstance(comp, Compressor):
        size = COMPONENT_SIZES["compressor"]
        if port == "in":
            return (comp.x - size["width"]/2, comp.y)
        else:
            return (comp.x + size["width"]/2, comp.y)
    elif isinstance(comp, Valve):
        size = COMPONENT_SIZES["valve"]
        if port == "in":
            return (comp.x - size["width"]/2, comp.y)
        else:
            return (comp.x + size["width"]/2, comp.y)
    elif isinstance(comp, InputNode):
        return (comp.x + 20, comp.y)
    elif isinstance(comp, OutputNode):
        return (comp.x - 20, comp.y)
    else:
        return (comp.x, comp.y)


def _build_component_data_js(system: PIDSystem, pipe_flows: dict, output_flows: dict) -> str:
    """Build a JS object with component data for the popup."""
    entries = []
    for comp_id, comp in system.components.items():
        if isinstance(comp, Separator):
            entries.append(
                f'"{comp_id}": {{"label":"{comp.label}","type":"Separator",'
                f'"gas_fraction":"{comp.gas_fraction*100:.0f}%",'
                f'"max_capacity":"{comp.max_capacity:.0f} m³/hr"}}'
            )
        elif isinstance(comp, Compressor):
            entries.append(
                f'"{comp_id}": {{"label":"{comp.label}","type":"Compressor",'
                f'"max_flow":"{comp.max_flow:.0f} m³/hr",'
                f'"compression_ratio":"{comp.compression_ratio:.1f}x"}}'
            )
        elif isinstance(comp, Valve):
            entries.append(
                f'"{comp_id}": {{"label":"{comp.label}","type":"Valve",'
                f'"opening":"{comp.opening_percent:.0f}%"}}'
            )
        elif isinstance(comp, InputNode):
            entries.append(
                f'"{comp_id}": {{"label":"{comp.label}","type":"Input",'
                f'"flow_rate":"{comp.flow_rate:.0f} m³/hr",'
                f'"fluid":"{comp.fluid_type}"}}'
            )
        elif isinstance(comp, OutputNode):
            flow = output_flows.get(comp_id, 0)
            entries.append(
                f'"{comp_id}": {{"label":"{comp.label}","type":"Output",'
                f'"flow_rate":"{flow:.0f} m³/hr",'
                f'"fluid":"{comp.fluid_type}"}}'
            )
    return "{" + ",".join(entries) + "}"


def render_system_svg(
    system: PIDSystem,
    pipe_flows: dict,
    pipe_fluids: dict,
    warnings: dict,
    output_flows: dict
) -> tuple:
    """Render the complete P&ID system as SVG with interactive popups.

    Returns:
        Tuple of (svg_html_string, viewbox_width, viewbox_height)
    """

    vb = _compute_viewbox(system)
    vb_str = f"{vb[0]} {vb[1]} {vb[2]} {vb[3]}"

    comp_data_js = _build_component_data_js(system, pipe_flows, output_flows)

    svg_parts = []

    svg_parts.append(f'''
    <svg width="100%" height="100%" viewBox="{vb_str}" preserveAspectRatio="xMidYMid meet"
         xmlns="http://www.w3.org/2000/svg" style="background:#1a1a2e; display:block;">
        <defs>
            <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
                <feMerge>
                    <feMergeNode in="coloredBlur"/>
                    <feMergeNode in="SourceGraphic"/>
                </feMerge>
            </filter>
        </defs>
        <style>
            .component {{ cursor: pointer; }}
            .component:hover {{ opacity: 0.85; }}
            .click-target {{ pointer-events: all; }}
            .popup-bg {{ fill: #0f3460; stroke: #00BFFF; stroke-width: 1.5; rx: 8; }}
            .popup-text {{ fill: #eaeaea; font-family: monospace; font-size: 11px; }}
            .popup-value {{ fill: #4ecdc4; font-family: monospace; font-size: 11px; }}
            .popup-close {{ cursor: pointer; fill: #e94560; font-size: 14px; font-weight: bold; }}
        </style>
    ''')

    # Render pipes first
    for pipe in system.pipes:
        from_comp = system.get_component(pipe.from_component)
        to_comp = system.get_component(pipe.to_component)

        if from_comp and to_comp:
            from_pos = get_component_port_position(from_comp, "out")
            if isinstance(from_comp, Separator):
                from_pos = get_component_port_position(from_comp, pipe.from_port)
            to_pos = get_component_port_position(to_comp, "in")

            flow = pipe_flows.get(pipe.id, 0)
            fluid = pipe_fluids.get(pipe.id, pipe.fluid_type)

            svg_parts.append(render_pipe_svg(
                from_pos[0], from_pos[1],
                to_pos[0], to_pos[1],
                pipe.id, fluid, flow,
                pipe.from_port
            ))

    # Render components
    for comp_id, comp in system.components.items():
        has_warning = comp_id in warnings

        if isinstance(comp, Separator):
            svg_parts.append(render_separator_svg(comp, has_warning))
        elif isinstance(comp, Compressor):
            svg_parts.append(render_compressor_svg(comp, has_warning))
        elif isinstance(comp, Valve):
            svg_parts.append(render_valve_svg(comp, has_warning))
        elif isinstance(comp, InputNode):
            svg_parts.append(render_input_svg(comp))
        elif isinstance(comp, OutputNode):
            flow = output_flows.get(comp_id, 0)
            svg_parts.append(render_output_svg(comp, flow))

    # Hidden popup group (shown via JS)
    svg_parts.append('''
        <g id="popup" visibility="hidden">
            <rect id="popup-bg" class="popup-bg" x="0" y="0" width="180" height="120"/>
            <text id="popup-close" class="popup-close" x="165" y="18" text-anchor="middle">✕</text>
            <text id="popup-title" class="popup-text" x="10" y="22" font-weight="bold" font-size="13"></text>
            <text id="popup-line1" class="popup-text" x="10" y="42"></text>
            <text id="popup-val1" class="popup-value" x="100" y="42"></text>
            <text id="popup-line2" class="popup-text" x="10" y="60"></text>
            <text id="popup-val2" class="popup-value" x="100" y="60"></text>
            <text id="popup-line3" class="popup-text" x="10" y="78"></text>
            <text id="popup-val3" class="popup-value" x="100" y="78"></text>
            <text id="popup-line4" class="popup-text" x="10" y="96"></text>
            <text id="popup-val4" class="popup-value" x="100" y="96"></text>
        </g>
    ''')

    svg_parts.append('</svg>')

    # JavaScript for click interactivity
    js = f'''
    <script>
    (function() {{
        var data = {comp_data_js};

        var popup = document.getElementById("popup");
        var popupBg = document.getElementById("popup-bg");
        var popupClose = document.getElementById("popup-close");
        var popupTitle = document.getElementById("popup-title");
        var lines = [
            [document.getElementById("popup-line1"), document.getElementById("popup-val1")],
            [document.getElementById("popup-line2"), document.getElementById("popup-val2")],
            [document.getElementById("popup-line3"), document.getElementById("popup-val3")],
            [document.getElementById("popup-line4"), document.getElementById("popup-val4")]
        ];

        function showPopup(id, cx, cy) {{
            var info = data[id];
            if (!info) return;

            popupTitle.textContent = info.label + " (" + info.type + ")";

            // Clear lines
            for (var i = 0; i < lines.length; i++) {{
                lines[i][0].textContent = "";
                lines[i][1].textContent = "";
            }}

            // Fill properties
            var keys = Object.keys(info).filter(function(k) {{ return k !== "label" && k !== "type"; }});
            for (var i = 0; i < Math.min(keys.length, 4); i++) {{
                var k = keys[i];
                var label = k.replace(/_/g, " ");
                label = label.charAt(0).toUpperCase() + label.slice(1) + ":";
                lines[i][0].textContent = label;
                lines[i][1].textContent = info[k];
            }}

            // Adjust height
            var h = 30 + Math.max(keys.length, 1) * 18 + 10;
            popupBg.setAttribute("height", h);

            popup.setAttribute("transform", "translate(" + (cx + 15) + "," + (cy - h/2) + ")");
            popup.setAttribute("visibility", "visible");
        }}

        function hidePopup() {{
            popup.setAttribute("visibility", "hidden");
        }}

        // Attach click handlers
        var comps = document.querySelectorAll(".component");
        comps.forEach(function(el) {{
            el.addEventListener("click", function(e) {{
                e.stopPropagation();
                var id = el.getAttribute("data-id");
                var rect = el.getBoundingClientRect();
                var svg = el.closest("svg");
                var pt = svg.createSVGPoint();
                pt.x = rect.x + rect.width;
                pt.y = rect.y + rect.height / 2;
                var svgPt = pt.matrixTransform(svg.getScreenCTM().inverse());
                showPopup(id, svgPt.x, svgPt.y);
            }});
        }});

        popupClose.addEventListener("click", function(e) {{
            e.stopPropagation();
            hidePopup();
        }});

        // Click outside closes popup
        document.querySelector("svg").addEventListener("click", hidePopup);
    }})();
    </script>
    '''

    return ('\n'.join(svg_parts) + js, vb[2], vb[3])


def render_legend_svg() -> str:
    return f'''
    <svg width="200" height="120" viewBox="0 0 200 120" xmlns="http://www.w3.org/2000/svg">
        <rect width="200" height="120" fill="#16213e" rx="8"/>
        <text x="15" y="25" fill="#eaeaea" font-size="14" font-weight="bold" font-family="monospace">Legend</text>
        <circle cx="25" cy="50" r="8" fill="{FLUID_COLORS['mixed']}"/>
        <text x="45" y="55" fill="#a0a0a0" font-size="12" font-family="monospace">Mixed Flow</text>
        <circle cx="25" cy="75" r="8" fill="{FLUID_COLORS['gas']}"/>
        <text x="45" y="80" fill="#a0a0a0" font-size="12" font-family="monospace">Gas Flow</text>
        <circle cx="25" cy="100" r="8" fill="{FLUID_COLORS['liquid']}"/>
        <text x="45" y="105" fill="#a0a0a0" font-size="12" font-family="monospace">Liquid Flow</text>
    </svg>
    '''
