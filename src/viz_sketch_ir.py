import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import argparse
import sys
import os

class SketchIRVisualizer:
    def __init__(self, ir_data):
        self.ir = ir_data

    def visualize(self, output_path="sketch_ir_viz.png"):
        fig, ax = plt.subplots(figsize=(10, 10))
        
        # 1. Draw Base Contour
        base = self.ir.get("base", {})
        if base and "points" in base:
            points = base["points"]
            if points:
                # Close the loop
                xs = [p[0] for p in points] + [points[0][0]]
                ys = [p[1] for p in points] + [points[0][1]]
                ax.plot(xs, ys, 'k-', linewidth=2, label='Base Contour')
                
                # Fill base
                poly = patches.Polygon(points, closed=True, fill=True, facecolor='lightgray', alpha=0.3)
                ax.add_patch(poly)

        # 2. Draw Features
        features = self.ir.get("features", [])
        for feat in features:
            ftype = feat.get("type")
            params = feat.get("params", {})
            op = feat.get("op")
            
            color = 'red' if op == 'subtraction' else 'blue'
            
            if ftype == "Circle":
                center = params.get("center")
                radius = params.get("radius")
                if center and radius:
                    circle = patches.Circle(center, radius, edgecolor=color, facecolor='none', linewidth=1.5, linestyle='--')
                    ax.add_patch(circle)
                    ax.plot(center[0], center[1], '+', color=color)
            
            elif ftype == "PinArray":
                base_center = params.get("base_center")
                rows = params.get("rows")
                cols = params.get("cols")
                spacing_x = params.get("spacing_x")
                spacing_y = params.get("spacing_y")
                radius = params.get("pin_radius")
                
                if base_center:
                    start_x = base_center[0]
                    start_y = base_center[1]
                    for r in range(rows):
                        for c in range(cols):
                            cx = start_x + c * spacing_x
                            cy = start_y + r * spacing_y
                            circle = patches.Circle((cx, cy), radius, edgecolor=color, facecolor='none', linewidth=1)
                            ax.add_patch(circle)
            
            elif ftype == "HeatSink":
                start_point = params.get("start_point")
                num_fins = params.get("num_fins")
                fin_height = params.get("fin_height")
                spacing = params.get("spacing")
                # thickness = params.get("thickness", 1.0) 
                
                if start_point:
                    x0, y0 = start_point
                    for i in range(num_fins):
                        x = x0 + i * spacing
                        # Draw a line for the fin
                        ax.plot([x, x], [y0, y0 + fin_height], color=color, linewidth=2)
                        
        ax.set_aspect('equal')
        ax.set_title("Sketch IR Visualization")
        # ax.legend()
        plt.grid(True)
        
        plt.savefig(output_path)
        print(f"Visualization saved to {output_path}")
        plt.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_json", help="Path to Sketch IR JSON file")
    parser.add_argument("--output", default="sketch_viz.png", help="Output image path")
    args = parser.parse_args()
    
    if os.path.exists(args.input_json):
        with open(args.input_json, "r") as f:
            data = json.load(f)
        
        viz = SketchIRVisualizer(data)
        viz.visualize(args.output)
    else:
        print(f"File not found: {args.input_json}")
