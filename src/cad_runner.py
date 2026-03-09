import cadquery as cq
import os
import traceback

class CadRunner:
    def __init__(self, output_dir="output"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def execute(self, code, output_filename="model.step"):
        """
        Executes CadQuery code and exports the result.
        Returns (success: bool, message: str)
        """
        try:
            # Unified execution environment
            # We include 'cq' in the environment so the script can use it
            env = {"cq": cq}

            # Execute the code
            # Note: Using exec can be dangerous; in a production system, use a sandbox.
            exec(code, env, env)

            # Retrieve result
            part = env.get("result") or env.get("part")
            if part is None:
                return False, "No 'result' or 'part' variable found in generated code."

            # Geometric Validity Check
            if hasattr(part, "isValid") and not part.isValid():
                return False, "Generated geometry is invalid (non-manifold or other issues)."

            # Export
            output_path = os.path.join(self.output_dir, output_filename)
            cq.exporters.export(part, output_path)

            return True, f"Successfully exported to {output_path}"

        except Exception:
            # Return full traceback to be fed back to LLM
            return False, f"Execution Error:\n{traceback.format_exc()}"
