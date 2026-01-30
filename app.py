"""Streamlit web application for P&ID Process Simulator."""

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import io

from components import (
    PIDSystem, Separator, Compressor, Valve, InputNode,
    create_system_from_json
)
from vision import analyze_pid_image, create_demo_system
from simulator import simulate, update_component_parameter, get_component_parameters
from renderer import render_system_svg, render_legend_svg
from config import DEFAULT_INPUT_FLOW


# Page configuration
st.set_page_config(
    page_title="P&ID Process Simulator",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark theme and styling
st.markdown("""
<style>
    /* Dark theme overrides */
    .stApp {
        background-color: #1a1a2e;
    }

    /* Card styling */
    .css-1r6slb0 {
        background-color: #16213e;
        border-radius: 10px;
        padding: 20px;
    }

    /* Header styling */
    h1, h2, h3 {
        color: #eaeaea !important;
    }

    /* SVG container */
    .svg-container {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 15px;
        padding: 20px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }

    /* Sidebar styling */
    .css-1d391kg {
        background-color: #16213e;
    }

    /* Slider styling */
    .stSlider > div > div {
        background-color: #0f3460;
    }

    /* Warning box */
    .warning-box {
        background-color: rgba(233, 69, 96, 0.2);
        border: 1px solid #e94560;
        border-radius: 8px;
        padding: 10px;
        margin: 10px 0;
    }

    /* Success box */
    .success-box {
        background-color: rgba(78, 205, 196, 0.2);
        border: 1px solid #4ecdc4;
        border-radius: 8px;
        padding: 10px;
        margin: 10px 0;
    }

    /* Component card */
    .component-card {
        background-color: #0f3460;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
        border-left: 4px solid #00BFFF;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if 'system' not in st.session_state:
        st.session_state.system = None
    if 'json_data' not in st.session_state:
        st.session_state.json_data = None
    if 'simulation_result' not in st.session_state:
        st.session_state.simulation_result = None
    if 'selected_component' not in st.session_state:
        st.session_state.selected_component = None


def process_image(image_bytes: bytes, api_key: str) -> dict:
    """Process uploaded image with vision API."""
    try:
        return analyze_pid_image(image_bytes, api_key)
    except Exception as e:
        st.error(f"Error processing image: {str(e)}")
        return None


def render_component_controls(system: PIDSystem):
    """Render controls for adjustable components in sidebar."""
    st.sidebar.markdown("## Component Parameters")

    # Group components by type
    separators = []
    compressors = []
    valves = []
    inputs = []

    for comp_id, comp in system.components.items():
        if isinstance(comp, Separator):
            separators.append(comp)
        elif isinstance(comp, Compressor):
            compressors.append(comp)
        elif isinstance(comp, Valve):
            valves.append(comp)
        elif isinstance(comp, InputNode):
            inputs.append(comp)

    # Input flow controls
    if inputs:
        st.sidebar.markdown("### Input Flow")
        for inp in inputs:
            new_flow = st.sidebar.slider(
                f"{inp.label} Flow Rate (m³/hr)",
                min_value=0,
                max_value=5000,
                value=int(inp.flow_rate),
                step=50,
                key=f"input_{inp.id}"
            )
            if new_flow != inp.flow_rate:
                inp.flow_rate = float(new_flow)

    # Valve controls
    if valves:
        st.sidebar.markdown("### Valves")
        for valve in valves:
            new_opening = st.sidebar.slider(
                f"{valve.label} Opening (%)",
                min_value=0,
                max_value=100,
                value=int(valve.opening_percent),
                step=5,
                key=f"valve_{valve.id}"
            )
            if new_opening != valve.opening_percent:
                valve.opening_percent = float(new_opening)

    # Separator controls
    if separators:
        st.sidebar.markdown("### Separators")
        for sep in separators:
            st.sidebar.markdown(f"**{sep.label}**")

            new_gas_frac = st.sidebar.slider(
                f"Gas Fraction",
                min_value=0.0,
                max_value=1.0,
                value=sep.gas_fraction,
                step=0.05,
                key=f"sep_gas_{sep.id}",
                format="%.0f%%"
            )
            if new_gas_frac != sep.gas_fraction:
                sep.gas_fraction = new_gas_frac

            new_capacity = st.sidebar.number_input(
                f"Max Capacity (m³/hr)",
                min_value=100,
                max_value=10000,
                value=int(sep.max_capacity),
                step=100,
                key=f"sep_cap_{sep.id}"
            )
            if new_capacity != sep.max_capacity:
                sep.max_capacity = float(new_capacity)

    # Compressor controls
    if compressors:
        st.sidebar.markdown("### Compressors")
        for comp in compressors:
            new_max = st.sidebar.number_input(
                f"{comp.label} Max Flow (m³/hr)",
                min_value=100,
                max_value=5000,
                value=int(comp.max_flow),
                step=50,
                key=f"comp_{comp.id}"
            )
            if new_max != comp.max_flow:
                comp.max_flow = float(new_max)


def main():
    """Main application entry point."""
    init_session_state()

    # Header
    st.markdown("""
    # 🔧 P&ID Process Simulator
    Transform hand-drawn P&ID diagrams into interactive, animated process simulators.
    """)

    # Sidebar - API key and upload
    st.sidebar.markdown("## Setup")

    api_key = st.sidebar.text_input(
        "Google Gemini API Key",
        type="password",
        help="Get your free API key from https://makersuite.google.com/app/apikey"
    )

    st.sidebar.markdown("---")

    # File upload
    uploaded_file = st.sidebar.file_uploader(
        "Upload P&ID Image",
        type=['png', 'jpg', 'jpeg'],
        help="Upload a hand-drawn or scanned P&ID diagram"
    )

    col1, col2 = st.sidebar.columns(2)

    with col1:
        process_btn = st.button("🔍 Process Image", disabled=not uploaded_file)

    with col2:
        demo_btn = st.button("📋 Load Demo")

    # Process uploaded image
    if process_btn and uploaded_file:
        if not api_key:
            st.sidebar.error("Please enter your Gemini API key")
        else:
            with st.spinner("Analyzing P&ID diagram..."):
                image_bytes = uploaded_file.read()
                json_data = process_image(image_bytes, api_key)

                if json_data:
                    st.session_state.json_data = json_data
                    st.session_state.system = create_system_from_json(json_data)
                    st.sidebar.success("P&ID processed successfully!")

    # Load demo system
    if demo_btn:
        st.session_state.json_data = create_demo_system()
        st.session_state.system = create_system_from_json(st.session_state.json_data)
        st.sidebar.success("Demo system loaded!")

    st.sidebar.markdown("---")

    # Main content area
    if st.session_state.system:
        system = st.session_state.system

        # Run simulation
        result = simulate(system)
        st.session_state.simulation_result = result

        # Render component controls
        render_component_controls(system)

        # Create two columns: main diagram and info
        main_col, info_col = st.columns([3, 1])

        with main_col:
            st.markdown("### Interactive P&ID Diagram")
            st.caption("Click any component for details")

            # Render SVG
            svg, vb_w, vb_h = render_system_svg(
                system,
                result.pipe_flows,
                result.pipe_fluids,
                result.component_warnings,
                result.output_flows
            )

            # Calculate iframe height based on aspect ratio
            # Assume ~900px available width for the main column
            display_width = 900
            aspect = vb_h / max(vb_w, 1)
            iframe_height = max(400, min(800, int(display_width * aspect) + 60))

            # Wrap SVG in HTML with proper styling
            html_content = f'''
            <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                        border-radius: 15px; padding: 20px;
                        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                        border: 1px solid rgba(255, 255, 255, 0.1);">
                {svg}
            </div>
            '''
            components.html(html_content, height=iframe_height, scrolling=False)

        with info_col:
            # Legend
            st.markdown("### Legend")
            components.html(render_legend_svg(), height=130, scrolling=False)

            # Warnings
            if result.component_warnings:
                st.markdown("### ⚠️ Warnings")
                for comp_id, msg in result.component_warnings.items():
                    comp = system.get_component(comp_id)
                    label = comp.label if comp else comp_id
                    st.markdown(f"""
                    <div class="warning-box">
                        <strong>{label}</strong><br/>
                        {msg}
                    </div>
                    """, unsafe_allow_html=True)

            # Output summary
            st.markdown("### 📊 Output Summary")
            for output_id, flow in result.output_flows.items():
                comp = system.get_component(output_id)
                if comp:
                    color = "#00BFFF" if comp.fluid_type == "gas" else "#8B4513"
                    st.markdown(f"""
                    <div class="component-card" style="border-left-color: {color};">
                        <strong>{comp.label}</strong><br/>
                        <span style="font-size: 24px; color: {color};">{flow:.0f}</span> m³/hr
                    </div>
                    """, unsafe_allow_html=True)

        # Inline component editor
        st.markdown("---")
        st.markdown("### Edit Component")
        editable = {}
        for cid, c in system.components.items():
            if isinstance(c, (Separator, Compressor, Valve, InputNode)):
                editable[f"{c.label} ({cid})"] = cid

        if editable:
            selected_label = st.selectbox("Select component", list(editable.keys()))
            sel_id = editable[selected_label]
            sel_comp = system.get_component(sel_id)

            edit_cols = st.columns(3)

            if isinstance(sel_comp, Valve):
                with edit_cols[0]:
                    new_val = st.slider(
                        "Opening %", 0, 100, int(sel_comp.opening_percent), 5,
                        key=f"edit_valve_{sel_id}"
                    )
                    if new_val != sel_comp.opening_percent:
                        sel_comp.opening_percent = float(new_val)
                        st.rerun()

            elif isinstance(sel_comp, Separator):
                with edit_cols[0]:
                    new_gf = st.slider(
                        "Gas Fraction", 0.0, 1.0, sel_comp.gas_fraction, 0.05,
                        key=f"edit_sep_gf_{sel_id}"
                    )
                    if new_gf != sel_comp.gas_fraction:
                        sel_comp.gas_fraction = new_gf
                        st.rerun()
                with edit_cols[1]:
                    new_cap = st.number_input(
                        "Max Capacity (m³/hr)", 100, 10000,
                        int(sel_comp.max_capacity), 100,
                        key=f"edit_sep_cap_{sel_id}"
                    )
                    if new_cap != sel_comp.max_capacity:
                        sel_comp.max_capacity = float(new_cap)
                        st.rerun()

            elif isinstance(sel_comp, Compressor):
                with edit_cols[0]:
                    new_mf = st.number_input(
                        "Max Flow (m³/hr)", 100, 5000,
                        int(sel_comp.max_flow), 50,
                        key=f"edit_comp_{sel_id}"
                    )
                    if new_mf != sel_comp.max_flow:
                        sel_comp.max_flow = float(new_mf)
                        st.rerun()

            elif isinstance(sel_comp, InputNode):
                with edit_cols[0]:
                    new_fr = st.slider(
                        "Flow Rate (m³/hr)", 0, 5000,
                        int(sel_comp.flow_rate), 50,
                        key=f"edit_input_{sel_id}"
                    )
                    if new_fr != sel_comp.flow_rate:
                        sel_comp.flow_rate = float(new_fr)
                        st.rerun()

        # Show raw JSON (collapsible)
        with st.expander("View System JSON"):
            st.json(st.session_state.json_data)

    else:
        # Welcome screen
        st.markdown("""
        <div style="text-align: center; padding: 50px;">
            <h2>Welcome to P&ID Process Simulator</h2>
            <p style="color: #a0a0a0; font-size: 18px;">
                Upload a hand-drawn P&ID diagram or load the demo to get started.
            </p>
            <br/>
            <h3>How it works:</h3>
            <ol style="text-align: left; max-width: 600px; margin: auto; color: #a0a0a0;">
                <li>Upload a photo of your hand-drawn P&ID diagram</li>
                <li>AI vision analyzes and identifies components</li>
                <li>Interactive simulation with real-time flow calculations</li>
                <li>Adjust parameters and see flow changes instantly</li>
            </ol>
            <br/>
            <h3>Supported Components:</h3>
            <ul style="text-align: left; max-width: 600px; margin: auto; color: #a0a0a0;">
                <li><strong>Separators</strong> - Split mixed flow into gas and liquid</li>
                <li><strong>Compressors</strong> - Compress gas streams</li>
                <li><strong>Valves</strong> - Control flow rates</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        # Show demo preview
        if st.button("🎮 Try the Demo System", key="demo_main"):
            st.session_state.json_data = create_demo_system()
            st.session_state.system = create_system_from_json(st.session_state.json_data)
            st.rerun()


if __name__ == "__main__":
    main()
