"""sRGB display swatches and response, estimated under neutral light."""

# Hex sRGB, metalness and roughness. No flat images or borrowed texture maps.
PALETTE = {
    "pearl": ("496B8F", 0.48, 0.218),
    "gap": ("101217", 0.08, 0.58),
    "seal": ("22252a", 0.06, 0.53),
    "black": ("14171d", 0.24, 0.27),
    "under": ("141518", 0.01, 0.92),
    "frit": ("151f29", 0.29, 0.21),
    "solar": ("253847", 0.32, 0.158),
    "sun": ("152933", 0.32, 0.125),
    "heater": ("534748", 0.39, 0.38),
    "wiper": ("32373a", 0.41, 0.32),
    "mirror": ("c6d1dc", 0.94, 0.08),
    "bright": ("c7d0dc", 0.825, 0.207),
    "polish": ("f2f3f7", 0.9, 0.131),
    "alloy": ("c8cbd0", 0.785, 0.269),
    "milled": ("e2e5ec", 0.83, 0.17),
    "pocket": ("767c86", 0.72, 0.255),
    "gunmetal": ("414855", 0.65, 0.288),
    "dark": ("272b32", 0.26, 0.47),
    "grille": ("222830", 0.37, 0.286),
    "grilleEdge": ("414854", 0.49, 0.305),
    "rubber": ("242529", 0.0, 0.774),
    "sidewall": ("303035", 0.022, 0.65),
    "tread": ("25262b", 0.01, 0.83),
    "groove": ("17191d", 0.014, 0.91),
    "steel": ("888990", 0.64, 0.36),
    "graphite": ("454950", 0.48, 0.35),
    "gold": ("dd9d36", 0.72, 0.24),
    "honey": ("ab671b", 0.62, 0.29),
    "amber": ("ec7109", 0.26, 0.205),
    "marker": ("ffa21e", 0.33, 0.239),
    "ruby": ("8e0614", 0.38, 0.227),
    "claret": ("490615", 0.24, 0.27),
    "red": ("d10b21", 0.26, 0.175),
    "signal": ("fc2433", 0.23, 0.145),
    "white": ("f4f3e5", 0.21, 0.192),
    "crystal": ("dce6f0", 0.28, 0.127),
    "redLens": ("b00921", 0.3, 0.126),
    "projector": ("3f6687", 0.58, 0.105),
    "silver": ("bec7d1", 0.86, 0.148),
    "flute": ("ccd1dc", 0.54, 0.25),
    "green": ("62b16a", 0.28, 0.205),
    "blue": ("1671b2", 0.38, 0.165),
}
PALETTE.update(
    {
        "slate": ("2F3035", 0.02, 0.61),
        "soft": ("26272C", 0.02, 0.56),
        "softEdge": ("3F4147", 0.025, 0.54),
        "piano": ("17191E", 0.21, 0.233),
        "control": ("292B31", 0.075, 0.42),
        "label": ("DFE4E4", 0.14, 0.38),
        "dial": ("141922", 0.13, 0.34),
        "dialGlass": ("344659", 0.24, 0.179),
        "ice": ("77C2DA", 0.25, 0.24),
        "hot": ("D5372E", 0.25, 0.25),
        "needle": ("F53B2F", 0.18, 0.20),
        "lcd": ("19242A", 0.28, 0.207),
        "satin": ("A4A5A7", 0.68, 0.296),
        "brushed": ("706F70", 0.56, 0.342),
        "accent": ("6C584D", 0.29, 0.236),
        "roofLiner": ("B8B6B0", 0.0, 0.93),
        "pillarTrim": ("B1B0AB", 0.0, 0.68),
        "roofPlastic": ("C9C7C1", 0.02, 0.61),
        "lightPanel": ("ADB2B0", 0.12, 0.31),
        "carpet": ("34343A", 0.0, 0.986),
        "mat": ("282A30", 0.0, 0.973),
        "belt": ("4A4B50", 0.065, 0.71),
        "cloth": ("9D9B97", 0.0, 0.92),
        "bolster": ("82807E", 0.0, 0.837),
        "sideTrim": ("74736F", 0.035, 0.658),
        "weave": ("B1AFAC", 0.022, 0.946),
        "thread": ("CBC8BE", 0.0, 0.916),
        "premium": ("44464C", 0.016, 0.809),
        "piping": ("55575D", 0.04, 0.58),
        "leather": ("393a3E", 0.028, 0.49),
        "vinyl": ("33353A", 0.044, 0.526),
        "titanium": ("8F8D8A", 0.02, 0.688),
        "buckle": ("B72422", 0.06, 0.394),
    }
)
OPACITY = {"crystal": 0.118, "redLens": 0.33, "solar": 0.32, "sun": 0.50, "dialGlass": 0.14}

# US brochure p.14. Names and retail restrictions come from Chevrolet.
# Colors and response are artist estimates. No spectrophotometry or paint codes.
PAINTS = {
    "Atlantis Blue Metallic": PALETTE["pearl"],
    "Silver Ice Metallic": ("B8BEC5", 0.64, 0.249),
    "Champagne Silver Metallic": ("AEA597", 0.55, 0.245),
    "Ashen Gray Metallic": ("55565B", 0.51, 0.228),
    "Black Granite Metallic": ("232328", 0.48, 0.219),
    "Summit White": ("ECEDEB", 0.16, 0.258),
    "Butte Red Metallic": ("7B3034", 0.53, 0.239),
    "Crystal Red Tintcoat": ("972029", 0.44, 0.203),
    "White Diamond Tricoat": ("E9E5DA", 0.36, 0.223),
}


def linear(recipe):
    rgb, metal, rough = recipe

    def component(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return [[component(v) for v in bytes.fromhex(rgb)], metal, max(0.115, rough)]


def swatches(app):
    """Keep package-only colors out of the ordinary 1LT and LS menus."""
    limited = app.code in ("1FL", "2SA")
    labels = []
    for name, recipe in PAINTS.items():
        if name == "Summit White" and app.luxury:
            continue
        if name == "Butte Red Metallic" and (limited or app.code == "1LS"):
            continue
        if name in ("Crystal Red Tintcoat", "White Diamond Tricoat") and (
            limited or app.code == "1LS" or app.code.startswith("1LT")
        ):
            continue
        note = (
            "illustration"
            if limited
            else "spring 2014 estimate"
            if name == "Butte Red Metallic"
            else "estimate"
        )
        labels.append([name + " · " + note, "#" + recipe[0], *linear(recipe)])
    return labels
