"""Blender render setup for RTX 4050 6GB VRAM. Auto-detects EEVEE engine name."""
import subprocess
import bpy


def detect_eevee_engine() -> str:
    enum_items = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE_NEXT" in enum_items:
        return "BLENDER_EEVEE_NEXT"
    if "BLENDER_EEVEE" in enum_items:
        return "BLENDER_EEVEE"
    return enum_items[0]


def configure_render(res=(960, 540), samples=16, fps=24):
    scene = bpy.context.scene
    engine = detect_eevee_engine()
    scene.render.engine = engine
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    # EEVEE samples (compatible across Blender 4.x / 5.x)
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = samples
    if hasattr(eevee, "use_volumetric_lights"):
        eevee.use_volumetric_lights = True
    if hasattr(eevee, "volumetric_samples"):
        eevee.volumetric_samples = 32
    return engine


def query_vram_mb() -> str:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
            text=True,
            timeout=5,
        ).strip()
        return out
    except Exception as exc:
        return f"unavailable ({exc})"
