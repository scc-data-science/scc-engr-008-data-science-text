"""
The purpose of this script is to convert all `.qmd` source files into equivalent
`.ipynb` files that can be downloaded directly from the associated HTML page.
"""


import json
import os
import re
import subprocess
from pathlib import Path

output_dir = Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_book")).resolve()
project_dir = Path(os.environ.get("QUARTO_PROJECT_DIR", ".")).resolve()

qmd_files = [
    p for p in project_dir.rglob("*.qmd")
    if not any(part.startswith((".", "_")) for part in p.relative_to(project_dir).parts)
]

for qmd_path in qmd_files:
    rel_path = qmd_path.with_suffix(".ipynb").relative_to(project_dir)
    dest_path = output_dir / rel_path

    # Skip conversion if .ipynb already exists and is newer than the .qmd source
    if dest_path.exists() and dest_path.stat().st_mtime >= qmd_path.stat().st_mtime:
        continue

    subprocess.run(["quarto", "convert", str(qmd_path)], check=True)
    
    ipynb_path = qmd_path.with_suffix(".ipynb")
    if ipynb_path.exists():
        # Load the generated notebook JSON
        with open(ipynb_path, "r", encoding="utf-8") as f:
            nb = json.load(f)

        # Check if the first cell is a raw YAML front-matter cell
        if nb.get("cells") and nb["cells"][0].get("cell_type") == "raw":
            raw_source = "".join(nb["cells"][0].get("source", []))
            if raw_source.lstrip().startswith("---"):
                # Extract title: "..." or title: ... from the YAML
                match = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', raw_source, re.MULTILINE)
                if match:
                    title = match.group(1).strip()
                    # Replace the raw YAML cell with an H1 Markdown cell
                    nb["cells"][0] = {
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": [f"# {title}\n"]
                    }
                else:
                    # Remove the raw YAML cell if no title is present
                    nb["cells"].pop(0)

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(dest_path, "w", encoding="utf-8") as f:
            json.dump(nb, f, indent=1, ensure_ascii=False)
        
        ipynb_path.unlink()  # Remove temporary .ipynb from the source folder
        print(f"[post-render] Updated: {dest_path}")
