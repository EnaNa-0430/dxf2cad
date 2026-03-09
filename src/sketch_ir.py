from typing import List, Optional, Tuple, Union, Dict
from pydantic import BaseModel, Field

class Point(BaseModel):
    x: float
    y: float
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

class Line(BaseModel):
    start: Point
    end: Point
    type: str = "Line"

class Circle(BaseModel):
    center: Point
    radius: float
    type: str = "Circle"

class Arc(BaseModel):
    center: Point
    radius: float
    start_angle: float
    end_angle: float
    type: str = "Arc"

class PinArray(BaseModel):
    base_center: Point
    rows: int
    cols: int
    spacing_x: float
    spacing_y: float
    pin_radius: float
    type: str = "PinArray"

class HeatSink(BaseModel):
    start_point: Point
    num_fins: int
    fin_height: float
    fin_length: float # New parameter
    spacing: float
    thickness: float = 1.0
    type: str = "HeatSink"

class Slot(BaseModel):
    center1: Point
    center2: Point
    radius: float
    type: str = "Slot"

class CircleFeature(BaseModel):
    center: Point
    radius: float
    type: str = "Circle"


# --- Hierarchical IR Structures ---

class BaseShape(BaseModel):
    type: str = "Polyline"
    points: List[Tuple[float, float]]
    extrude: float = 10.0
    variable_name: Optional[str] = "base_plate"

class Feature(BaseModel):
    op: str  # "addition" or "subtraction"
    type: str # "PinArray", "HeatSink", "Circle", etc.
    params: Dict
    target_face: str = "top" # "top", "bottom", "side_x_max", etc.

class Alignment(BaseModel):
    type: str # "X", "Y", "Center"
    elements: List[str] # IDs of elements

class Containment(BaseModel):
    outer: str # ID of outer contour
    inner: List[str] # IDs of inner features

class Symmetry(BaseModel):
    axis: str # "X", "Y"
    elements: List[str]

class Topology(BaseModel):
    alignments: List[Alignment] = Field(default_factory=list)
    containments: List[Containment] = Field(default_factory=list)
    symmetries: List[Symmetry] = Field(default_factory=list)

class HierarchicalSketchIR(BaseModel):
    parameters: Dict[str, float] = Field(default_factory=dict)
    base: BaseShape
    features: List[Feature] = Field(default_factory=list)
    topology: Topology = Field(default_factory=list)
    description: str = ""

# Keep backward compatibility for now
class SketchIR:
    def __init__(self, primitives: List = None, description: str = ""):
        self.primitives = primitives or []
        self.description = description

    def to_dict(self):
        return {
            "primitives": [
                {
                    "type": getattr(p, 'type', p.__class__.__name__),
                    "params": self._get_params(p)
                }
                for p in self.primitives
            ],
            "description": self.description
        }

    def _get_params(self, p):
        if hasattr(p, 'model_dump'):
            d = p.model_dump()
            if 'type' in d: del d['type']
            # Convert nested Point objects to tuples for JSON
            for k, v in d.items():
                if isinstance(v, dict) and 'x' in v and 'y' in v:
                    d[k] = (v['x'], v['y'])
            return d
        # Handle old-style dataclasses if any remain
        if hasattr(p, 'start') and hasattr(p, 'end'):
            return {"start": (p.start.x, p.start.y), "end": (p.end.x, p.end.y)}
        # ... fallback logic ...
        return {}
