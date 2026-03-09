import json
import os
from typing import Optional, Dict, List
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

class LLMAgent:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key and OpenAI:
            # Using deepseek as per user's previous modification
            self.client = OpenAI(api_key=self.api_key, base_url="https://api.deepseek.com")

    def generate_code(self, sketch_ir_dict, prompt_template=None, log_dir=None, error_feedback: str = None) -> str:
        """
        Takes Sketch IR and returns CadQuery python code.
        Supports error feedback for self-correction.
        """
        if error_feedback:
            prompt = self._construct_correction_prompt(sketch_ir_dict, error_feedback)
        else:
            prompt = self._construct_prompt(sketch_ir_dict)
        
        if self.client:
            print(f"--- [System] Calling LLM API (Self-Correction: {'Yes' if error_feedback else 'No'}) ---")
            return self._call_llm_api(prompt, sketch_ir_dict, log_dir)
        else:
            print(f"--- [System] No API Key found. Using Heuristic Generator ---")
            return self._generate_heuristic(sketch_ir_dict)

    def _call_llm_api(self, prompt, sketch_ir_dict, log_dir=None):
        try:
            if log_dir:
                filename = "llm_prompt_retry.txt" if "Correction" in prompt else "llm_prompt.txt"
                with open(os.path.join(log_dir, filename), "w", encoding="utf-8") as f:
                    f.write(prompt)

            response = self.client.chat.completions.create(
                model="deepseek-reasoner", 
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0
            )
            
            code = response.choices[0].message.content
            
            if log_dir:
                 filename = "llm_response_retry.txt" if "Correction" in prompt else "llm_response.txt"
                 with open(os.path.join(log_dir, filename), "w", encoding="utf-8") as f:
                    f.write(code)
            
            return self._clean_code(code)
        except Exception as e:
            print(f"[Error] LLM API Call failed: {e}")
            return self._generate_heuristic(sketch_ir_dict)

    def _get_system_prompt(self):
        return """You are an expert CadQuery programmer. 
Your task is to convert Hierarchical Sketch IR (JSON) into high-quality, valid Python code using CadQuery.

Follow these rules:
1. Use Chain-of-Thought: First, analyze the IR and describe the modeling steps.
2. Modeling Order:
   - Priority 1: Use the 'base' polyline/points to construct the main base solid (extrude).
   - Priority 2: Add/Subtract 'features' (PinArray, HeatSink, etc.) on the base.
3. Feature Handling:
   - HeatSink: Treat as a series of fins. Use the 'thickness' and 'fin_length' provided. Ensure they are correctly aligned and attached to the base. 
   - PinArray: Treat as a grid of holes.
4. Modeling Hint: When using .rect(w, h), it is centered on the workplane origin. To attach a feature to an edge, you must translate it by h/2. For example: .moveTo(x, y).rect(w, h) should be .moveTo(x, y + h/2).rect(w, h) to place the bottom edge at (x,y).
5. Correct Face Selectors: Use .faces(">Z") for top, .faces("<Z") for bottom, .faces(">Y") for back, etc.
6. White-list: cq.Workplane, polyline, close, extrude, circle, rect, hole, cut, union, faces, workplane, moveTo, pushPoints, cutThruAll, box.
7. Output Format: Reasoning followed by valid Python code. Wrap final result in 'result'.
"""

    def _construct_prompt(self, ir):
        # Few-shot examples could be added here
        return f"""
Analyze the following Hierarchical Sketch IR and generate CadQuery code.

IR Data:
{json.dumps(ir, indent=2)}

Steps:
1. Analyze the base contour and extrusion.
2. Identify features and their target faces.
3. Generate the Python script.

Output Format:
# Reasoning: <Your modeling steps>
import cadquery as cq
<Your code>
result = ...
"""

    def _construct_correction_prompt(self, ir, error_msg):
        return f"""
The previous CadQuery script generated an error. Please fix it.

IR Data:
{json.dumps(ir, indent=2)}

Error Message:
{error_msg}

Please analyze the error, provide reasoning for the fix, and output the corrected code.
"""

    def _clean_code(self, code):
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0]
        elif "```" in code:
            code = code.split("```")[1].split("```")[0]
        return code.strip()

    def _generate_heuristic(self, ir):
        # Fallback for HierarchicalSketchIR
        base = ir.get("base", {})
        features = ir.get("features", [])
        
        code = "import cadquery as cq\n\n"
        code += "# 1. Create base solid\n"
        code += "result = cq.Workplane('XY')\n"
        
        pts = base.get("points", [])
        extrude = base.get("extrude", 10.0)
        
        if pts:
            pts_str = ", ".join([f"({p[0]}, {p[1]})" for p in pts])
            code += f"result = result.polyline([{pts_str}]).close().extrude({extrude})\n"
        else:
            code += f"result = result.box(60, 40, {extrude})\n"
            
        # 2. Add features
        for f in features:
            op = f.get("op")
            f_type = f.get("type")
            p = f.get("params", {})
            
            if f_type == "PinArray":
                bc = p.get("base_center")
                rows = p.get("rows")
                cols = p.get("cols")
                sx = p.get("spacing_x")
                sy = p.get("spacing_y")
                r = p.get("pin_radius")
                code += f"\n# Feature: PinArray {rows}x{cols}\n"
                code += f"result = result.faces('>Z').workplane().pushPoints([\n"
                code += f"    ({bc[0]} + c*{sx}, {bc[1]} + r*{sy})\n"
                code += f"    for r in range({rows}) for c in range({cols})\n"
                code += f"]).circle({r}).cutThruAll()\n"
                
            elif f_type == "HeatSink":
                sp = p.get("start_point")
                n = p.get("num_fins")
                h = p.get("fin_height")
                l = p.get("fin_length") # Use new fin_length
                s = p.get("spacing")
                t = p.get("thickness", 1.0)
                code += f"\n# Feature: HeatSink {n} fins\n"
                code += f"for i in range({n}):\n"
                code += f"    fx = {sp[0]} + i*{s}\n"
                code += f"    fy = {sp[1]}\n"
                code += f"    # Create fin as a box, compensating for centered rect\n"
                code += f"    fin = cq.Workplane('XY').workplane(offset=0).moveTo(fx, fy + {l}/2).rect({t}, {l}).extrude({extrude})\n"
                code += f"    result = result.union(fin)\n"

            elif f_type == "Circle":
                center = p.get("center")
                radius = p.get("radius")
                if center and radius:
                    code += f"\n# Feature: Hole at {center} r={radius}\n"
                    code += f"result = result.faces('>Z').workplane().pushPoints([({center[0]}, {center[1]})]).circle({radius}).cutThruAll()\n"
                
        code += "\nresult = result"
        return code

    def _dist(self, p1, p2):
        return ((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)**0.5
