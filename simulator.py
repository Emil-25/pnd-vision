"""Flow simulation engine for P&ID systems."""

from typing import Optional
from components import (
    PIDSystem, Separator, Compressor, Valve, InputNode, OutputNode, Pipe
)


class SimulationResult:
    """Container for simulation results."""

    def __init__(self):
        self.pipe_flows: dict = {}  # pipe_id -> flow rate
        self.pipe_fluids: dict = {}  # pipe_id -> fluid type
        self.component_warnings: dict = {}  # component_id -> warning message
        self.output_flows: dict = {}  # output_id -> flow rate

    def add_pipe_flow(self, pipe_id: str, flow: float, fluid: str):
        self.pipe_flows[pipe_id] = flow
        self.pipe_fluids[pipe_id] = fluid

    def add_warning(self, component_id: str, message: str):
        self.component_warnings[component_id] = message

    def add_output(self, output_id: str, flow: float):
        self.output_flows[output_id] = flow


def simulate(system: PIDSystem) -> SimulationResult:
    """
    Run flow simulation through the P&ID system.

    Algorithm:
    1. Find all input nodes and their flow rates
    2. Traverse the graph in topological order
    3. Calculate output flow for each component
    4. Propagate flow through connected pipes

    Args:
        system: The PIDSystem to simulate

    Returns:
        SimulationResult with flow rates and warnings
    """
    result = SimulationResult()

    # Track which components have been processed
    processed = set()
    # Track incoming flow for each component
    incoming_flows: dict = {}  # component_id -> list of (flow, fluid_type)

    # Initialize incoming flows
    for comp_id in system.components:
        incoming_flows[comp_id] = []

    # Find input nodes and initialize their outputs
    input_nodes = [
        comp for comp in system.components.values()
        if isinstance(comp, InputNode)
    ]

    # Process in order using a queue-based approach
    queue = list(input_nodes)

    # Safety counter to prevent infinite loops
    max_iterations = len(system.components) * 10
    iterations = 0

    while queue and iterations < max_iterations:
        iterations += 1
        component = queue.pop(0)

        if component.id in processed:
            continue

        # Check if all incoming pipes have been processed
        incoming_pipes = system.get_pipes_to(component.id)
        all_inputs_ready = all(
            p.from_component in processed or isinstance(system.get_component(p.from_component), InputNode)
            for p in incoming_pipes
        )

        # For non-input nodes, wait until inputs are ready
        if not isinstance(component, InputNode) and not all_inputs_ready:
            queue.append(component)  # Re-queue for later
            continue

        # Calculate input flow for this component
        if isinstance(component, InputNode):
            input_flow = component.flow_rate
            input_fluid = component.fluid_type
        else:
            # Sum all incoming flows
            flows = incoming_flows.get(component.id, [])
            if flows:
                input_flow = sum(f for f, _ in flows)
                # Use the fluid type from the first incoming flow
                input_fluid = flows[0][1] if flows else "mixed"
            else:
                input_flow = 0
                input_fluid = "mixed"

        # Calculate output
        output = component.calculate_output(input_flow, input_fluid)

        # Record warnings
        if output.get("warning"):
            result.add_warning(component.id, output.get("warning_msg", "Warning"))

        # Record output flows for output nodes
        if isinstance(component, OutputNode):
            result.add_output(component.id, output["main"]["flow"])

        # Propagate flow through outgoing pipes
        outgoing_pipes = system.get_pipes_from(component.id)
        for pipe in outgoing_pipes:
            # Determine which output port this pipe connects to
            port = pipe.from_port

            if port in output:
                out_data = output[port]
            elif "main" in output:
                out_data = output["main"]
            else:
                # Default to first output
                out_data = list(output.values())[0]
                if isinstance(out_data, bool) or isinstance(out_data, str):
                    continue

            flow = out_data.get("flow", 0)
            fluid = out_data.get("fluid", pipe.fluid_type)

            # Update pipe state
            pipe.current_flow = flow
            pipe.fluid_type = fluid

            # Record in result
            result.add_pipe_flow(pipe.id, flow, fluid)

            # Add to incoming flows of target component
            target_id = pipe.to_component
            if target_id in incoming_flows:
                incoming_flows[target_id].append((flow, fluid))

            # Queue target component if not processed
            target = system.get_component(target_id)
            if target and target.id not in processed:
                queue.append(target)

        processed.add(component.id)

    return result


def update_component_parameter(
    system: PIDSystem,
    component_id: str,
    parameter: str,
    value: float
) -> Optional[str]:
    """
    Update a component's parameter.

    Args:
        system: The PIDSystem
        component_id: ID of component to update
        parameter: Parameter name to update
        value: New value

    Returns:
        Error message if update failed, None on success
    """
    component = system.get_component(component_id)
    if not component:
        return f"Component {component_id} not found"

    if hasattr(component, parameter):
        setattr(component, parameter, value)
        return None
    else:
        return f"Component {component_id} has no parameter '{parameter}'"


def get_component_parameters(system: PIDSystem, component_id: str) -> dict:
    """Get editable parameters for a component."""
    component = system.get_component(component_id)
    if not component:
        return {}

    if isinstance(component, Separator):
        return {
            "gas_fraction": {
                "value": component.gas_fraction,
                "min": 0.0,
                "max": 1.0,
                "step": 0.05,
                "label": "Gas Fraction",
                "unit": "",
                "format": "{:.0%}",
            },
            "max_capacity": {
                "value": component.max_capacity,
                "min": 100,
                "max": 5000,
                "step": 100,
                "label": "Max Capacity",
                "unit": "m³/hr",
                "format": "{:.0f}",
            },
        }
    elif isinstance(component, Compressor):
        return {
            "max_flow": {
                "value": component.max_flow,
                "min": 100,
                "max": 3000,
                "step": 50,
                "label": "Max Flow",
                "unit": "m³/hr",
                "format": "{:.0f}",
            },
        }
    elif isinstance(component, Valve):
        return {
            "opening_percent": {
                "value": component.opening_percent,
                "min": 0,
                "max": 100,
                "step": 5,
                "label": "Opening",
                "unit": "%",
                "format": "{:.0f}",
            },
        }
    elif isinstance(component, InputNode):
        return {
            "flow_rate": {
                "value": component.flow_rate,
                "min": 0,
                "max": 5000,
                "step": 50,
                "label": "Input Flow Rate",
                "unit": "m³/hr",
                "format": "{:.0f}",
            },
        }

    return {}
