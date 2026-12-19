"""Evidence-based semantic labels. A name is a hint, not a physical measurement."""
import re
import json

# Material, recommended Roblox surface, roughness, metalness, vocabulary
TABLE={
    "foam":("SmoothPlastic",.46,0,"foam ฟองคลื่น"),
    "water":("Water",.09,0,"water pond river lake sea น้ำ แม่น้ำ ทะเล"),
    "wood":("Wood",.58,0,"wood wooden timber trunk hardwood oak teak ไม้"),
    "planks":("WoodPlanks",.62,0,"planks woodplanks boards ไม้กระดาน"),
    "steel":("Metal",.32,1,"steel stainless เหล็กกล้า สแตนเลส"),
    "iron":("Metal",.42,1,"iron เหล็ก"),
    "metal":("Metal",.36,1,"metal metallic aluminium aluminum copper brass โลหะ"),
    "stone":("Rock",.79,0,"stone rock rocks boulder onyx หิน"),
    "granite":("Granite",.45,0,"granite แกรนิต"),
    "marble":("Marble",.28,0,"marble หินอ่อน"),
    "concrete":("Concrete",.82,0,"concrete cement คอนกรีต ปูน"),
    "asphalt":("Asphalt",.92,0,"asphalt tarmac ยางมะตอย"),
    "glass":("Glass",.12,0,"glass glazing กระจก"),
    "brick":("Brick",.83,0,"bricks brick masonry อิฐ"),
    "sand":("Sand",.94,0,"sand ทราย"),
    "grass":("Grass",.93,0,"grass turf หญ้า"),
    "foliage":("LeafyGrass",.76,0,"hedge foliage crown ใบไม้"),
    "soil":("Ground",.91,0,"earth dirt soil ดิน"),
    "plastic":("SmoothPlastic",.4,0,"plastic pvc acrylic พลาสติก"),
    "fabric":("Fabric",.86,0,"cloth fabric canvas ผ้า"),
    "tile":("CeramicTiles",.34,0,"ceramic tiles tile กระเบื้อง"),
    "rubber":("Rubber",.73,0,"rubber ยาง"),
}
KINDS={
    "bridge":"bridge สะพาน","railing":"rail rails railing railings handrail ราว",
    "roof":"roof rooftop หลังคา","wall":"wall walls facade ผนัง กำแพง",
    "window":"window windows หน้าต่าง","door":"door doors ประตู",
    "road":"road highway street ถนน","pavement":"pavement sidewalk walkway footway ทางเท้า",
    "building":"building house shop tower อาคาร บ้าน","tree":"tree trunk crown ต้นไม้",
    "sign":"sign signage ป้าย","lettering":"letter letters text glyph อักษร",
    "waterbody":"water pond river lake sea น้ำ แม่น้ำ ทะเล","park":"park สวน",
    "ground":"ground terrain soil พื้น","plaza":"plaza","stairs":"steps stairs treads riser บันได",
    "rock":"rock rocks boulder หิน","bush":"hedge bush shrub พุ่มไม้",
    "light":"lamp streetlight light โคมไฟ","pillar":"pier piers pillar column เสา",
    "bench":"bench seat ม้านั่ง","fence":"fence รั้ว","ornament":"filigree crest finials ornament",
}


def words(value):
    value=re.sub("([a-z])([A-Z])",r"\1 \2",str(value))
    return set(re.findall(r"[a-z]+|[ก-๙]+",value.lower()))


def detect(value):
    tokens=words(value)
    hits={k for k,v in TABLE.items() if tokens.intersection(v[3].split()) or k in tokens}
    if hits & {"steel","iron"}:
        hits.discard("metal")
    if "planks" in hits:
        hits.discard("wood")
    return hits


def classify(name, slot="", tags=None, review=None):
    tags=tags or {}
    review=review or {}
    terms=words(name)
    kind=next((k for k,aliases in KINDS.items() if terms.intersection(aliases.split())),"unknown")
    if tags.get("bridge") not in (None,"no"):
        kind="bridge"
    elif tags.get("natural")=="water":
        kind="waterbody"
    elif "highway" in tags:
        kind="road"
    elif "building" in tags:
        kind="building"
    label="unknown"
    evidence="none"
    confidence="unknown"
    tag=tags.get("building:material") or tags.get("material") or tags.get("surface")
    for source,value in (("map_tag",tag),("material_name",slot),("object_name",name)):
        hits=detect(value or "")
        if hits:
            label=next(iter(hits)) if len(hits)==1 else "unknown"
            evidence=source
            confidence="medium" if source=="map_tag" else "low"
            if len(hits)>1:
                evidence="conflicting_"+source
                confidence="unknown"
            break
    if kind=="waterbody" and not tag and not hits:
        label,evidence,confidence="water","waterbody_hint","low"
    if review:
        if not review.get("evidence") or review.get("confidence") not in ("low","medium","high"):
            raise ValueError("Review requires evidence and confidence")
        kind=review.get("kind",kind)
        if "material" in review:
            label=review["material"]
            if label not in TABLE and label!="unknown":
                raise ValueError("Unsupported material "+label)
            confidence=review["confidence"] if label!="unknown" else "unknown"
            evidence=review["evidence"]
    if not review and label=="water" and kind!="waterbody":
        kind="water_candidate"
    rb,rough,metal,_=TABLE.get(label,(None,None,None,""))
    if label=="water" and kind!="waterbody":
        rb=None
    return dict(kind=kind,material=label,confidence=confidence,evidence=evidence,
                roblox=rb,roughness_hint=rough,metallic_hint=metal,
                water_mode=("terrain_candidate" if kind=="waterbody" else "decorative_mesh") if label=="water" else None)


def annotate(obj, row):
    obj["rwm_kind"]=row["kind"]
    obj["rwm_material"]=row["material"]
    obj["rwm_evidence"]=row["evidence"]
    obj["rwm_confidence"]=row["confidence"]
    obj["rwm_surface"]=json.dumps(row,ensure_ascii=False)


def describe(obj, overrides=None):
    name=obj.get("source_name",obj.name)
    overrides=overrides or {}
    prior=json.loads(obj["rwm_surface"]) if obj.get("rwm_surface") else None
    if obj.get("rwm_slots") and not overrides:
        return json.loads(obj["rwm_slots"])
    stored=json.loads(obj.get("rwm_slots","[]"))
    labels=[]
    for i,mat in enumerate(list(obj.data.materials) or [None]):
        slot=mat.name if mat else ""
        review=overrides.get(name+"#"+str(i),overrides.get(name))
        if not review and i<len(stored) and stored[i].get("name")==slot:
            labels.append(stored[i])
            continue
        row=classify(name,slot,review=review)
        if prior and not review and (prior["confidence"] in ("high","medium") or row["material"]=="unknown"):
            row=prior
        labels.append(dict(slot=i,name=slot,**row))
    return labels


def save(folder,rows):
    (folder/"materials.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding="utf8")
