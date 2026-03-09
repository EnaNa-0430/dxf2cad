import os
import sys
import json
import argparse
import datetime
from src.drawing2cad import Drawing2CAD
from src.llm_agent import LLMAgent
try:
    from src.cad_runner import CadRunner
except ImportError:
    CadRunner = None

class Logger(object):
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "a", encoding="utf-8")

    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
        self.log.flush()

    def flush(self):
        self.terminal.flush()
        self.log.flush()

def main():
    # 0. Check arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/mixed_part.dxf", help="Input DXF file")
    parser.add_argument("--viz", action="store_true", help="Start visualization server after generation")
    args = parser.parse_args()

    # Setup Logging
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = os.path.join("logs", f"run_{timestamp}")
    os.makedirs(log_dir, exist_ok=True)
    
    sys.stdout = Logger(os.path.join(log_dir, "pipeline.log"))

    print("=== Starting AI+CAD Pipeline (Enhanced) ===")
    print(f"Log Directory: {log_dir}")
    
    # 1. Input Data
    input_file = args.input
    if not os.path.exists(input_file):
        print(f"Generating test data: {input_file}...")
        if "complex" in input_file:
            import src.generate_complex_dxf
            src.generate_complex_dxf.create_complex_dxf(input_file)
        else:
            import src.generate_test_dxf
            src.generate_test_dxf.create_test_dxf(input_file)
    
    print(f"[Step 1] Reading Input: {input_file}")
    
    # 2. Drawing2CAD (Enhanced Geometric Parsing)
    print("\n[Step 2] Running Drawing2CAD (Graph-based Recognition)...")
    d2c = Drawing2CAD()
    try:
        # Now returns HierarchicalSketchIR
        hier_ir = d2c.process(input_file)
        sketch_dict = hier_ir.model_dump() # Pydantic model_dump
        
        print(f"   -> Extracted Hierarchical IR.")
        print(f"   -> Base contour: {len(hier_ir.base.points)} points.")
        print(f"   -> Features: {len(hier_ir.features)} detected.")
        
        # Save IR to log
        sketch_ir_path = os.path.join(log_dir, "sketch_ir.json")
        with open(sketch_ir_path, "w") as f:
            json.dump(sketch_dict, f, indent=2)

        # Visualization
        print(f"   -> Visualizing Sketch IR...")
        from src.viz_sketch_ir import SketchIRVisualizer
        viz = SketchIRVisualizer(sketch_dict)
        viz_output = os.path.join(log_dir, "sketch_viz.png")
        viz.visualize(viz_output)
        print(f"   -> Visualization saved to {viz_output}")
            
    except Exception as e:
        print(f"   [Error] Drawing2CAD failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # 3. LLM Reasoning (Code Generation with Feedback Loop)
    print("\n[Step 3] Invoking LLM for Modeling Strategy...")
    llm = LLMAgent()
    
    last_error = None
    max_retries = 3
    
    for attempt in range(max_retries):
        print(f"   -> Attempt {attempt+1}/{max_retries}...")
        
        # Pass log_dir and last_error for self-correction
        cad_code = llm.generate_code(sketch_dict, log_dir=log_dir, error_feedback=last_error)
        
        # Save generated code
        with open("output/generated_model.py", "w", encoding="utf-8") as f:
            f.write(cad_code)
        
        # 4. CadQuery Execution & Validation
        print("\n[Step 4] Executing & Validating CadQuery Script...")
        if CadRunner:
            runner = CadRunner(output_dir="output")
            success, msg = runner.execute(cad_code, output_filename=f"final_model{timestamp}.step")
            
            if success:
                print(f"   -> [Success] {msg}")
                break
            else:
                print(f"   -> [Failure] {msg[:200]}...") # Truncate log output
                last_error = msg
                if attempt < max_retries - 1:
                    print("   -> Self-Correction: Feeding error back to LLM...")
                else:
                    print("   -> Max retries reached. Pipeline failed.")
        else:
            print("   -> [Warning] CadRunner not available (CadQuery import failed). Skipping execution.")
            break
    
    print("\n=== Pipeline Completed ===")
    
    if args.viz:
        print("\n[Visualizer] Starting CadQuery Server...")
        import subprocess
        try:
            subprocess.run(["cq-server", "run", "output/generated_model.py"], check=True)
        except KeyboardInterrupt:
            print("\nServer stopped.")
        except FileNotFoundError:
            print("cq-server not found.")

if __name__ == "__main__":
    main()
