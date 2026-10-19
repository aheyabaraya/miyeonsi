"""Pure presentation semantics. No progression, rewards, save I/O, or randomness."""
import math

PRESENTATION_VERSION = "lua.motion.0.2"
FRAMES = {
    "neutral": "images/lua/lua_base_open.png",
    "blink": "images/lua/lua_blink.png",
    "talk": "images/lua/lua_talk.png",
    "smile": "images/lua/lua_smile.png",
}


def pose_for_node(node_id):
    """Semantic expression reconstructs from the saved narrative cursor."""
    return "smile" if node_id in ("demo.library.accept", "demo.library.promise", "demo.campus.bye") else "neutral"


def sample_animation(seconds, pose="neutral", talking=False, reduced=False):
    if pose not in ("neutral", "smile"):
        raise ValueError("Unknown semantic Lua pose")
    t = max(0., float(seconds))
    if reduced:
        return {"frame": pose, "breath": 0., "sway": 0., "blink": False, "talk": False}
    blink = 3.05 <= t % 4.6 < 3.19 or 8.1 <= t % 13.8 < 8.22
    mouth = bool(talking and (t % .43 < .14 or .23 <= t % .43 < .33))
    # Independent sprite drawings drive eyes and mouth; transforms only add quiet breathing.
    frame = "blink" if blink else "talk" if mouth else pose
    return {"frame": frame, "breath": math.sin(t * 2 * math.pi / 4.8),
            "sway": math.sin(t * 2 * math.pi / 7.2), "blink": blink, "talk": mouth and not blink}
