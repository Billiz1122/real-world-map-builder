# Joint analysis of maps, satellite imagery and street views

For high-detail jobs, look for all three sources automatically. Work with files and background processes. Never open a browser, take screenshots or use Computer Use. Start with the OSM base or a supplied 2D plan, locate permitted orthorectified satellite or aerial imagery in the project or a licensed public data source, and use the [street workflow](street.md) to find perspectives. Check dates and actual coverage before combining them. Retain source, date, ground resolution, credits and permitted uses. The fitter reads local files. It does not download satellite imagery or infer camera calibration from a map link.

## Reproduce the offline example

Run from the skill directory in the configured environment. Choose a fresh output folder.

~~~sh
python scripts/rwm.py fit references/example45.json work/fusion45
~~~

On Windows use Run.cmd fit references/example45.json work/fusion45. The [synthetic fixture](example45.json) has a rendered plan mask, an overhead roof pattern, two training cameras and one independent street camera. The last comparison image is the orthographic render if the detected roof passed the checks. This fixture tests alignment and refinement under controlled conditions.

## Prepare a real site

1. Establish one metric coordinate frame with east X, north Y and up Z. For city jobs use tile-local coordinates throughout. Confirm the same building, orientation, construction period and metric scale using landmarks. Keep adjacent towers separate. Look for displaced roofs, shadows, roof overhangs and renovations.
2. Prepare [street cameras, masks and corner correspondences](multiview.md). Use two or more distinct calibrated training positions per fitted box and hold out another view. Do not use repeated rotations at one position. The agent prepares the job from evidence and runs it without handing routine file preparation to the user. Never invent measurements.
3. Add the following section to the fit job, changing paths, coordinates and IDs to match the site. All paths resolve from the job file.

~~~json
{
  "fusion": {
    "map": {"district":"base/district.json", "sigma_m":0.25},
    "satellite": {"image":"ortho.png", "mask":"clear.png", "center":[5,5], "mpp":0.025},
    "bindings": {"House":"Building_42_0"}
  }
}
~~~

A binding maps a rectangular parts key to a map feature. Use exactly one of these map sources.

- A district.json file from build. Split cropped or irregular outlines into verified rectangular sections first.
- A map object with polygons keyed by feature ID, each an ordered array of [east,north] ground coordinates.
- A map image with its own center and mpp. Set binary to true for white footprint masks on black. Otherwise the detector searches for closed edges near the initial box. The binding value is only a label in raster mode. Inspect the result when labels, roads or adjacent buildings obscure the outline.

For north-up raster inputs, center is the metric XY at the image center and mpp is metres per square pixel. For rotated or planar misaligned rasters, add controls to either raster definition. Supply at least five distributed rows of [east,north,u,v] using source pixels measured from the upper left. The output uses the same image dimensions and the specified north-up center and mpp. The fitter rectifies the plane and rejects control errors above three output pixels. This cannot recover elevation or remove building lean. Supply orthorectified images at a useful resolution. Avoid nominally upscaling coarse imagery. Use a white valid mask and black out trees, shadow, other structures and unknown pixels.

## Review and repeat

The fitter matches closed rectangular contours to the map. It rejects a poor initial map match, a cropped district feature, or a footprint outside the crop. It skips uncertain roof matches below 0.65 overlap, under 65 percent visible or under eight pixels on the short axis. A skipped roof leaves the map and street constraints active. Verify that clearance masks are accurate. A matched roof supplies XY evidence and roof texture. Street views supply facade texture and height evidence. The algorithm assumes the roof boundary follows the walls. For overhangs, stepped roofs, irregular structures or ambiguous matches, split parts or model separately. Do not force a rectangle onto a complex landmark.

Inspect alignment.png (blue map outline, green detected roof), fusion.json (overlap, errors and warnings), fit.json (geometry changes), compare images (reference, Blender render and difference), scores.json, iterations.json and REVIEW.md. Check ground dimensions, roof, street facades and seams together. sigma_m sets the map uncertainty in metres. Choose it using source accuracy. Keep it positive. The geometry solver combines map residuals normalized by uncertainty with street and overhead pixel errors. Blender renders from perspective and orthographic cameras. High quality permits 12 geometry passes and up to five texture corrections. The best training round is kept when improvement stops. Use the held-out view only for evaluation. Do not convert an overlap or color error into a percentage of real-world accuracy.

For city jobs use the same section in each building job. Re-run city with --resume --jobs. The cache tracks map, mask and overhead image bytes. Check the per-building roof_matches and map_parts counts. Refresh photos and recalibrate when the model conflicts with evidence. If a layer is absent, continue with supported sources, name the missing layer and label inferred regions. Do not claim three-source verification for a two-source fit. Preserve all required credits with exports.
