"""Run from inside backend/: adds GET /api/v1/crops and rain_5d_mm for the frontend."""
from pathlib import Path


def edit(path, old, new):
    p = Path(path)
    text = p.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"Could not patch {path}")
    p.write_text(text.replace(old, new, 1))


edit("app/routers/advisory.py", "            out[keys[status]].append({\"crop\": crop.code, \"name\": crop.name, \"reason\": why})\n    return out",
     "            out[keys[status]].append({\"crop\": crop.code, \"name\": crop.name, \"reason\": why})\n    out[\"rain_5d_mm\"] = round(sum(past[-5:]), 1)\n    return out")
edit("app/main.py", "@app.exception_handler",
     '@app.get("/api/v1/crops")\nasync def crops():\n    async with engine.connect() as c:\n'
     '        rows = await c.execute(text("SELECT id, code, name FROM crops WHERE NOT is_reference ORDER BY name"))\n'
     '        return [dict(r) for r in rows.mappings()]\n\n\n@app.exception_handler')
edit("app/main.py", "import httpx\n", "import httpx\nfrom sqlalchemy import text\n")
print("Patched")
