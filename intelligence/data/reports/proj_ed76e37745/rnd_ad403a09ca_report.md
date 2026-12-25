# Render Evaluation Report — `iron_golem` (`rnd_ad403a09ca`)

- **Project:** `proj_ed76e37745` | **Scene:** `validation_turntable` | **Reference:** `ref_iron_golem_front_1_0_0`
- **Status:** `EVALUATED` | **Compatibility:** `COMPATIBLE`

## Metrics Breakdown
- **Silhouette IoU:** `98.09%`
- **Bounding Box Match:** `100.00%`
- **Edge Similarity:** `17.91%`
- **Color/Texture Similarity:** `84.49%` (sharpness ratio `1.3423`)
- **SSIM:** `81.84%`
- **Luminance Delta:** `0.0992`

**Evidence Strip:** `E:\story-engine-workspace\red-poppy\intelligence\data\evidence\proj_ed76e37745\rnd_ad403a09ca\iron_golem_front_comparison.png`

## Detected Defects (3)
- **[Critical]** `geometry.edge_sim` — Edge contour mismatch: measured 17.91% vs min 85.00% (status: `confirmed`)
- **[Medium]** `texture.color_sim` — Color/texture similarity below threshold: measured 84.49% vs min 94.00% (status: `confirmed`)
- **[High]** `appearance.ssim` — Structural similarity (SSIM) below threshold: measured 81.84% vs min 92.00% (status: `confirmed`)

## Diagnostic Hypotheses (Unproven Until Experimentally Verified)
- (conf `0.68`, proven=`False`) Silhouette edges or internal limb creases do not align with reference. — *Test:* Check camera focal length and part offsets against reference view.
- (conf `0.84`, proven=`False`) Procedural or mis-mapped UV texture instead of exact vanilla box-UV atlas coordinates. — *Test:* Verify atlas_size, UV offsets, and Closest texture interpolation.
- (conf `0.72`, proven=`False`) Combined geometry + texture + shading divergence from reference. — *Test:* Inspect diff heatmap to isolate silhouette edge error vs interior UV error.

## Candidate Solutions & Pareto Trade-Offs
- **`box_uv_vanilla_spec`** (pareto=`True`): quality Δ `+0.45`, time Δ `+2.0%`, VRAM Δ `+4 MiB`
- **`manual_proportion_tweak`** (pareto=`True`): quality Δ `+0.14`, time Δ `+0.0%`, VRAM Δ `+0 MiB`

## Performance Telemetry
- Duration: `0.888s` | Samples: `2`
- Peak RAM: `13695.6 MiB` | Avg CPU: `19.1%`
- Peak VRAM: `1484.0 / 6141.0 MiB` | Avg GPU: `1.0%` | Temp: `61.0°C`
