# Visual material inspection and water

Before modeling and again before game export, visually inspect supplied references, licensed views, aerial views, and Blender renders. Use an image-capable agent. Look beyond names and scores. The CLI suggests labels using OSM attributes and object or material names. It does not see the scene like a vision model. If unable to view images, report that limitation explicitly.

## Find water in every view

1. Inspect all visible regions, including unmarked areas. Follow shorelines, banks, pool edges, basin rims, waterlines, connected channels and depth boundaries. Check reflections, ripples, refraction, foam, wet edges, waterfalls, jets and color changes across views. Water can be clear, muddy, green, gray, dark or stylized. Blue paint, glass, sky, polished floors, wet pavement and reflected sky can look like water.
2. Use labels and corrections from the user as strong evidence for the indicated region. Match it to the exact mesh, faces or slot. Compare another view when available. A user identifying water below an animal sculpture does not make the animal, entire pedestal, surrounding vegetation or every blue surface water.
3. Separate open water, contained water, decorative water, foam, solid supports, dry land and nearby objects. For a sculpture representing a wave, label the visible water effect separately from its unknown physical substrate. Avoid inventing swimmable volume. Keep separate dates when levels differ.
4. Inspect each other material by part. Consider wood grain, plank joins, stone strata, concrete seams, rust, specular highlights and metal fasteners. Log object kind independently from surface. Use unknown when evidence conflicts. Preserve existing UVs and artwork.
5. Run materials on the original master. Read materials.json and WATER_REVIEW.md. The latter is a candidate list only. Inspect unlisted surfaces too. Write a review JSON in the workspace with source names and zero-based slot numbers. Include actual supporting evidence and confidence. The agent writes this file, without asking the user for routine annotations.

~~~sh
python scripts/rwm.py materials work/Map.blend work/audit
python scripts/rwm.py materials work/Map.blend work/reviewed --review work/labels.json --separate --water-finish
~~~

~~~json
{
  "Fountain#0":{"kind":"basin","material":"stone","confidence":"medium","evidence":"Side photo shows stacked stone edges"},
  "Fountain#1":{"kind":"water_effect","material":"water","confidence":"high","evidence":"User identified the cascading surface"},
  "Fountain#2":{"kind":"wave_foam","material":"foam","confidence":"medium","evidence":"White crests on the waterline"}
}
~~~

Use waterbody for actual lakes, rivers or sea, pool_water for contained water and water_effect for decorative surfaces. Supported material names are the keys in scripts/surfaces.py plus unknown. Use low, medium or high confidence. Use #slot for mixed objects. A source name alone applies to every slot. If surfaces share one slot, split faces manually in a working copy first. Resolve duplicate names and linked city objects in their source tile. --separate splits reviewed standalone static meshes by kind and material and checks face counts. --water-finish affects only confirmed high-confidence water with an existing Principled shader. It preserves color and textures and adjusts unlinked roughness, metallic and IOR. It does not simulate water. Keep the source.

6. Inspect Classified.blend at close range and from another angle. Verify the named surfaces, transitions, reflections and silhouette. Check that the other objects remain intact. For Roblox run optimize on the final reviewed copy. Use Terrain water only for appropriate volumes after reviewing gameplay scale and boundaries. Keep small fountains and stylized foam as separate meshes. Material suggestions are hints for the engine. Verify the imported result separately. Never assume FBX transports Blender shader graphs, water physics or Roblox material settings.
