"""Static game export profiles. These are working budgets, not engine limits."""
PROFILES = {
    "roblox": (18000, .80, 2048),
    "unity": (60000, .90, 4096),
    "unreal": (100000, .95, 4096),
    "godot": (48000, .85, 4096),
    "custom": (None, 1., None),
}


def profile(target, device, limit=None, ratio=None, texture=None):
    cap, keep, size = PROFILES[target]
    if device == "mobile":
        cap = min(cap, 10000) if cap else None
        keep = .60
        size = min(size, 1024) if size else None
    if limit is not None:
        cap = limit
    if ratio is not None:
        keep = ratio
    if texture is not None:
        size = texture
    if cap is None or not 32 <= cap <= 1000000 or not 0 < keep <= 1:
        raise ValueError("Provide a per-mesh cap of 32..1000000 and ratio in (0,1]")
    if target == "roblox" and cap > 20000:
        raise ValueError("Roblox static mesh cap exceeds 20000")
    if size is not None and size not in (256,512,1024,2048,4096,8192):
        raise ValueError("Use a power-of-two texture size between 256 and 8192")
    return dict(target=target,device=device,max_triangles=cap,ratio=keep,texture=size)
