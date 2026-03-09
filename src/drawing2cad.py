import ezdxf
import sys
import os
import math
from collections import defaultdict
import networkx as nx
from typing import List, Tuple, Dict, Set

# Add src to path if running directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sketch_ir import (
    Point, Line, Circle, Arc, PinArray, HeatSink, Slot, CircleFeature,
    HierarchicalSketchIR, BaseShape, Feature, Topology, Alignment, Containment, Symmetry
)

class Drawing2CAD:
    def __init__(self, tol=1e-4):
        self.tol = tol

    def process(self, file_path: str) -> HierarchicalSketchIR:
        """
        Parses a vector drawing (DXF) and returns a Hierarchical Sketch IR.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        doc = ezdxf.readfile(file_path)
        msp = doc.modelspace()
        
        primitives = []
        for entity in msp:
            if entity.dxftype() == 'LINE':
                primitives.append(Line(start=Point(x=entity.dxf.start.x, y=entity.dxf.start.y),
                                       end=Point(x=entity.dxf.end.x, y=entity.dxf.end.y)))
            elif entity.dxftype() == 'LWPOLYLINE':
                points = entity.get_points('xy')
                for i in range(len(points) - 1):
                    primitives.append(Line(start=Point(x=points[i][0], y=points[i][1]),
                                           end=Point(x=points[i+1][0], y=points[i+1][1])))
                if entity.is_closed:
                    primitives.append(Line(start=Point(x=points[-1][0], y=points[-1][1]),
                                           end=Point(x=points[0][0], y=points[0][1])))
            elif entity.dxftype() == 'CIRCLE':
                primitives.append(Circle(center=Point(x=entity.dxf.center.x, y=entity.dxf.center.y),
                                         radius=entity.dxf.radius))
            elif entity.dxftype() == 'ARC':
                primitives.append(Arc(center=Point(x=entity.dxf.center.x, y=entity.dxf.center.y),
                                      radius=entity.dxf.radius,
                                      start_angle=entity.dxf.start_angle,
                                      end_angle=entity.dxf.end_angle))

        # 1. Build Constraint Graph
        G = self._build_graph(primitives)
        
        # 2. Cycle Detection for Base Contour
        base_contour = self._detect_base_contour(G, primitives)
        
        # 3. Detect High-level Features
        features = []
        used_primitive_ids = set()
        
        self._detect_pin_arrays(primitives, features, used_primitive_ids)
        self._detect_heat_sinks(primitives, features, base_contour, used_primitive_ids)
        self._detect_holes(primitives, features, used_primitive_ids)
        # self._detect_slots(primitives, features, used_primitive_ids) # Todo: Add slot detection
        
        # 4. Topology Recognition
        topology = self._recognize_topology(base_contour, features, primitives)
        
        # 5. Assemble Hierarchical IR
        ir = HierarchicalSketchIR(
            parameters={"base_extrude": 10.0},
            base=BaseShape(points=base_contour, extrude=10.0),
            features=features,
            topology=topology,
            description="Generated from DXF via Graph-based Recognition"
        )
        
        return ir

    def _build_graph(self, primitives: List) -> nx.Graph:
        G = nx.Graph()
        for i, p in enumerate(primitives):
            if isinstance(p, Line):
                p1 = (round(p.start.x, 4), round(p.start.y, 4))
                p2 = (round(p.end.x, 4), round(p.end.y, 4))
                G.add_edge(p1, p2, id=i, type="Line")
            elif isinstance(p, Arc):
                # Arcs can also be edges between endpoints if we calculate them
                # For now, simplify to Line graph or handle later
                pass
        return G

    def _calculate_polygon_area(self, points: List[Tuple[float, float]]) -> float:
        # Shoelace formula
        area = 0.0
        n = len(points)
        for i in range(n):
            j = (i + 1) % n
            area += points[i][0] * points[j][1]
            area -= points[j][0] * points[i][1]
        return abs(area) / 2.0

    def _detect_base_contour(self, G: nx.Graph, primitives: List) -> List[Tuple[float, float]]:
        try:
            cycles = nx.cycle_basis(G)
            if not cycles:
                return []
            
            # Filter cycles that are too small (e.g. less than 3 points)
            valid_cycles = [c for c in cycles if len(c) >= 3]
            if not valid_cycles:
                return []

            # Calculate area for each cycle
            max_area = 0
            best_cycle = []
            
            for cycle in valid_cycles:
                # cycle is a list of points (tuples)
                try:
                    area = self._calculate_polygon_area(cycle)
                    if area > max_area:
                        max_area = area
                        best_cycle = cycle
                except:
                    continue
            
            return best_cycle
        except:
            return []

    def _detect_pin_arrays(self, primitives: List, features: List[Feature], used_primitive_ids: Set):
        circles = [p for p in primitives if isinstance(p, Circle) and id(p) not in used_primitive_ids]
        circles_by_radius = defaultdict(list)
        for c in circles:
            circles_by_radius[round(c.radius, 4)].append(c)
        
        for r, group in circles_by_radius.items():
            if len(group) >= 4:
                # Basic grid detection (simplified)
                xs = sorted(list(set(round(c.center.x, 4) for c in group)))
                ys = sorted(list(set(round(c.center.y, 4) for c in group)))
                
                # Check if it looks like a grid
                if len(xs) > 1 and len(ys) > 1:
                     # Simple check: are most points present?
                     # For now, simplistic check:
                     if len(xs) * len(ys) == len(group):
                        features.append(Feature(
                            op="subtraction",
                            type="PinArray",
                            params={
                                "base_center": (xs[0], ys[0]),
                                "rows": len(ys),
                                "cols": len(xs),
                                "spacing_x": xs[1]-xs[0] if len(xs)>1 else 0,
                                "spacing_y": ys[1]-ys[0] if len(ys)>1 else 0,
                                "pin_radius": r
                            },
                            target_face="top"
                        ))
                        # Mark as used
                        for c in group:
                            used_primitive_ids.add(id(c))

    def _detect_holes(self, primitives: List, features: List[Feature], used_primitive_ids: Set):
        # Detect single circles that are not part of an array
        circles = [p for p in primitives if isinstance(p, Circle) and id(p) not in used_primitive_ids]
        for c in circles:
            features.append(Feature(
                op="subtraction",
                type="Circle",
                params={
                    "center": (c.center.x, c.center.y),
                    "radius": c.radius
                },
                target_face="top"
            ))
            used_primitive_ids.add(id(c))

    def _detect_heat_sinks(self, primitives: List, features: List[Feature], base_contour: List[Tuple[float, float]], used_primitive_ids: Set):
        lines = [p for p in primitives if isinstance(p, Line) and id(p) not in used_primitive_ids]
        
        # Convert base_contour points to set of edges for quick lookup
        base_edges = set()
        if base_contour:
            for i in range(len(base_contour)):
                p1 = base_contour[i]
                p2 = base_contour[(i+1) % len(base_contour)]
                base_edges.add(tuple(sorted([p1, p2])))

        # Look for parallel vertical lines
        v_lines = [l for l in lines if abs(l.start.x - l.end.x) < self.tol]
        
        internal_v_lines = []
        for l in v_lines:
            p1 = (round(l.start.x, 4), round(l.start.y, 4))
            p2 = (round(l.end.x, 4), round(l.end.y, 4))
            edge = tuple(sorted([p1, p2]))
            if edge not in base_edges:
                internal_v_lines.append(l)

        if len(internal_v_lines) < 3:
            return

        # Group by start Y and length
        groups = defaultdict(list)
        for l in internal_v_lines:
            y1, y2 = sorted([l.start.y, l.end.y])
            groups[(round(y1, 4), round(y2-y1, 4))].append(l)
        
        for (y, h), group in groups.items():
            if len(group) >= 3:
                group.sort(key=lambda l: l.start.x)
                xs = [l.start.x for l in group]
                
                spacings = [round(xs[i+1] - xs[i], 4) for i in range(len(xs)-1)]
                
                # For now, default to single lines and uniform spacing
                if len(set(spacings)) == 1:
                    features.append(Feature(
                        op="addition",
                        type="HeatSink",
                        params={
                            "start_point": (xs[0], y),
                            "num_fins": len(group),
                            "fin_height": h,
                            "fin_length": h, 
                            "spacing": spacings[0],
                            "thickness": 1.0 # Default
                        },
                        target_face="top"
                    ))
                    # Mark used (this is approximate as we don't have the original objects easily mapped back unless we track indices)
                    # But since we passed 'lines', we can mark them if they are in 'group'
                    for l in group:
                        used_primitive_ids.add(id(l))

    def _recognize_topology(self, base_contour, features, primitives) -> Topology:
        topo = Topology()
        if base_contour:
            topo.containments.append(Containment(
                outer="base_plate",
                inner=[f"feature_{i}" for i in range(len(features))]
            ))
        return topo

if __name__ == "__main__":
    converter = Drawing2CAD()
    test_file = "data/standard_part.dxf"
    if os.path.exists(test_file):
        ir = converter.process(test_file)
        print(ir.model_dump_json(indent=2))
