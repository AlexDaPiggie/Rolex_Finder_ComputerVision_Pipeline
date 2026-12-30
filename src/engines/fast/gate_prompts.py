"""
Text prompts for the "is there a watch at all?" check, which replaces the detector's "no watch" answer.
Their SigLIP2 embeddings are computed once (experiments/modal/modal_siglip.py), so the server needs no text model.
"""
WATCH_PROMPTS = [
    "a photo of a wristwatch",
    "a close-up photo of a watch dial",
    "a watch worn on a wrist",
    "a watch for sale, with its bracelet",
    "a vintage pocket watch or wristwatch",
]

NOT_WATCH_PROMPTS = [
    "a photo of a person",
    "a photo of a building or a street",
    "a photo of a landscape",
    "a photo of food or drink",
    "a photo of an animal",
    "a photo of a car",
    "a document, poster or page of text",
    "a screenshot of a website",
    "a drawing or a logo",
    "a ring, necklace or other jewellery",
    "an empty box or packaging",
    "a household object",
]

# Dial-colour check: extra Stella photos only count when the photo is closer to a lacquer-dial sentence than to a
# plain-dial one. Without it the casual style of those photos made ordinary President snapshots look like Stella.
BRIGHT_DIAL_PROMPTS = [f"a Rolex Day-Date with a glossy solid {c} lacquer dial" for c in (
    "turquoise", "light blue", "bright red", "oxblood red", "bright green", "yellow", "orange", "coral", "pink",
    "salmon", "purple", "lavender")]
PLAIN_DIAL_PROMPTS = [f"a Rolex Day-Date with a {c} dial" for c in (
    "champagne gold", "silver", "white", "black", "grey", "dark navy blue sunburst", "dark green sunburst",
    "brown wood", "mother of pearl", "diamond paved", "rose gold", "ice blue")]
