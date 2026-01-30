"""Component class definitions for P&ID Simulator."""

from dataclasses import dataclass, field
from typing import Optional
from config import (
    DEFAULT_SEPARATOR_GAS_FRACTION,
    DEFAULT_SEPARATOR_MAX_CAPACITY,
    DEFAULT_COMPRESSOR_MAX_FLOW,
    DEFAULT_VALVE_OPENING,
)


@dataclass
class Component:
    """Base class for all P&ID components."""
    id: str
    label: str
    x: float
    y: float

    def calculate_output(self, input_flow: float, fluid_type: str) -> dict:
        """Calculate output flow(s). Override in subclasses."""
        raise NotImplementedError


@dataclass
class Separator(Component):
    """Separator vessel that splits mixed flow into gas and liquid."""
    gas_fraction: float = DEFAULT_SEPARATOR_GAS_FRACTION
    max_capacity: float = DEFAULT_SEPARATOR_MAX_CAPACITY

    def calculate_output(self, input_flow: float, fluid_type: str) -> dict:
        """Split input into gas (top) and liquid (bottom) outputs."""
        effective_flow = min(input_flow, self.max_capacity)
        warning = input_flow > self.max_capacity

        return {
            "top": {
                "flow": effective_flow * self.gas_fraction,
                "fluid": "gas",
            },
            "bottom": {
                "flow": effective_flow * (1 - self.gas_fraction),
                "fluid": "liquid",
            },
            "warning": warning,
            "warning_msg": f"Capacity exceeded! Max: {self.max_capacity} m³/hr" if warning else None,
        }


@dataclass
class Compressor(Component):
    """Compressor for gas streams."""
    max_flow: float = DEFAULT_COMPRESSOR_MAX_FLOW
    compression_ratio: float = 3.0

    def calculate_output(self, input_flow: float, fluid_type: str) -> dict:
        """Pass through gas with capacity limit."""
        effective_flow = min(input_flow, self.max_flow)
        warning = input_flow > self.max_flow

        return {
            "main": {
                "flow": effective_flow,
                "fluid": "gas",
            },
            "warning": warning,
            "warning_msg": f"Flow limited! Max: {self.max_flow} m³/hr" if warning else None,
        }


@dataclass
class Valve(Component):
    """Control valve that restricts flow."""
    opening_percent: float = DEFAULT_VALVE_OPENING

    def calculate_output(self, input_flow: float, fluid_type: str) -> dict:
        """Apply valve restriction to flow."""
        output_flow = input_flow * (self.opening_percent / 100)

        return {
            "main": {
                "flow": output_flow,
                "fluid": fluid_type,
            },
            "warning": False,
            "warning_msg": None,
        }


@dataclass
class InputNode(Component):
    """Input node for flow entering the system."""
    flow_rate: float = 1000.0
    fluid_type: str = "mixed"

    def calculate_output(self, input_flow: float = None, fluid_type: str = None) -> dict:
        """Return the input flow rate."""
        return {
            "main": {
                "flow": self.flow_rate,
                "fluid": self.fluid_type,
            },
            "warning": False,
            "warning_msg": None,
        }


@dataclass
class OutputNode(Component):
    """Output node for flow leaving the system."""
    fluid_type: str = "mixed"

    def calculate_output(self, input_flow: float, fluid_type: str) -> dict:
        """Terminal node - just receives flow."""
        return {
            "main": {
                "flow": input_flow,
                "fluid": fluid_type,
            },
            "warning": False,
            "warning_msg": None,
        }


@dataclass
class Pipe:
    """Connection between components."""
    id: str
    from_component: str
    to_component: str
    from_port: str = "main"  # main, top, bottom
    to_port: str = "main"
    fluid_type: str = "mixed"
    current_flow: float = 0.0


@dataclass
class PIDSystem:
    """Container for all components and connections in a P&ID."""
    components: dict = field(default_factory=dict)
    pipes: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def add_component(self, component: Component):
        """Add a component to the system."""
        self.components[component.id] = component

    def add_pipe(self, pipe: Pipe):
        """Add a pipe connection."""
        self.pipes.append(pipe)

    def get_component(self, component_id: str) -> Optional[Component]:
        """Get component by ID."""
        return self.components.get(component_id)

    def get_pipes_from(self, component_id: str) -> list:
        """Get all pipes originating from a component."""
        return [p for p in self.pipes if p.from_component == component_id]

    def get_pipes_to(self, component_id: str) -> list:
        """Get all pipes going to a component."""
        return [p for p in self.pipes if p.to_component == component_id]


def create_component_from_dict(data: dict) -> Component:
    """Factory function to create component from dictionary."""
    comp_type = data.get("type", "").lower()

    base_args = {
        "id": data["id"],
        "label": data.get("label", data["id"]),
        "x": data.get("x", 0),
        "y": data.get("y", 0),
    }

    if comp_type == "separator":
        return Separator(**base_args)
    elif comp_type == "compressor":
        return Compressor(**base_args)
    elif comp_type == "valve":
        return Valve(**base_args)
    elif comp_type == "input":
        return InputNode(**base_args, fluid_type=data.get("fluid", "mixed"))
    elif comp_type == "output":
        return OutputNode(**base_args, fluid_type=data.get("fluid", "mixed"))
    else:
        raise ValueError(f"Unknown component type: {comp_type}")


def create_system_from_json(json_data: dict) -> PIDSystem:
    """Create a PIDSystem from parsed JSON data."""
    system = PIDSystem()

    # Create components
    for comp_data in json_data.get("components", []):
        component = create_component_from_dict(comp_data)
        system.add_component(component)

    # Create pipes from connections
    for i, conn in enumerate(json_data.get("connections", [])):
        pipe = Pipe(
            id=f"PIPE-{i+1}",
            from_component=conn["from"],
            to_component=conn["to"],
            from_port=conn.get("port", "main"),
            fluid_type=conn.get("fluid", "mixed"),
        )
        system.add_pipe(pipe)

    return system
