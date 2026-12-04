import dash
from dash import dcc, html, Input, Output, State
from plotly import data
import plotly.graph_objects as go
import json
import pandas as pd
import base64
import io
import base64
import os
from flask import session
from auth import is_email_allowed, register_user, verify_user, reset_password
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from translations import TRANSLATIONS, translate_name


# ================= SVG FLECHES EN BASE64 =================  ← ICI
def make_arrow_b64(color_hex, direction="up"):
    if direction == "up":
        points = "15,2 28,26 2,26"
    else:
        points = "15,28 2,4 28,4"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30">
  <polygon points="{points}" fill="{color_hex}" />
</svg>'''
    b64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{b64}"

ARROW_UP_GREEN = make_arrow_b64("#1a9641", "up")
ARROW_DOWN_RED = make_arrow_b64("#d7191c", "down")

# ================= ICONE LEGENDE (flèche verte + flèche rouge combinées) =================
def make_legend_icon_b64():
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30">
  <polygon points="15,2 28,26 2,26" fill="#1a9641" />
  <polygon points="45,28 58,4 32,4" fill="#d7191c" />
</svg>'''
    b64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{b64}"

LEGEND_ICON = make_legend_icon_b64()

# ================= GEOJSON =================
with open("morocco_Province_level_2.geojson", encoding="utf-8") as f:
    geo_provinces = json.load(f)
with open("morocco_Region_level_1.geojson", encoding="utf-8") as f:
    geo_regions = json.load(f)
print([f["properties"]["shape1"] for f in geo_regions["features"]])


MAROC_SUD_COMBINE = "Maroc - Régions du Sud combinées"

regions = [
    "Maroc", MAROC_SUD_COMBINE, "Tanger-Tétouan-Al Hoceima", "Casablanca-Settat", "Rabat-Salé-Kénitra",
    "Béni Mellal-Khénifra", "L'Oriental", "Fès-Meknès",
    "Marrakech-Safi", "Drâa-Tafilalet", "Souss-Massa",
    "Laâyoune-Sakia El Hamra", "Dakhla-Oued Ed-Dahab",
    "Guelmim-Oued Noun", "Régions du Sud"
]

REGIONS_GROUPES = {
    "Régions du Sud": [
        "Laâyoune-Sakia El Hamra",
        "Dakhla-Oued Ed-Dahab",
        "Guelmim-Oued Noun"
    ]
}
NATIONAL_REGIONS = ["Maroc", MAROC_SUD_COMBINE]
REGIONAL_REGIONS = [r for r in regions if r not in NATIONAL_REGIONS]

# Mapping pour récupérer les noms shape1 des régions
REGIONS_LEVEL1 = [f["properties"]["shape1"] for f in geo_regions["features"]]

# ================= MAROC AVEC RÉGIONS DU SUD FUSIONNÉES =================
def build_combined_south_geojson(geo_regions_data, south_names):
    """Fusionne les géométries des régions listées dans south_names en une seule
    forme, et renvoie une nouvelle FeatureCollection région-level où ces régions
    sont remplacées par une unique feature 'Régions du Sud'."""
    south_features = [f for f in geo_regions_data["features"] if f["properties"]["shape1"] in south_names]
    other_features = [f for f in geo_regions_data["features"] if f["properties"]["shape1"] not in south_names]

    merged_geom = unary_union([shape(f["geometry"]) for f in south_features])
    merged_feature = {
        "type": "Feature",
        "properties": {"shape1": "Régions du Sud"},
        "geometry": mapping(merged_geom)
    }

    return {"type": "FeatureCollection", "features": other_features + [merged_feature]}

geo_regions_sud_combine = build_combined_south_geojson(geo_regions, REGIONS_GROUPES["Régions du Sud"])
REGIONS_LEVEL1_COMBINE = [f["properties"]["shape1"] for f in geo_regions_sud_combine["features"]]

COLOR_PALETTE = [
    ("#deebf7", "Très clair"), ("#c6dbef", "Clair"), ("#9ecae1", "Moyen clair"),
    ("#6baed6", "Moyen"), ("#4292c6", "Foncé"), ("#2171b5", "Très foncé"), ("#084594", "Profond"),
    ("#d4537e", "Rose"), ("#e24b4a", "Rouge"), ("#639922", "Vert"),
    ("#7f77dd", "Violet"), ("#ef9f27", "Ambre"),
]

# ================= CONFIG LABEL =================
MAP_LABEL_CONFIG = {
    "Maroc": {
        "default_length": 0.5,
        "zoom": 3.8,
        "text_size": 17,
        "evo_size": 17,
        "provinces": {
            "Tanger-Tétouan-Al Hoceima": {"length": 3, "side": "left", "anchor_offset": {"lon": -0.5,  "lat": 0.1}},
            "L'Oriental":                  {"length": 2, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": 0.05}},
            "Fès-Meknès":                {"length": 5, "side": "right", "anchor_offset": {"lon": 0.0,  "lat": -0.3}},
            "Rabat-Salé-Kénitra":        {"length": 2, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.1}},
            "Béni Mellal-Khénifra":      {"length": 7, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": -0.55}},
            "Casablanca-Settat":         {"length": 2, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.1}},
            "Marrakech-Safi":            {"length": 2.5, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.0}},
            "Drâa-Tafilalet":            {"length": 3.5, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": -0.6}},
            "Souss-Massa":               {"length": 2, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.0}},
            "Guelmim-Oued Noun":         {"length": 1.5, "side": "right",  "anchor_offset": {"lon": 1.5, "lat": -0.6}},
            "Laâyoune-Sakia El Hamra":   {"length": 2.5, "side": "right",  "anchor_offset": {"lon": 1.5, "lat": -0.9}},
            "Dakhla-Oued Ed-Dahab":      {"length": 2.5, "side": "right", "anchor_offset": {"lon": 3,  "lat": 0.5}},
        }
    },
    MAROC_SUD_COMBINE: {
        "default_length": 0.5,
        "zoom": 3.8,
        "text_size": 17,
        "evo_size": 17,
        "provinces": {
            "Tanger-Tétouan-Al Hoceima": {"length": 3.5, "side": "left", "anchor_offset": {"lon": -0.5,  "lat": 0.1}},
            "L'Oriental":                  {"length": 2, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": 0.05}},
            "Fès-Meknès":                {"length": 5, "side": "right", "anchor_offset": {"lon": 0.0,  "lat": -0.3}},
            "Rabat-Salé-Kénitra":        {"length": 2.5, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.1}},
            "Béni Mellal-Khénifra":      {"length": 7, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": -0.55}},
            "Casablanca-Settat":         {"length": 2.5, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.1}},
            "Marrakech-Safi":            {"length": 2.5, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.0}},
            "Drâa-Tafilalet":            {"length": 3.5, "side": "right", "anchor_offset": {"lon": 0.1,  "lat": -0.6}},
            "Souss-Massa":               {"length": 2, "side": "left",  "anchor_offset": {"lon": -0.1, "lat": 0.0}},
            "Régions du Sud":            {"length": 2.5, "side": "right",  "anchor_offset": {"lon": 1.5, "lat": -0.9}},
        }
    },

    "Tanger-Tétouan-Al Hoceima": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3, 
        "provinces": {
            "Tanger-Assilah": {"length": 0.40, "side": "left"},
            "M'diq-Fnideq": {"length": 0.50, "side": "right"},
            "Tétouan": {"length": 0.45, "side": "right","anchor_offset": {"lon": 0.07} },
            "Fahs-Anjra": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.05,"lat": 0.05}  },
            "Larache": {"length": 0.45, "side": "left","anchor_offset": {"lon": -0.06, "lat": 0.0}},
            "Chefchaouen": {"length": 0.45, "side": "right",
                            "anchor_offset": {"lon": -0.09, "lat": 0.15}  
                            },
            "Al Hoceima": {"length": 0.5, "side": "right","anchor_offset": {"lon": 0.07, "lat": 0.0}},
            "Ouezzane": {"length": 0.5, "side": "left", "anchor_offset": {"lon": -0.09, "lat": 0.0}}
        }
    },
     "Casablanca-Settat": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3, 
        "provinces": {
            "Casablanca": {"length": 0.5, "side": "left"},
            "Mohammedia": {"length": 0.9, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Nouaceur": {"length": 0.75, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.05}},
            "Médiouna": {"length": 1, "side": "right","anchor_offset": {"lon": 0.0, "lat": -0.03}},
            "El Jadida": {"length": 0.6, "side": "left","anchor_offset": {"lon": -0.08, "lat": 0.0}},
            "Sidi Bennour": {"length": 0.50, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.12}},
            "Settat": {"length": 0.50, "side": "right","anchor_offset": {"lon": 0.5, "lat": 0.0}},
            "Berrechid": {"length": 0.9, "side": "left","anchor_offset": {"lon": -0.03, "lat": 0.06}},
            "Benslimane": {"length": 0.50, "side": "left","anchor_offset": {"lon": -0.08, "lat": 0.05}}
        }
    },

    "Rabat-Salé-Kénitra": {
    "default_length": 0.50,
    "legend_voffset_px": 200,      # plus petit = plus près de la carte
    "legend_lon_offset": 0.3,   # + vers la droite, - vers la gauche (en degrés)
    "provinces": {
        "Rabat": {
            "length": 0.50, "side": "left",
            "anchor_offset": {"lon": 0.0, "lat": -0.05}   
        },
        "Salé": {
            "length": 0.40, "side": "left",
            "anchor_offset": {"lon": 0.05, "lat": 0.10}  
        },
        "Skhirate-Témara": {"length": 0.60, "side": "left","anchor_offset": {"lon": 0.1, "lat": -0.2}},
        "Kénitra": {"length": 0.5, "side": "left"},
        "Sidi Slimane": {"length": 0.90, "side": "right","anchor_offset": {"lon": 0.0, "lat": -0.08}},
        "Sidi Kacem": {"length": 0.60, "side": "right","anchor_offset": {"lon": 0.2, "lat": 0.05}},
        "Khémisset": {"length": 0.45, "side": "right","anchor_offset": {"lon": 0.35, "lat": 0.0}}
    }
},
    "Béni Mellal-Khénifra": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,
        "provinces": {
            "Khouribga": {"length": 0.65, "side": "left","anchor_offset": {"lon": -0.2, "lat": 0.0}},
            "Fquih Ben Saleh": {"length": 0.65, "side": "left","anchor_offset": {"lon": -0.1, "lat": 0.0}},
            "Béni Mellal": {"length": 0.50, "side": "right","anchor_offset": {"lon": 0.5, "lat": -0.1}},
            "Azilal": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.06, "lat": 0.0}},
            "Khénifra": {"length": 0.6, "side": "right","anchor_offset": {"lon": 0.2, "lat": 0.0}},
        }
    },

    "Fès-Meknès": {
        "default_length": 0.45,
        "legend_voffset_px": 300,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "provinces": {
            "Taza": {"length": 0.5, "side": "right","anchor_offset": {"lon": 0.2, "lat": 0.0}},
            "Sefrou": {"length": 1.2, "side": "right","anchor_offset": {"lon": 0.4, "lat": 0.0}},
            "Boulemane": {"length": 0.50, "side": "right","anchor_offset": {"lon": 0.8, "lat": 0.0}},
            "Ifrane": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.03}},
            "El Hajeb": {"length": 0.6, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.03}},
            "Taounate": {"length": 0.70, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.4}},
            "Fès": {"length": 1.02, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.04}},
            "Moulay Yacoub": {"length": 0.9, "side": "left","anchor_offset": {"lon": -0.08, "lat": 0.06}},
            "Meknès": {"length": 0.6, "side": "left","anchor_offset": {"lon": -0.4, "lat": 0.05}}
        }
    },
      "L'Oriental": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 5.4,
        "text_size": 18,
        "evo_size": 17,
        "provinces": {
            "Figuig": {"length": 1.5, "side": "left","anchor_offset": {"lon": -0.8, "lat": 0.4}},
            "Guercif": {"length": 0.8, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Taourirt": {"length": 1.5, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Berkane": {"length": 0.7, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Driouch": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Oujda-Angad": {"length": 0.70, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Jerada": {"length": 0.5, "side": "right","anchor_offset": {"lon": 0.05, "lat": -0.6}},
            "Nador": {"length": 0.9, "side": "right","anchor_offset": {"lon": -0.03, "lat": 0.0}},
        }
    },
    "Marrakech-Safi": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "text_size": 18,
        "evo_size": 17,
        
        "provinces": {
            "Al Haouz": {"length": 0.9, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Youssoufia": {"length": 1.2, "side": "left","anchor_offset": {"lon": -0.08, "lat": 0.0}},
            "El Kelâa des Sraghna": {"length": 0.6, "side": "right","anchor_offset": {"lon": 0.05, "lat": 0.0}},
            "Chichaoua": {"length": 1.5, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.06}},
            "Marrakech": {"length": 1.2, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Rehamna": {"length": 0.70, "side": "right","anchor_offset": {"lon": 0.1, "lat": 0.0}},
            "Safi": {"length": 0.5, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Essaouira": {"length": 0.5, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.1}},
            
        }
    },
    "Drâa-Tafilalet": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 5,
        "text_size": 20,
        "evo_size": 20,
        "provinces": {
            "Midelt": {"length": 0.5, "side": "right","anchor_offset": {"lon": 0.9, "lat": 0.1}},
            "Tinghir": {"length": 1.2, "side": "left","anchor_offset": {"lon": -0.4, "lat": 0.1}},
            "Zagora": {"length": 0.9, "side": "left","anchor_offset": {"lon": -0.05, "lat": 0.0}},
            "Errachidia": {"length": 1, "side": "right","anchor_offset": {"lon": 0.0, "lat": -0.0}},
            "Ouarzazate": {"length": 1, "side": "left","anchor_offset": {"lon": -0.09, "lat": 0.0}},
            
        }
    },

    "Souss-Massa": {
        "default_length": 0.45,
        "legend_voffset_px": 300,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 4.5,
        "text_size": 17,
        "evo_size": 17,
        "provinces": {
            "Chtouka-Aït Baha": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.09}},
            "Inezgane-Aït Melloul": {"length": 0.5, "side": "left","anchor_offset": {"lon": 0.0, "lat": -0.04}},
            "Tiznit": {"length": 0.7, "side": "left","anchor_offset": {"lon": -0.1, "lat": -0.03}},
            "Agadir-Ida-Outanane": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.1}},
            "Taroudant": {"length": 0.7, "side": "right","anchor_offset": {"lon": 0.4, "lat": 0.1}},
            "Tata": {"length": 0.8, "side": "right","anchor_offset": {"lon": -0.2, "lat": -0.2}},

        }
    },
    "Laâyoune-Sakia El Hamra": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 4.5,
        "text_size": 19,
        "evo_size": 19,
        "provinces": {
            "Boujdour": {"length": 0.6, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Tarfaya": {"length": 0.65, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Es-Semara": {"length": 1.5, "side": "right","anchor_offset": {"lon": 0.0, "lat": 0.8}},
            "Laâyoune": {"length": 0.6, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
        }
    },
    "Dakhla-Oued Ed-Dahab": {
        "default_length": 0.45,
        "legend_voffset_px": 200,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 5.5,
        "text_size": 20,
        "evo_size": 20,
        "provinces": {
            "Oued Ed-Dahab": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.9, "lat": 1.6}},
            "Aousserd": {"length": 0.7, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.5}},

        }
    },
    "Guelmim-Oued Noun": {
        "default_length": 0.45,
        "legend_voffset_px": 100,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 7,
        "provinces": {
            "Guelmim": {"length": 0.7, "side": "left","anchor_offset": {"lon": -0.05, "lat": 0.0}},
            "Assa-Zag": {"length": 0.7, "side": "right","anchor_offset": {"lon": 0.7, "lat": 0.0}},
            "Tan-Tan": {"length": 0.6, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Sidi Ifni": {"length": 0.6, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
        }
    },
    "Régions du Sud": {
        "default_length": 0.45,
        "legend_voffset_px": 100,      # plus petit = plus près de la carte
        "legend_lon_offset": 0.3,

        "zoom": 2,
        "text_size": 20,
        "evo_size": 20,
        "provinces": {
            "Guelmim": {"length": 1.5, "side": "right","anchor_offset": {"lon": 0.7, "lat": 0.0}},
            "Assa-Zag": {"length": 1.2, "side": "right","anchor_offset": {"lon": 0.7, "lat": 0.0}},
            "Tan-Tan": {"length": 1.1, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Sidi Ifni": {"length": 1.2, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Oued Ed-Dahab": {"length": 1.2, "side": "left","anchor_offset": {"lon": 1.1, "lat": 2.19}},
            "Aousserd": {"length": 1.2, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.2}},
            "Boujdour": {"length": 1, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Tarfaya": {"length": 1.2, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
            "Es-Semara": {"length": 1.2, "side": "right","anchor_offset": {"lon": 1.9, "lat": 0.2}},
            "Laâyoune": {"length": 1.2, "side": "left","anchor_offset": {"lon": 0.0, "lat": 0.0}},
        }
    },
}

# ================= APP =================
app = dash.Dash(__name__,
    assets_folder=os.path.join(os.path.dirname(__file__), "assets"),
    suppress_callback_exceptions=True,
    external_stylesheets=[
        "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@2.47.0/tabler-icons.min.css"
    ])
app.title = "Carte interactive des régions du Maroc"

server = app.server
server.secret_key = "omtpme_secret_key_2025_changez_moi"
#stored_values = {region: {} for region in regions}


# ================= UTILS =================
def format_number_adaptive(value):
    """Arrondit une valeur à 1 décimale. Mais si la valeur réelle est déjà
    inférieure à 0,1 (donc son premier chiffre significatif n'est pas dans la
    décimale), on augmente la précision jusqu'à faire apparaître ce chiffre
    (ex: 0.06 → '0,06' au lieu de '0,1', 0.03 → '0,03' au lieu de '0')."""
    if value == 0:
        return "0"

    if abs(value) < 0.1:
        decimals = 2
        rounded = round(value, decimals)
        while rounded == 0 and decimals < 10:
            decimals += 1
            rounded = round(value, decimals)
    else:
        decimals = 1
        rounded = round(value, decimals)

    if rounded == int(rounded):
        return str(int(rounded))

    text = f"{rounded:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def province_center(feature):
    geometry = feature["geometry"]

    if geometry["type"] == "Polygon":
        coords = geometry["coordinates"][0]
    else:
        coords = geometry["coordinates"][0][0]

    lon = sum(pt[0] for pt in coords) / len(coords)
    lat = sum(pt[1] for pt in coords) / len(coords)

    return lon, lat

def parse_excel(contents):
    content_type, content_string = contents.split(",")
    decoded = base64.b64decode(content_string)
    df = pd.read_excel(io.BytesIO(decoded))
    df.columns = [c.lower().strip() for c in df.columns]

    # Accepter avec ou sans colonne province
    required_with = {"region", "province", "part", "evolution"}
    required_without = {"region", "part", "evolution"}

    if required_with.issubset(df.columns):
        return df, "province"
    elif required_without.issubset(df.columns):
        return df, "region"   # ← clé = region pour Maroc
    else:
        raise ValueError("Le fichier doit contenir : region, part, evolution (+ province optionnel)")

def geo_to_paper(lon, lat, lon_min, lon_max, lat_min, lat_max):
    """Convertit coordonnées géo → coordonnées paper (0-1) pour add_layout_image"""
    x = (lon - lon_min) / (lon_max - lon_min) if lon_max != lon_min else 0.5
    y = (lat - lat_min) / (lat_max - lat_min) if lat_max != lat_min else 0.5
    return x, y

# ===== LAYOUT LOGIN =====
login_layout = html.Div([
    html.Div([
        html.Div([
            # Logo
            html.Div([
                html.Img(src="/assets/Logo.png", style={"height": "55px", "marginBottom": "16px"})
            ], style={"textAlign": "center"}),

            html.H2("Connexion", style={
                "color": "#2c7fb8", "textAlign": "center",
                "fontSize": "20px", "marginBottom": "4px"
            }),
            html.P("Cartographie Régionale et Nationale - OMTPME", style={
                "color": "#aaa", "fontSize": "11px",
                "textAlign": "center", "marginBottom": "26px"
            }),

            # Email
            html.Label("Email", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="login-email", type="email", placeholder="votre@email.ma",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "12px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe", "outline": "none"
                }),

            # Mot de passe
            html.Label("Mot de passe", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="login-password", type="password", placeholder="••••••••",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "16px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe", "outline": "none"
                }),

                        dcc.Loading(
                type="circle",
                color="#2c7fb8",
                children=[
                    html.Button("Se connecter →", id="btn-login", n_clicks=0, style={
                        "width": "100%", "padding": "11px",
                        "backgroundColor": "#2c7fb8", "color": "white",
                        "border": "none", "borderRadius": "8px",
                        "fontWeight": "600", "fontSize": "13px", "cursor": "pointer"
                    }),

                    html.Div(id="login-error", style={
                        "color": "#c0392b", "fontSize": "12px",
                        "textAlign": "center", "marginTop": "10px",
                        "background": "#FFF0F0", "borderRadius": "6px",
                        "padding": "0px"
                    }),
                ]
            ),

            # Lien vers inscription
            html.Div([
                html.Span("Première connexion ? ", style={"fontSize": "12px", "color": "#aaa"}),
                html.A("Créer mon compte", href="/register", style={
                    "fontSize": "12px", "color": "#2c7fb8",
                    "fontWeight": "600", "textDecoration": "none"
                })
            ], style={"textAlign": "center", "marginTop": "16px"}),
                html.Div([
                html.A("Mot de passe oublié ?", href="/reset-password", style={
                    "fontSize": "12px", "color": "#2c7fb8",
                    "fontWeight": "600", "textDecoration": "none"
                })
            ], style={"textAlign": "center", "marginTop": "8px"}),
                   

            #html.P("Réalisé par Maryem El Mansouri — © 2025", style={
            #    "textAlign": "center", "fontSize": "10px",
            #    "color": "#ccc", "marginTop": "20px"
            #})

        ], style={
            "background": "white", "padding": "38px 34px",
            "borderRadius": "16px", "width": "340px",
            "border": "0.5px solid #dce8f5"
        }, className="omt-auth-card")
    ], style={
        "display": "flex", "alignItems": "center",
        "justifyContent": "center", "minHeight": "100vh",
        "background": """
            radial-gradient(ellipse at 20% 50%, rgba(44,127,184,0.15) 0%, transparent 50%),
            radial-gradient(ellipse at 80% 20%, rgba(39,174,96,0.10) 0%, transparent 50%),
            radial-gradient(ellipse at 60% 80%, rgba(44,127,184,0.10) 0%, transparent 50%),
            url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600"><rect fill="%23EDF6F7"/><path d="M150,300 Q200,200 280,220 Q350,240 380,180 Q420,120 500,150 Q560,170 580,130 Q620,80 680,100" stroke="%232c7fb8" stroke-width="2" fill="none" opacity="0.15"/><path d="M100,350 Q180,320 220,280 Q270,240 320,260 Q370,280 420,240 Q470,200 540,220 Q600,240 650,200 Q700,160 750,180" stroke="%2327ae60" stroke-width="1.5" fill="none" opacity="0.12"/><circle cx="200" cy="250" r="80" fill="%232c7fb8" opacity="0.04"/><circle cx="600" cy="180" r="60" fill="%232c7fb8" opacity="0.05"/><circle cx="400" cy="400" r="100" fill="%2327ae60" opacity="0.04"/><path d="M50,400 L100,380 L150,390 L200,370 L250,380 L300,360 L350,370 L400,350 L450,360 L500,340 L550,350 L600,330 L650,340 L700,320 L750,330 L750,420 L50,420 Z" fill="%232c7fb8" opacity="0.06"/><path d="M50,430 L100,415 L150,425 L200,410 L250,420 L300,405 L350,415 L400,400 L450,408 L500,395 L550,405 L600,390 L650,400 L700,385 L750,395 L750,480 L50,480 Z" fill="%232c7fb8" opacity="0.04"/></svg>')
        """,
                "backgroundSize": "cover",
        "backgroundPosition": "center",
        "position": "relative"
    }),

    html.Button("Continuer en tant qu'invité →", id="btn-guest", n_clicks=0, style={
        "position": "fixed",
        "top": "30px",
        "right": "30px",
        "padding": "11px 20px",
        "backgroundColor": "white",
        "color": "#2c7fb8",
        "border": "1.5px solid #2c7fb8",
        "borderRadius": "8px",
        "fontWeight": "600",
        "fontSize": "13px",
        "cursor": "pointer",
        "boxShadow": "0px 3px 10px rgba(0,0,0,0.08)",
        "zIndex": "999"
    })
])

# ===== LAYOUT INSCRIPTION =====

# ===== LAYOUT INSCRIPTION =====
register_layout = html.Div([
    html.Div([
        html.Div([
            html.Div([
                html.Img(src="/assets/Logo.png", style={"height": "55px", "marginBottom": "16px"})
            ], style={"textAlign": "center"}),

            html.H2("Créer mon compte", style={
                "color": "#2c7fb8", "textAlign": "center",
                "fontSize": "20px", "marginBottom": "4px"
            }),
            html.P("Entrez votre email autorisé et choisissez un mot de passe", style={
                "color": "#aaa", "fontSize": "11px",
                "textAlign": "center", "marginBottom": "26px"
            }),

            html.Label("Email autorisé", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="register-email", type="email", placeholder="votre@email.ma",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "12px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

            html.Label("Choisir un mot de passe", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="register-password", type="password", placeholder="Minimum 6 caractères",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "12px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

            html.Label("Confirmer le mot de passe", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="register-password2", type="password", placeholder="Répéter le mot de passe",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "16px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

                        dcc.Loading(
                type="circle",
                color="#27ae60",
                children=[
                    html.Button("Créer mon compte", id="btn-register", n_clicks=0, style={
                        "width": "100%", "padding": "11px",
                        "backgroundColor": "#27ae60", "color": "white",
                        "border": "none", "borderRadius": "8px",
                        "fontWeight": "600", "fontSize": "13px", "cursor": "pointer"
                    }),

                    html.Div(id="register-msg", style={
                        "fontSize": "12px", "textAlign": "center",
                        "marginTop": "10px", "borderRadius": "6px", "padding": "0px"
                    }),
                ]
            ),

            html.Div([
                html.Span("Déjà un compte ? ", style={"fontSize": "12px", "color": "#aaa"}),
                html.A("Se connecter", href="/", style={
                    "fontSize": "12px", "color": "#2c7fb8",
                    "fontWeight": "600", "textDecoration": "none"
                })
            ], style={"textAlign": "center", "marginTop": "16px"}),

        ], style={
            "background": "white", "padding": "38px 34px",
            "borderRadius": "16px", "width": "340px",
            "border": "0.5px solid #dce8f5"
        }, className="omt-auth-card")
    ], style={
        "display": "flex", "alignItems": "center",
        "justifyContent": "center", "minHeight": "100vh",
        "background": """
            radial-gradient(ellipse at 20% 50%, rgba(44,127,184,0.15) 0%, transparent 50%),
            radial-gradient(ellipse at 80% 20%, rgba(39,174,96,0.10) 0%, transparent 50%),
            radial-gradient(ellipse at 60% 80%, rgba(44,127,184,0.10) 0%, transparent 50%),
            url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600"><rect fill="%23EDF6F7"/><path d="M150,300 Q200,200 280,220 Q350,240 380,180 Q420,120 500,150 Q560,170 580,130 Q620,80 680,100" stroke="%232c7fb8" stroke-width="2" fill="none" opacity="0.15"/><path d="M100,350 Q180,320 220,280 Q270,240 320,260 Q370,280 420,240 Q470,200 540,220 Q600,240 650,200 Q700,160 750,180" stroke="%2327ae60" stroke-width="1.5" fill="none" opacity="0.12"/><circle cx="200" cy="250" r="80" fill="%232c7fb8" opacity="0.04"/><circle cx="600" cy="180" r="60" fill="%232c7fb8" opacity="0.05"/><circle cx="400" cy="400" r="100" fill="%2327ae60" opacity="0.04"/><path d="M50,400 L100,380 L150,390 L200,370 L250,380 L300,360 L350,370 L400,350 L450,360 L500,340 L550,350 L600,330 L650,340 L700,320 L750,330 L750,420 L50,420 Z" fill="%232c7fb8" opacity="0.06"/><path d="M50,430 L100,415 L150,425 L200,410 L250,420 L300,405 L350,415 L400,400 L450,408 L500,395 L550,405 L600,390 L650,400 L700,385 L750,395 L750,480 L50,480 Z" fill="%232c7fb8" opacity="0.04"/></svg>')
        """,
        "backgroundSize": "cover",
        "backgroundPosition": "center",
        "position": "relative"
    })
])
# ===== LAYOUT RÉINITIALISATION MOT DE PASSE =====
reset_layout = html.Div([
    html.Div([
        html.Div([
            html.Div([
                html.Img(src="/assets/Logo.png", style={"height": "55px", "marginBottom": "16px"})
            ], style={"textAlign": "center"}),

            html.H2("Réinitialiser le mot de passe", style={
                "color": "#2c7fb8", "textAlign": "center",
                "fontSize": "20px", "marginBottom": "4px"
            }),
            html.P("Entrez votre email autorisé et votre nouveau mot de passe", style={
                "color": "#aaa", "fontSize": "11px",
                "textAlign": "center", "marginBottom": "26px"
            }),

            html.Label("Email autorisé", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="reset-email", type="email", placeholder="votre@email.ma",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "12px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

            html.Label("Nouveau mot de passe", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="reset-password-new", type="password", placeholder="Minimum 6 caractères",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "12px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

            html.Label("Confirmer le nouveau mot de passe", style={
                "fontSize": "10px", "fontWeight": "600",
                "color": "#999", "textTransform": "uppercase",
                "letterSpacing": "0.07em", "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(id="reset-password-confirm", type="password", placeholder="Répéter le mot de passe",
                style={
                    "width": "100%", "padding": "10px 12px",
                    "marginBottom": "16px", "border": "1px solid #dce8f5",
                    "borderRadius": "8px", "fontSize": "13px",
                    "background": "#f8fbfe"
                }),

                        dcc.Loading(
                type="circle",
                color="#2c7fb8",
                children=[
                    html.Button("Réinitialiser le mot de passe", id="btn-reset", n_clicks=0, style={
                        "width": "100%", "padding": "11px",
                        "backgroundColor": "#2c7fb8", "color": "white",
                        "border": "none", "borderRadius": "8px",
                        "fontWeight": "600", "fontSize": "13px", "cursor": "pointer"
                    }),

                    html.Div(id="reset-msg", style={
                        "fontSize": "12px", "textAlign": "center",
                        "marginTop": "10px", "borderRadius": "6px", "padding": "0px"
                    }),
                ]
            ),

            html.Div([
                html.Span("Retour à la ", style={"fontSize": "12px", "color": "#aaa"}),
                html.A("connexion", href="/", style={
                    "fontSize": "12px", "color": "#2c7fb8",
                    "fontWeight": "600", "textDecoration": "none"
                })
            ], style={"textAlign": "center", "marginTop": "16px"}),

        ], style={
            "background": "white", "padding": "38px 34px",
            "borderRadius": "16px", "width": "340px",
            "border": "0.5px solid #dce8f5"
        }, className="omt-auth-card")
    ], style={
        "display": "flex", "alignItems": "center",
        "justifyContent": "center", "minHeight": "100vh",
        "background": """
            radial-gradient(ellipse at 20% 50%, rgba(44,127,184,0.15) 0%, transparent 50%),
            radial-gradient(ellipse at 60% 80%, rgba(44,127,184,0.10) 0%, transparent 50%),
            url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600"><rect fill="%23EDF6F7"/></svg>')
        """,
        "backgroundSize": "cover",
        "backgroundPosition": "center",
        "position": "relative"
    })
])
# ================= LAYOUT =================
main_layout = html.Div([
    # ===== SESSION STORE =====
    dcc.Store(id="stored-values", storage_type="session", data={}),
    dcc.Store(id="excel-contents-store", storage_type="session", data=None),
    dcc.Store(id="toast-trigger", data=None),

    dcc.ConfirmDialog(
        id="confirm-clear",
        message="Es-tu sûr de vouloir effacer toutes les données de cette région ? Cette action est irréversible.",
    ),

    html.Div(id="toast-container", style={
        "position": "fixed", "top": "20px", "right": "20px", "zIndex": "9999",
        "display": "flex", "flexDirection": "column", "gap": "8px"
    }),
    dcc.Interval(id="toast-interval", interval=3000, n_intervals=0, disabled=True),

    # ===== HEADER =====
    html.Div([

    html.Div([

        # ===== LOGO =====
        html.Img(
            src="/assets/Logo.png",
            style={
                "height": "38px",
                "marginRight": "14px"
            }
        ),

        # ===== TITRES =====
        html.Div([
            html.H2(
                "Cartographie Régionale et Nationale",
                className="omt-header-title"
            ),
            html.P(
                "Cartes interactives à l'échelle nationale et régionale",
                className="omt-header-sub"
            )
        ])

    ], style={
        "display": "flex",
        "alignItems": "center"
    }),
        html.Div([
            html.Div([
                html.Div("12", className="omt-stat-value"),
                html.Div("Régions", className="omt-stat-label")
            ], className="omt-stat-pill"),
            html.Div([
                html.Div("75", className="omt-stat-value"),
                html.Div("Provinces", className="omt-stat-label")
            ], className="omt-stat-pill"),
        ], style={"display": "flex", "gap": "10px", "marginLeft": "auto", "alignItems": "center"})

], className="omt-header", style={
    "display": "flex",
    "alignItems": "center",
    "justifyContent": "space-between"
}),


    # ===== MAIN CONTAINER =====
    html.Div([

        # ===== LEFT PANEL =====
        html.Div([

            html.Div([

            html.Div([
                html.I(className="ti ti-filter", style={"marginRight": "6px", "color": "#2C7FB8"}),
                "Région cible"
            ], className="omt-card-title"),

            dcc.RadioItems(
                id="analysis-mode",
                options=[
                    {"label": " Analyse nationale", "value": "national"},
                    {"label": " Analyse régionale", "value": "regional"},
                ],
                value="national",
                style={"fontSize": "12px", "marginBottom": "10px", "display": "flex", "gap": "16px"}
            ),

            dcc.Dropdown(
                id="filter-region",
                options=[{"label": r, "value": r} for r in NATIONAL_REGIONS],
                placeholder="Sélectionner une région",
            ),
            html.Label("Langue des noms", style={"fontSize": "12px", "marginTop": "10px"}),
            dcc.RadioItems(
                id="map-language",
                options=[
                    {"label": " Français", "value": "fr"},
                    {"label": " English", "value": "en"},
                    {"label": " العربية", "value": "ar"},
                ],
                value="fr",
                inline=True,
                style={"fontSize": "13px"},
                labelStyle={"marginRight": "12px"},
            ),

            html.Div(
                dcc.Checklist(
                    id="show-names-only",
                    options=[{"label": " Afficher les noms des régions (sans données)", "value": "names"}],
                    value=[],
                ),
                id="show-names-only-wrapper",
                className="omt-toggle", style={"marginTop": "10px"}
            ),

            html.Div(
                dcc.Checklist(
                    id="bold-labels",
                    options=[{"label": " Texte en gras", "value": "bold"}],
                    value=[],
                ),
                className="omt-toggle", style={"marginTop": "10px"}
            ),

            html.Label("Légende (optionnel)", style={
                "fontSize": "11px", "color": "#888", "marginTop": "12px",
                "marginBottom": "5px", "display": "block"
            }),
            dcc.Input(
                id="legend-text",
                type="text",
                placeholder="Ex : Evolution annuelle des EPMA entre 2024 et 2025",
                style={"width": "100%"}
            ),
            ], className="omt-card omt-card-blue"),

            html.Div([

            html.Div([
                html.I(className="ti ti-edit", style={"marginRight": "6px", "color": "#2C7FB8"}),
                "Données manuelles"
            ], className="omt-card-title"),

            dcc.Dropdown(
                id="dropdown-province",
                placeholder="Province / Région",
                style={"marginBottom": "10px"}
            ),

            dcc.Input(
                id="input-value",
                type="number",
                placeholder="Part %",
                style={"width": "100%", "marginBottom": "10px"}
            ),
            html.Div(
                dcc.Checklist(
                    id="show-percent",
                    options=[{"label": " Afficher le signe %", "value": "percent"}],
                    value=["percent"],
                ),
                className="omt-toggle", style={"marginBottom": "10px"}
            ),


            dcc.Input(
                id="input-evolution",
                type="number",
                placeholder="Evolution %",
                style={"width": "100%", "marginBottom": "10px"}
            ),
            html.Div(
                dcc.Checklist(
                    id="invert-colors",
                    options=[{"label": " Mode dissolutions", "value": "invert"}],
                    value=[],
                ),
                className="omt-toggle"
            ),
            ], className="omt-card omt-card-blue"),

            html.Button(
                "Mettre à jour la carte",
                id="btn-update",
                n_clicks=0,
                className="omt-btn omt-btn-primary",
                style={"width": "100%", "padding": "11px"}
            ),
            html.Button(
                "Effacer la carte",
                id="btn-clear",
                n_clicks=0,
                className="omt-btn omt-btn-danger",
                style={"width": "100%", "padding": "11px", "marginTop": "8px"}
            ),
            dcc.Download(id="download-template"),

            html.Button(
                "Télécharger le modèle Excel",
                id="btn-download-template",
                n_clicks=0,
                className="omt-btn omt-btn-success",
                style={"width": "100%", "padding": "11px", "marginTop": "8px"}
            ),
            
            html.Div([

            html.Div([
                html.I(className="ti ti-upload", style={"marginRight": "6px", "color": "#C1783F"}),
                "Import de masse"
            ], className="omt-card-title"),

            dcc.Upload(
                id="upload-excel",
                children=html.Div(["Glissez un fichier Excel"]),
                className="omt-upload",
                style={
                    "width": "100%",
                    "height": "70px",
                    "lineHeight": "70px",
                    "textAlign": "center",
                },
                multiple=False
            ),

            html.Div(
                id="upload-message",
                style={
                    "marginTop": "10px",
                    "color": "green",
                    "fontSize": "14px"
                }
            ),
            ], className="omt-card omt-card-clay", style={"marginTop": "14px"}),

            html.Div([

            html.Div([
                html.I(className="ti ti-palette", style={"marginRight": "6px", "color": "#1F7A4D"}),
                "Configuration des couleurs"
            ], className="omt-card-title"),
            
            # Mode de coloration
            dcc.RadioItems(
                id="color-mode",
                options=[
                    {"label": " Par classe (intervalles)", "value": "class"},
                    {"label": " Par province / région ", "value": "province"},
                    {"label": " Couleur unique", "value": "single"},
                ],
                value="single",
                style={"fontSize": "12px", "marginBottom": "10px"}
            ),
            
            # Config par classe
            html.Div(id="color-class-config", children=[
                html.P("Définir les intervalles :", style={"fontSize": "11px", "color": "#888", "marginBottom": "5px"}),
                html.Div([
                    dcc.Input(id="class1-min", type="number", placeholder="Min", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class1-max", type="number", placeholder="Max", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class1-color", type="text", placeholder="#couleur", value="#a9d6e5", style={"width": "80px", "fontSize": "11px"}),
                    html.Span("Classe 1", style={"fontSize": "11px", "color": "#555"})
                ], style={"display": "flex", "gap": "4px", "marginBottom": "4px", "alignItems": "center"}),
                html.Div([
                    dcc.Input(id="class2-min", type="number", placeholder="Min", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class2-max", type="number", placeholder="Max", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class2-color", type="text", placeholder="#couleur", value="#6baed6", style={"width": "80px", "fontSize": "11px"}),
                    html.Span("Classe 2", style={"fontSize": "11px", "color": "#555"})
                ], style={"display": "flex", "gap": "4px", "marginBottom": "4px", "alignItems": "center"}),
                                html.Div([
                    dcc.Input(id="class3-min", type="number", placeholder="Min", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class3-max", type="number", placeholder="Max", style={"width": "60px", "fontSize": "11px"}),
                    dcc.Input(id="class3-color", type="text", placeholder="#couleur", value="#2171b5", style={"width": "80px", "fontSize": "11px"}),
                    html.Span("Classe 3", style={"fontSize": "11px", "color": "#555"})
                ], style={"display": "flex", "gap": "4px", "marginBottom": "4px", "alignItems": "center"}),

                html.P("Libellés affichés dans la légende sur la carte (optionnel) :", style={"fontSize": "11px", "color": "#888", "marginTop": "10px", "marginBottom": "5px"}),
                dcc.Input(id="legend-class1-label", type="text", placeholder="Ex : CA supérieur à 500 000 MDH",
                    style={"width": "100%", "fontSize": "11px", "marginBottom": "4px", "padding": "5px"}),
                dcc.Input(id="legend-class2-label", type="text", placeholder="Ex : CA compris entre 50 000 et 500 000 MDH",
                    style={"width": "100%", "fontSize": "11px", "marginBottom": "4px", "padding": "5px"}),
                dcc.Input(id="legend-class3-label", type="text", placeholder="Ex : CA inférieur à 50 000 MDH",
                    style={"width": "100%", "fontSize": "11px", "padding": "5px"}),
            ], style={"display": "none"}),

            # Couleur par défaut (mode single)
            html.Div(id="color-single-config", children=[
                html.P("Couleur unique :", style={"fontSize": "11px", "color": "#888", "marginBottom": "5px"}),
                dcc.Input(id="single-color", type="text", placeholder="#2c7fb8", value="#2c7fb8",
                    style={"width": "100%", "fontSize": "12px", "padding": "6px", "borderRadius": "6px", "border": "1px solid #dce8f5"})
            ], style={"display": "block"}),

            # Config par province
            html.Div(id="color-province-config", children=[
                html.P("Couleur par province / région :", style={"fontSize": "11px", "color": "#888", "marginBottom": "5px"}),
                                html.Div([
                    dcc.Dropdown(id="color-province-select", placeholder="Province / Région ...",
                        style={"flex": "1", "fontSize": "11px", "marginBottom": "6px"}),
                    html.Div(id="color-province-preview", style={
                        "width": "30px", "height": "30px", "borderRadius": "6px",
                        "border": "1px solid #dce8f5", "backgroundColor": "#2c7fb8",
                        "flexShrink": "0"
                    }),
                    dcc.Input(id="color-province-value", type="text", value="#2c7fb8",
                        style={"display": "none"}),
                    html.Button("✓", id="btn-add-province-color", n_clicks=0,
                        className="omt-btn omt-btn-primary",
                        style={"padding": "6px 10px", "marginLeft": "4px"})
                ], style={"display": "flex", "gap": "4px", "alignItems": "center", "flexWrap": "wrap"}),

                html.Div([
                    html.Button(
                        "",
                        id={"type": "palette-swatch", "color": hex_code},
                        title=f"{label} ({hex_code})",
                        n_clicks=0,
                        style={
                            "width": "22px", "height": "22px", "borderRadius": "4px",
                            "backgroundColor": hex_code, "border": "1.5px solid #fff",
                            "boxShadow": "0 0 0 1px #dce8f5",
                            "cursor": "pointer", "padding": "0"
                        }
                    ) for hex_code, label in COLOR_PALETTE
                ], style={"display": "flex", "gap": "5px", "flexWrap": "wrap", "marginTop": "6px"}),
                html.Div(id="province-color-tags", style={"marginTop": "6px", "display": "flex", "flexWrap": "wrap", "gap": "4px"})
            ], style={"display": "none"}),

            ], className="omt-card omt-card-green", style={"marginTop": "14px"}),

            html.Button([
                html.I(className="ti ti-logout", style={"marginRight": "6px"}),
                "Déconnexion"
            ], id="btn-logout", n_clicks=0, className="omt-btn omt-btn-logout", style={
                "padding": "8px 14px", "marginTop": "14px", "alignSelf": "flex-start"
            }),

        ], className="omt-sidebar", style={
            "width": "300px",
            "backgroundColor": "white",
            "borderRadius": "10px",
            "boxShadow": "0px 3px 10px rgba(0,0,0,0.08)"
        }),

        # ===== RIGHT PANEL (MAP) =====
        html.Div([
            dcc.Loading(
                id="loading-graph",
                type="circle",
                color="#2C7FB8",
                children=html.Div([
                    dcc.Graph(
                        id="graph-region",
                        style={"height": "100%","minHeight": "85vh"},
                        config={
                            "displayModeBar": True,
                            "toImageButtonOptions": {"format": "png", "scale": 6},
                            "scrollZoom": False,    # ← désactive zoom souris
                            "doubleClick": False, 
                        }
                    ),
                    # ===== OVERLAY HTML POUR LES ÉTIQUETTES (évite le wrap Mapbox) =====
                    html.Div(id="label-overlay-container", style={
                        "position": "absolute",
                        "top": "0",
                        "left": "0",
                        "width": "100%",
                        "height": "100%",
                        "pointerEvents": "none",
                        "overflow": "hidden"
                    })
                ], style={"position": "relative", "height": "100%", "minHeight": "85vh"})
            ),
            dcc.Store(id="label-overlay-store", data=[]),
            html.Div(id="label-overlay-dummy", style={"display": "none"})
        ], className="omt-map-panel", style={
            "flex": "1",
            "marginLeft": "20px",
            "padding": "10px",
        })

    ], style={
        "display": "flex",
        "padding": "20px",
        "backgroundColor": "#EDF6F7",
        "minHeight": "90vh"
    }),
    # ===== FOOTER =====
    html.Div([
        html.P([
            "Réalisé par ",
            html.Span("Maryem El Mansouri | DA", style={
                "fontWeight": "bold",
                "color": "#3F82AD"
            }),
            " — OMTPME © 2026"
        ], style={
            "margin": "0",
            "fontSize": "12px",
            "color": "#3F82AD"
        })
    ], className="omt-footer", style={
        "padding": "12px 25px",
        "textAlign": "center",
    })

])

app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="stored-values", storage_type="session", data={}),
    dcc.Store(id="excel-contents-store", storage_type="session", data=None),
    dcc.Store(id="province-colors-store", storage_type="session", data={}),
    html.Div(id="page-content")
])

@app.callback(
    Output("filter-region", "options"),
    Output("filter-region", "value"),
    Input("analysis-mode", "value"),
    Input("map-language", "value"),
    State("filter-region", "value"),
)
def update_region_options(mode, lang, current_region):
    lang = lang or "fr"
    names = NATIONAL_REGIONS if mode == "national" else REGIONAL_REGIONS
    opts = [{"label": translate_name(r, lang), "value": r} for r in names]
    triggered = dash.callback_context.triggered[0]["prop_id"] if dash.callback_context.triggered else ""
    if "map-language" in triggered and current_region in names:
        return opts, current_region
    return opts, None

@app.callback(
    Output("show-names-only-wrapper", "children"),
    Input("analysis-mode", "value")
)
def update_names_toggle_label(mode):
    label = "régions" if mode == "national" else "provinces"
    return dcc.Checklist(
        id="show-names-only",
        options=[{"label": f" Afficher les noms des {label} (sans données)", "value": "names"}],
        value=[],
    )

# ================= UPDATE PROVINCES =================
@app.callback(
    Output("color-class-config", "style"),
    Output("color-single-config", "style"),
    Output("color-province-config", "style"),
    Input("color-mode", "value")
)
def toggle_color_config(mode):
    if mode == "class":
        return {"display": "block"}, {"display": "none"}, {"display": "none"}
    elif mode == "single":
        return {"display": "none"}, {"display": "block"}, {"display": "none"}
    elif mode == "province":
        return {"display": "none"}, {"display": "none"}, {"display": "block"}
    return {"display": "none"}, {"display": "block"}, {"display": "none"}

@app.callback(
    Output("color-province-select", "options"),
    Input("filter-region", "value"),
    Input("map-language", "value"),
)
def update_color_province_options(region_name, lang):
    lang = lang or "fr"
    if not region_name:
        return []
    if region_name == "Maroc":
        return [{"label": translate_name(r, lang), "value": r} for r in REGIONS_LEVEL1]
    if region_name == MAROC_SUD_COMBINE:
        return [{"label": translate_name(r, lang), "value": r} for r in REGIONS_LEVEL1_COMBINE]
    if region_name in REGIONS_GROUPES:
        provinces = [f for f in geo_provinces["features"]
                     if f["properties"]["shape1"] in REGIONS_GROUPES[region_name]]
    else:
        provinces = [f for f in geo_provinces["features"]
                     if f["properties"]["shape1"] == region_name]
    return [{"label": translate_name(f["properties"]["shape2"], lang), "value": f["properties"]["shape2"]}
            for f in provinces]


@app.callback(
    Output("color-province-value", "value"),
    Output("color-province-preview", "style"),
    Input({"type": "palette-swatch", "color": dash.ALL}, "n_clicks"),
    prevent_initial_call=True
)
def pick_palette_color(n_clicks_list):
    ctx = dash.callback_context
    if not ctx.triggered or not any(n_clicks_list):
        return dash.no_update, dash.no_update
    color = ctx.triggered_id["color"]
    preview_style = {
        "width": "30px", "height": "30px", "borderRadius": "6px",
        "border": "1px solid #dce8f5", "backgroundColor": color,
        "flexShrink": "0"
    }
    return color, preview_style


@app.callback(
    Output("province-colors-store", "data"),
    Output("province-color-tags", "children"),
    Input("btn-add-province-color", "n_clicks"),
    Input("confirm-clear", "submit_n_clicks"),
    State("color-province-select", "value"),
    State("color-province-value", "value"),
    State("province-colors-store", "data"),
    State("filter-region", "value"),
    prevent_initial_call=True
)


def save_province_color(n_add, n_clear, province, color, current_colors, region_name):
    ctx = dash.callback_context
    triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""
    
    current_colors = current_colors or {}
    
    if "confirm-clear" in triggered and region_name:
        # Effacer les couleurs de la région courante
        current_colors = {k: v for k, v in current_colors.items() 
                         if k not in ([region_name] if region_name == "Maroc" else [])}
        current_colors = {}
    
    elif "btn-add-province-color" in triggered and province and color:
        current_colors[province] = color

    # Générer les tags
    tags = []
    for prov, col in current_colors.items():
        tags.append(html.Div([
            html.Div(style={
                "width": "12px", "height": "12px",
                "backgroundColor": col, "borderRadius": "3px",
                "display": "inline-block", "marginRight": "4px"
            }),
            html.Span(prov[:12] + "..." if len(prov) > 12 else prov,
                     style={"fontSize": "10px"}),
        ], style={
            "display": "inline-flex", "alignItems": "center",
            "padding": "3px 8px", "background": "#EBF4FF",
            "borderRadius": "20px", "border": "0.5px solid #b3d4f5"
        }))
    
    return current_colors, tags

@app.callback(
    Output("dropdown-province", "options"),
    Input("filter-region", "value"),
    Input("map-language", "value"),
)
def update_provinces(region_name, lang):
    lang = lang or "fr"

    if not region_name:
        return []
    
    # ← CAS MAROC : le 2ème dropdown affiche les régions
    if region_name == "Maroc":
        return [{"label": translate_name(r, lang), "value": r} for r in REGIONS_LEVEL1]

    # ← CAS MAROC AVEC SUD FUSIONNÉ : le 2ème dropdown affiche les régions, Sud groupé
    if region_name == MAROC_SUD_COMBINE:
        return [{"label": translate_name(r, lang), "value": r} for r in REGIONS_LEVEL1_COMBINE]

    if region_name in REGIONS_GROUPES:
        provinces = [
            f for f in geo_provinces["features"]
            if f["properties"]["shape1"] in REGIONS_GROUPES[region_name]
        ]
    else:
        provinces = [
            f for f in geo_provinces["features"]
            if f["properties"]["shape1"] == region_name
        ]

    return [{"label": translate_name(f["properties"]["shape2"], lang), "value": f["properties"]["shape2"]}
            for f in provinces]

@app.callback(
    Output("download-template", "data"),
    Input("btn-download-template", "n_clicks"),
    State("filter-region", "value"),
    prevent_initial_call=True
)
def download_template(n_clicks, region_name):
    if not region_name or not n_clicks:
        return dash.no_update

    # ===== CAS MAROC : 3 colonnes avec les régions =====
    if region_name == "Maroc":
        df_template = pd.DataFrame({
            "region":    REGIONS_LEVEL1,
            "part":      [""] * len(REGIONS_LEVEL1),
            "evolution": [""] * len(REGIONS_LEVEL1)
        })
    elif region_name == MAROC_SUD_COMBINE:
        df_template = pd.DataFrame({
            "region":    REGIONS_LEVEL1_COMBINE,
            "part":      [""] * len(REGIONS_LEVEL1_COMBINE),
            "evolution": [""] * len(REGIONS_LEVEL1_COMBINE)
        })
    elif region_name in REGIONS_GROUPES:
        provinces = [
            f["properties"]["shape2"]
            for f in geo_provinces["features"]
            if f["properties"]["shape1"] in REGIONS_GROUPES[region_name]
        ]
        df_template = pd.DataFrame({
            "region":    [region_name] * len(provinces),
            "province":  provinces,
            "part":      [""] * len(provinces),
            "evolution": [""] * len(provinces)
        })
    else:
        provinces = [
            f["properties"]["shape2"]
            for f in geo_provinces["features"]
            if f["properties"]["shape1"] == region_name
        ]
        df_template = pd.DataFrame({
            "region":    [region_name] * len(provinces),
            "province":  provinces,
            "part":      [""] * len(provinces),
            "evolution": [""] * len(provinces)
        })

    # Exporter en Excel en mémoire
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_template.to_excel(writer, index=False, sheet_name="Template")

        # Mise en forme basique
        ws = writer.sheets["Template"]
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col) + 4
            ws.column_dimensions[col[0].column_letter].width = max_len

    output.seek(0)
    b64 = base64.b64encode(output.read()).decode()

    filename = f"template_{region_name.replace(' ', '_')}.xlsx"

    return dict(
        content=b64,
        filename=filename,
        base64=True
    )
# ================= HANDLE EXCEL UPLOAD =================
@app.callback(
    Output("excel-contents-store", "data"),
    Input("upload-excel", "contents"),
    prevent_initial_call=True
)
def store_excel(contents):
    return contents


@app.callback(
    Output("confirm-clear", "displayed"),
    Input("btn-clear", "n_clicks"),
    prevent_initial_call=True
)
def show_confirm_clear(n_clicks):
    return True


@app.callback(
    Output("graph-region", "figure"),
    Output("stored-values", "data"),
    Output("upload-message", "children"),
    Output("toast-trigger", "data"),
    Output("label-overlay-store", "data"),
    Input("btn-update", "n_clicks"),
    Input("confirm-clear", "submit_n_clicks"),
    Input("upload-excel", "contents"),
    State("excel-contents-store", "data"),
    State("stored-values", "data"),
    State("filter-region", "value"),
    State("show-names-only", "value"),
    State("dropdown-province", "value"),
    State("input-value", "value"),
    State("input-evolution", "value"),
    State("invert-colors", "value"),
    State("show-percent", "value"),
    State("color-mode", "value"),
    State("single-color", "value"),
    State("class1-min", "value"), State("class1-max", "value"), State("class1-color", "value"),
    State("class2-min", "value"), State("class2-max", "value"), State("class2-color", "value"),
    State("class3-min", "value"), State("class3-max", "value"), State("class3-color", "value"),
    State("province-colors-store", "data"),
    State("bold-labels", "value"),
    State("legend-text", "value"),
    State("legend-class1-label", "value"),
    State("legend-class2-label", "value"),
    State("legend-class3-label", "value"),
    Input("map-language", "value"),
)
def update_figure(n_clicks, n_clear, excel_trigger, excel_contents, stored_values, region_name,
                  show_names_only,
                  selected_province, val, evo, invert_colors, show_percent, color_mode, single_color,
                  c1min, c1max, c1color,
                  c2min, c2max, c2color,
                  c3min, c3max, c3color,
                province_colors, bold_labels, legend_text,
                class1_label, class2_label, class3_label, lang):
    lang = lang or "fr"
    upload_msg = dash.no_update
    toast_data = dash.no_update
    label_overlay_data = []

    # Initialiser si vide
    if not stored_values:
        stored_values = {region: {} for region in regions}

    for region in regions:
        if region not in stored_values:
            stored_values[region] = {}

    # ===== Detect which button triggered =====
    ctx = dash.callback_context
    triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""

    if "confirm-clear" in triggered and region_name:
        stored_values[region_name] = {}
        toast_data = {"text": "🗑️ Données effacées pour cette région.", "type": "success"}

    if "btn-update" in triggered:
        toast_data = {"text": "✅ Carte mise à jour.", "type": "success"}

    # ===== Remplissage depuis Excel =====
    if "upload-excel" in triggered and excel_trigger:
        try:
            df, key_col = parse_excel(excel_trigger)
            for _, row in df.iterrows():
                r = str(row["region"]).strip()

                part_val = None if pd.isna(row["part"]) else row["part"]
                evo_val = None if pd.isna(row["evolution"]) else row["evolution"]

                if key_col == "province":
                    p = str(row["province"]).strip()
                    if r in stored_values:
                        stored_values[r][p] = {
                            "part": part_val,
                            "evolution": evo_val
                        }
                else:
                    target_region = region_name if region_name in ("Maroc", MAROC_SUD_COMBINE) else "Maroc"
                    if target_region not in stored_values:
                        stored_values[target_region] = {}
                    stored_values[target_region][r] = {
                        "part": part_val,
                        "evolution": evo_val
                    }
            upload_msg = f"✅ {len(df)} ligne(s) importée(s) avec succès."
            toast_data = {"text": upload_msg, "type": "success"}
        except Exception as e:
            print(f"Erreur: {e}")
            upload_msg = f"❌ Erreur d'import : {e}"
            toast_data = {"text": "❌ Échec de l'import Excel.", "type": "error"}

    if not region_name:

        # ===== Carte complète Maroc =====
        fig = go.Figure()

        fig.add_trace(go.Choroplethmapbox(
            geojson=geo_provinces,
            locations=[f["properties"]["shape2"] for f in geo_provinces["features"]],
            z=[1]*len(geo_provinces["features"]),
            featureidkey="properties.shape2",
            colorscale=[[0, "#E6EEF5"], [1, "#E6EEF5"]],
            showscale=False,
            marker_line_color="white"
        ))

        fig.add_annotation(
            text="""
    <b>Plateforme des cartes</b><br><br>
    Cette application permet de visualiser les parts et les évolutions(%) des indicateurs à l’échelle régionale et national.<br><br>

    <b>Étapes d’utilisation :</b><br>
    1️⃣ Sélectionner une région cible<br>
    2️⃣ Ajouter les données manuellement<br>
    ou<br>
    3️⃣ Importer un fichier Excel <br>
    4️⃣ Cliquer sur "Mettre à jour la carte"
            """,
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            align="center",
            font=dict(size=16, color="#16232B", family="Manrope, sans-serif"),
            bgcolor="rgba(255,255,255,0.94)",
            bordercolor="#E1E8E7",
            borderwidth=1,
            borderpad=18,
        )

        centers = [province_center(f) for f in geo_provinces["features"]]

        fig.update_layout(
            mapbox=dict(
                style="white-bg",
                zoom=4.8,
                center={
                    "lat": sum(c[1] for c in centers)/len(centers),
                    "lon": sum(c[0] for c in centers)/len(centers)
                }
            ),
            margin=dict(r=0, t=0, l=0, b=0),
            height=950,
            uirevision="Maroc",
        )

        return fig, stored_values, dash.no_update, dash.no_update, []

    # ===== Ajout manuel =====
    if "map-language" not in triggered and selected_province and (val is not None or evo is not None):
        existing = stored_values[region_name].get(selected_province, {})
        stored_values[region_name][selected_province] = {
            "part": val if val is not None else existing.get("part"),
            "evolution": evo if evo is not None else existing.get("evolution")
        }

    # ===== Provinces région ou Régions Maroc =====
    if region_name == "Maroc":
        features = geo_regions["features"]
        geojson_data = geo_regions
        featureidkey = "properties.shape1"
        name_key = "shape1"
    elif region_name == MAROC_SUD_COMBINE:
        features = geo_regions_sud_combine["features"]
        geojson_data = geo_regions_sud_combine
        featureidkey = "properties.shape1"
        name_key = "shape1"
    elif region_name in REGIONS_GROUPES:
        features = [f for f in geo_provinces["features"]
                    if f["properties"]["shape1"] in REGIONS_GROUPES[region_name]]
        geojson_data = {"type": "FeatureCollection", "features": features}
        featureidkey = "properties.shape2"
        name_key = "shape2"
    else:
        features = [f for f in geo_provinces["features"]
                    if f["properties"]["shape1"] == region_name]
        geojson_data = {"type": "FeatureCollection", "features": features}
        featureidkey = "properties.shape2"
        name_key = "shape2"

    fig = go.Figure()

    colors = []
    for f in features:
        name = f["properties"][name_key]
        data = stored_values[region_name].get(name, {})
        part = data.get("part")
        c = get_province_color(
            part, color_mode, single_color,
            c1min, c1max, c1color,
            c2min, c2max, c2color,
            c3min, c3max, c3color,
            province_name=name, province_colors=province_colors
        )
        colors.append(c)

    for i, f in enumerate(features):
        name = f["properties"][name_key]
        fig.add_trace(go.Choroplethmapbox(
            geojson={"type": "FeatureCollection", "features": [f]},
            locations=[name],
            z=[1],
            featureidkey=f"properties.{name_key}",
            colorscale=[[0, colors[i]], [1, colors[i]]],
            showscale=False,
            marker_line_color="white",
            marker_line_width=2,
            hoverinfo="skip"
        ))

    centers = [province_center(f) for f in features]
    region_mid_lon = sum(c[0] for c in centers) / len(centers)
    lon_values = [c[0] for c in centers]
    lat_values = [c[1] for c in centers]
    auto_length = (max(lon_values) - min(lon_values)) * 0.25

    region_zoom = MAP_LABEL_CONFIG.get(region_name, {}).get("zoom", 7.5)
    text_size = MAP_LABEL_CONFIG.get(region_name, {}).get("text_size") or max(15, int(region_zoom * 2.5))
    evo_size = MAP_LABEL_CONFIG.get(region_name, {}).get("evo_size") or max(10, int(region_zoom * 2.2))
    diamond_size = max(10, int(region_zoom * 1.8))
    if region_name in ("Maroc", MAROC_SUD_COMBINE):
        lat_offset_text = 0.22
        lat_offset_evo = 0.28
    else:
        lat_offset_text = 0.04 * (7.5 / region_zoom)
        lat_offset_evo = 0.05 * (7.5 / region_zoom)

    has_up = False    # au moins une évolution >= 0
    has_down = False  # au moins une évolution < 0

    for feature in features:
        name = feature["properties"][name_key]

        region_cfg = MAP_LABEL_CONFIG.get(region_name, {})
        province_cfg = region_cfg.get("provinces", {}).get(name, {})

        lon_base, lat_base = province_center(feature)
        anchor_offset = province_cfg.get("anchor_offset", {})
        lon = lon_base + anchor_offset.get("lon", 0.0)
        lat = lat_base + anchor_offset.get("lat", 0.0)

        data = stored_values[region_name].get(name, {})
        part = data.get("part")
        evo_val_disp = data.get("evolution")

        show_names = show_names_only and "names" in show_names_only

        if part is None and evo_val_disp is None and not show_names:
            continue

        auto_side = 1 if lon >= region_mid_lon else -1

        line_length = (
            province_cfg.get("length")
            or region_cfg.get("default_length")
            or auto_length
        )

        side = -1 if province_cfg.get("side") == "left" else \
               1 if province_cfg.get("side") == "right" else auto_side

        gap = 0.0

        # Ligne légèrement raccourcie (facteur global, s'applique à toutes les régions)
        LINE_LENGTH_FACTOR = 0.8
        line_length_drawn = line_length * LINE_LENGTH_FACTOR

        line_end_lon = lon + side * (line_length_drawn - gap)
        label_lon = lon + side * line_length_drawn
        label_lat = lat

        fig.add_trace(go.Scattermapbox(
            lon=[lon, line_end_lon], lat=[label_lat, label_lat],
            mode="lines", line=dict(color="black", width=1),
            showlegend=False
        ))

        fig.add_trace(go.Scattermapbox(
            lon=[lon], lat=[lat],
            mode="markers", marker=dict(size=6, color="black"),
            showlegend=False
        ))

        part_display = None
        if part is not None and str(part).strip() != "":
            part_float = float(part)
            part_num = format_number_adaptive(part_float)
            part_display = f"{part_num}%" if (show_percent and "percent" in show_percent) else f"{part_num}"

        # ===== ÉTIQUETTES VIA OVERLAY HTML (au lieu de Scattermapbox mode="text") =====
        # Évite le retour à la ligne forcé par le moteur de texte de Mapbox GL au niveau
        # des tirets. Le texte est rendu en HTML natif par-dessus la carte, positionné
        # au pixel près via une projection Mercator calculée côté client.
        #
        # Alignement : nom / part / évolution partagent le même point de référence
        # (lon=label_lon, lat=label_lat) et le même ancrage horizontal, qui dépend du
        # côté ("side") où la ligne part — à droite du point pour les régions à droite,
        # à gauche du point pour les régions à gauche (sinon le texte traverse la ligne).
        # L'empilement vertical (nom, puis part, puis évolution) se fait en pixels
        # (voffset_px), pas en degrés lat/lon : l'alignement reste donc identique
        # quel que soit le niveau de zoom de la région affichée.
        h_anchor = "left" if side == 1 else "right"
        LABEL_GAP_PX = 6  # écart entre le bout de la ligne et le texte (pixels)
        h_offset_px = LABEL_GAP_PX if side == 1 else -LABEL_GAP_PX

        row_gap = 3  # espace vertical entre les lignes, en pixels
        row_height_name = text_size + row_gap
        row_height_part = (text_size + row_gap) if part_display else 0

        # Ligne 1 : le nom seul
        label_overlay_data.append({
            "lon": label_lon,
            "lat": label_lat,
            "text": translate_name(name, lang),
            "fontsize": text_size,
            "color": "black",
            "bold": bool(bold_labels and "bold" in bold_labels),
            "anchor": h_anchor,
            "offset_px": h_offset_px,
            "voffset_px": 0
        })

        # Ligne 2 : la part, seule, sous le nom
        if part_display:
            label_overlay_data.append({
                "lon": label_lon,
                "lat": label_lat,
                "text": part_display,
                "fontsize": text_size,
                "color": "black",
                "bold": True,
                "anchor": h_anchor,
                "offset_px": h_offset_px,
                "voffset_px": row_height_name
            })

        if evo_val_disp is not None and str(evo_val_disp).strip() != "":
            evo_float = float(evo_val_disp)
            sign = "+" if evo_float >= 0 else "-"
            if invert_colors and "invert" in invert_colors:
                color = "#d7191c" if evo_float >= 0 else "#1a9641"
            else:
                color = "#1a9641" if evo_float >= 0 else "#d7191c"
            evo_abs_float = abs(evo_float)
            evo_abs = format_number_adaptive(evo_abs_float)

            # Ligne 3 : losange + flèche + "+X%/-X%", tout en overlay HTML pour un
            # alignement pixel-parfait avec les deux lignes du dessus (le losange
            # n'est plus un marker Scattermapbox séparé, ce qui évitait un léger
            # décalage possible entre lui et le texte selon le zoom).
            arrow_direction = "up" if evo_float >= 0 else "down"
            arrow_b64 = make_arrow_b64(color, arrow_direction)
            if evo_float >= 0:
                has_up = True
            else:
                has_down = True

            label_overlay_data.append({
                "lon": label_lon,
                "lat": label_lat,
                "text": f"{sign}{evo_abs}%",
                "fontsize": evo_size,
                "color": color,
                "bold": True,
                "anchor": h_anchor,
                "offset_px": h_offset_px,
                "voffset_px": row_height_name + row_height_part,
                "arrow": arrow_b64
            })

    # ===== LÉGENDE (texte optionnel saisi par l'utilisateur) =====
    # Positionnée vers la droite et le bas de la carte (décalée par rapport au centre
    # géographique de la vue actuelle), pour rester à l'écart des étiquettes des
    # régions du sud (Dakhla, Laâyoune, Guelmim) désormais affichées à droite.
    # Même taille de texte que les autres étiquettes (text_size) et mêmes flèches
    # (vert ▲ / rouge ▼, séparées) que celles utilisées pour l'évolution.
    # Si le texte dépasse 8 mots, il est réparti sur 2 lignes.
    if legend_text and legend_text.strip():
        _cfg = MAP_LABEL_CONFIG.get(region_name, {})
        # Position horizontale : décalage (en degrés) par rapport au centre de la région
        legend_lon = region_mid_lon + _cfg.get(
            "legend_lon_offset", (max(lon_values) - min(lon_values)) * 0.08
        )
        # Position verticale : ancrée sur la province la plus au sud,
        # puis décalée vers le bas en PIXELS (identique à tous les zooms)
        legend_lat = min(lat_values)
        legend_voffset = _cfg.get("legend_voffset_px", 110)

        legend_words = legend_text.strip().split()
        legend_line1 = " ".join(legend_words[:5])
        legend_line2 = " ".join(legend_words[5:]) if len(legend_words) > 5 else None

               # Flèches de la légende selon les évolutions présentes :
        #  - seulement des hausses  -> ▲ seule
        #  - seulement des baisses  -> ▼ seule
        #  - les deux, ou aucune évolution saisie -> ▲ et ▼ (par défaut)
        if has_up and not has_down:
            legend_icon2, legend_arrow = None, ARROW_UP_GREEN
        elif has_down and not has_up:
            legend_icon2, legend_arrow = None, ARROW_DOWN_RED
        else:
            legend_icon2, legend_arrow = ARROW_UP_GREEN, ARROW_DOWN_RED

        legend_item = {
            "lon": legend_lon,
            "lat": legend_lat,
            "text": legend_line1,
            "fontsize": text_size,
            "color": "black",
            "bold": False,
            "anchor": "left",
            "offset_px": 0,
            "voffset_px": legend_voffset,
            "gap_px": 0,
            "arrow": legend_arrow,
        }
        if legend_icon2:
            legend_item["icon2"] = legend_icon2
        label_overlay_data.append(legend_item)

        if legend_line2:
            label_overlay_data.append({
                "lon": legend_lon,
                "lat": legend_lat,
                "text": legend_line2,
                "fontsize": text_size,
                "color": "black",
                "bold": False,
                "anchor": "left",
                "offset_px": 0,
                "voffset_px": legend_voffset + text_size + 3
            })

        # ===== LÉGENDE DES CLASSES DE COULEURS (mode "Par classe") =====
    # Rendue en coordonnées "paper" (0-1, relatives au canevas entier), pas en
    # coordonnées géographiques — elle reste donc toujours au même endroit à
    # l'écran (coin supérieur gauche), peu importe le zoom ou la région
    # affichée, sans jamais chevaucher les étiquettes de régions (ancrées, elles,
    # géographiquement).
    if color_mode == "class":
        class_legend_items = [
            (class1_label, c1color),
            (class2_label, c2color),
            (class3_label, c3color),
        ]
        class_legend_items = [(lbl, col) for lbl, col in class_legend_items if lbl and lbl.strip() and col]

        if class_legend_items:
            swatch_w = 0.018
            swatch_h = (text_size + 6) / 950
            row_gap = 0.008
            x0 = 0.015
            y_top = 0.97

            for idx, (lbl, col) in enumerate(class_legend_items):
                y1 = y_top - idx * (swatch_h + row_gap)
                y0 = y1 - swatch_h
                fig.add_shape(
                    type="rect",
                    xref="paper", yref="paper",
                    x0=x0, x1=x0 + swatch_w,
                    y0=y0, y1=y1,
                    fillcolor=col,
                    line=dict(width=0),
                )
                fig.add_annotation(
                    x=x0 + swatch_w + 0.008,
                    y=(y0 + y1) / 2,
                    xref="paper", yref="paper",
                    xanchor="left", yanchor="middle",
                    text=lbl.strip(),
                    showarrow=False,
                    font=dict(size=text_size, color="black"),
                    align="left",
                )

    fig.update_layout(
        mapbox=dict(
            style="white-bg",
            zoom=region_zoom,
            center={"lat": sum(c[1] for c in centers) / len(centers),
                    "lon": sum(c[0] for c in centers) / len(centers)}
        ),
        margin=dict(r=0, t=0, l=0, b=0),
        height=950
    )

    return fig, stored_values, upload_msg, toast_data, label_overlay_data


@app.callback(
    Output("toast-container", "children"),
    Output("toast-interval", "disabled"),
    Output("toast-interval", "n_intervals"),
    Input("toast-trigger", "data"),
    prevent_initial_call=True
)
def show_toast(toast_data):
    if not toast_data:
        return dash.no_update, dash.no_update, dash.no_update
    text = toast_data.get("text", "")
    kind = toast_data.get("type", "success")
    bg = "#EDFBF3" if kind == "success" else "#FFF0F0"
    color = "#1e8449" if kind == "success" else "#c0392b"
    border = "#b7ebc6" if kind == "success" else "#f5c0c0"
    toast = html.Div(text, style={
        "background": bg, "color": color, "border": f"1px solid {border}",
        "borderRadius": "8px", "padding": "10px 16px", "fontSize": "13px",
        "boxShadow": "0 4px 12px rgba(0,0,0,0.08)", "minWidth": "220px"
    })
    return [toast], False, 0


@app.callback(
    Output("toast-container", "children", allow_duplicate=True),
    Output("toast-interval", "disabled", allow_duplicate=True),
    Input("toast-interval", "n_intervals"),
    prevent_initial_call=True
)
def hide_toast(n):
    return [], True

def get_province_color(part, color_mode, single_color,
                        c1min, c1max, c1color,
                        c2min, c2max, c2color,
                        c3min, c3max, c3color,
                        province_name=None, province_colors=None):
    
    default_color = single_color or "#2c7fb8"
    
    if color_mode == "single":
        return default_color
    
    elif color_mode == "province" and province_colors and province_name in province_colors:
        return province_colors[province_name]
    
    elif color_mode == "class" and part is not None:
        try:
            part_val = float(part)
            classes = [
                (c1min, c1max, c1color),
                (c2min, c2max, c2color),
                (c3min, c3max, c3color),
            ]
            for cmin, cmax, ccolor in classes:
                if cmin is not None and cmax is not None and ccolor:
                    if float(cmin) <= part_val <= float(cmax):
                        return ccolor
        except:
            pass
    
    return default_color

# ===== ROUTING =====
@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname")
)
def display_page(pathname):
    if pathname == "/register":
        return register_layout
    if pathname == "/reset-password":
        return reset_layout
    if session.get("authenticated"):
        return main_layout
    return login_layout


# ===== LOGIN =====
@app.callback(
    Output("login-error", "children"),
    Output("login-error", "style"),
    Output("url", "pathname"),
    Input("btn-login", "n_clicks"),
    State("login-email", "value"),
    State("login-password", "value"),
    prevent_initial_call=True
)
def login(n_clicks, email, password):
    if not email or not password:
        return "Veuillez remplir tous les champs.", {
            "color": "#2C6FA6", "fontSize": "12px", "textAlign": "center",
                        "marginTop": "10px", "background": "#EAF3FB",
                        "borderRadius": "6px", "padding": "8px"
        }, dash.no_update

    success, msg = verify_user(email, password)
    if success:
        session["authenticated"] = True
        session["email"] = email
        return "", {}, "/dashboard"

    return msg, {
        "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
        "marginTop": "10px", "background": "#FFF0F0",
        "borderRadius": "6px", "padding": "8px"
    }, dash.no_update

# ===== MODE INVITÉ =====
@app.callback(
    Output("url", "pathname", allow_duplicate=True),
    Input("btn-guest", "n_clicks"),
    prevent_initial_call=True
)
def continue_as_guest(n_clicks):
    session["authenticated"] = True
    session["email"] = "guest"
    session["is_guest"] = True
    return "/dashboard"

# ===== INSCRIPTION =====
@app.callback(
    Output("register-msg", "children"),
    Output("register-msg", "style"),
    Input("btn-register", "n_clicks"),
    State("register-email", "value"),
    State("register-password", "value"),
    State("register-password2", "value"),
    prevent_initial_call=True
)
def register(n_clicks, email, password, password2):
    if not email or not password:
        return "Veuillez remplir tous les champs.", {
            "color": "#2C6FA6", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#EAF3FB",
            "borderRadius": "6px", "padding": "8px"
        }, dash.no_update

    if not is_email_allowed(email):
        return "Cet email n'est pas autorisé.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    if len(password) < 6:
        return "Le mot de passe doit contenir au moins 6 caractères.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    if password != password2:
        return "Les mots de passe ne correspondent pas.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    success, msg = register_user(email, password)
    if success:
        return "✅ Compte créé ! Vous pouvez maintenant vous connecter.", {
            "color": "#1e8449", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#EDFBF3",
            "borderRadius": "6px", "padding": "8px"
        }

    return msg, {
        "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
        "marginTop": "10px", "background": "#FFF0F0",
        "borderRadius": "6px", "padding": "8px"
    }

# ===== RÉINITIALISATION MOT DE PASSE =====
@app.callback(
    Output("reset-msg", "children"),
    Output("reset-msg", "style"),
    Input("btn-reset", "n_clicks"),
    State("reset-email", "value"),
    State("reset-password-new", "value"),
    State("reset-password-confirm", "value"),
    prevent_initial_call=True
)
def reset_password_callback(n_clicks, email, password, password2):
    if not email or not password or not password2:
        return "Veuillez remplir tous les champs.", {
            "color": "#2C6FA6", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#EAF3FB",
            "borderRadius": "6px", "padding": "8px"
        }

    if not is_email_allowed(email):
        return "Cet email n'est pas autorisé.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    if len(password) < 6:
        return "Le mot de passe doit contenir au moins 6 caractères.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    if password != password2:
        return "Les mots de passe ne correspondent pas.", {
            "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#FFF0F0",
            "borderRadius": "6px", "padding": "8px"
        }

    success, msg = reset_password(email, password)
    if success:
        return "✅ " + msg + " Vous pouvez maintenant vous connecter.", {
            "color": "#1e8449", "fontSize": "12px", "textAlign": "center",
            "marginTop": "10px", "background": "#EDFBF3",
            "borderRadius": "6px", "padding": "8px"
        }

    return msg, {
        "color": "#c0392b", "fontSize": "12px", "textAlign": "center",
        "marginTop": "10px", "background": "#FFF0F0",
        "borderRadius": "6px", "padding": "8px"
    }
# ===== DÉCONNEXION =====
@app.callback(
    Output("url", "pathname", allow_duplicate=True),
    Input("btn-logout", "n_clicks"),
    prevent_initial_call=True
)
def logout(n_clicks):
    session.clear()
    return "/"

# ===== OVERLAY HTML DES ÉTIQUETTES (fix anti-wrap) =====
# Positionne les labels (noms de régions/provinces) en HTML natif par-dessus la carte,
# au pixel exact via une projection Web Mercator calculée côté client à partir des
# propriétés publiques gd.layout.mapbox.center/zoom. Ceci contourne le moteur de texte
# de Mapbox GL qui coupe systématiquement le texte au niveau des tirets, sans
# possibilité de le désactiver depuis l'API Plotly.
app.clientside_callback(
    """
    function(figure, labelData) {
        window._omtLabelData = labelData || [];

        if (!window._omtLabelLoopStarted) {
            window._omtLabelLoopStarted = true;

            function mercatorX(lon, worldSize) {
                return (lon + 180) / 360 * worldSize;
            }
            function mercatorY(lat, worldSize) {
                var rad = lat * Math.PI / 180;
                return (1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2 * worldSize;
            }

            function getGd() {
                var wrapper = document.getElementById('graph-region');
                if (!wrapper) return null;
                if (wrapper.layout) return wrapper;
                var inner = wrapper.querySelector('.js-plotly-plot');
                if (inner && inner.layout) return inner;
                return null;
            }

            var _omtLastLog = 0;
            function debugLog(msg) {
                var now = Date.now();
                if (now - _omtLastLog > 1000) {
                    _omtLastLog = now;
                    console.log('[OMT labels] ' + msg);
                }
            }

            function loop() {
                var gd = getGd();
                var overlay = document.getElementById('label-overlay-container');

                if (!gd) {
                    debugLog('gd introuvable (élément Plotly non trouvé sous #graph-region)');
                } else if (!overlay) {
                    debugLog('overlay introuvable (#label-overlay-container absent du DOM)');
                } else if (!gd.layout || !gd.layout.mapbox) {
                    debugLog('gd.layout.mapbox absent (pas encore de subplot mapbox rendu)');
                }

                if (gd && overlay && gd.layout && gd.layout.mapbox) {
                    var mb = gd.layout.mapbox;
                    var zoom = mb.zoom;
                    var center = mb.center;

                    if (zoom === undefined || zoom === null || !center) {
                        debugLog('zoom/center absents de gd.layout.mapbox: ' + JSON.stringify(mb));
                    }

                    if (zoom !== undefined && zoom !== null && center) {
                        var rect = overlay.getBoundingClientRect();
                        var w = rect.width;
                        var h = rect.height;

                        if (w <= 0 || h <= 0) {
                            debugLog('overlay a une taille nulle (w=' + w + ', h=' + h + ')');
                        }

                        if (w > 0 && h > 0) {
                            var worldSize = 512 * Math.pow(2, zoom);
                            var cx = mercatorX(center.lon, worldSize);
                            var cy = mercatorY(center.lat, worldSize);

                            var data = window._omtLabelData || [];
                            debugLog(data.length + ' étiquette(s) en attente de rendu');

                            if (overlay.childElementCount !== data.length) {
                                overlay.innerHTML = '';
                                for (var k = 0; k < data.length; k++) {
                                    var d = document.createElement('div');
                                    d.style.position = 'absolute';
                                    d.style.whiteSpace = 'nowrap';
                                    d.style.pointerEvents = 'none';
                                    d.style.fontFamily = '"Lato", Arial, Helvetica, sans-serif';
                                    d.style.display = 'flex';
                                    d.style.alignItems = 'center';
                                    d.style.gap = (data[k].gap_px !== undefined ? data[k].gap_px : 3) + 'px';

                                    var diamond = document.createElement('span');
                                    diamond.style.display = 'none';
                                    diamond.style.flexShrink = '0';
                                    d.appendChild(diamond);

                                    var img = document.createElement('img');
                                    img.style.display = 'none';
                                    img.style.flexShrink = '0';
                                    d.appendChild(img);

                                    var span = document.createElement('span');
                                    d.appendChild(span);

                                    overlay.appendChild(d);
                                }
                            }

                            for (var i = 0; i < data.length; i++) {
                                var item = data[i];
                                var offsetPx = item.offset_px || 0;
                                var voffsetPx = item.voffset_px || 0;
                                var px = mercatorX(item.lon, worldSize) - cx + w / 2 + offsetPx;
                                var py = mercatorY(item.lat, worldSize) - cy + h / 2 + voffsetPx;
                                var div = overlay.children[i];
                                var diamond = div.children[0];
                                var img = div.children[1];
                                var span = div.children[2];

                                span.textContent = item.text;
                                span.style.color = item.color || 'black';
                                span.style.fontSize = item.fontsize + 'px';
                                span.style.fontWeight = item.bold ? '700' : '400';

                                if (item.icon2) {
                                    var i2Size = Math.round(item.fontsize * 0.9);
                                    diamond.style.width = i2Size + 'px';
                                    diamond.style.height = i2Size + 'px';
                                    diamond.style.backgroundImage = 'url(' + item.icon2 + ')';
                                    diamond.style.backgroundSize = 'contain';
                                    diamond.style.backgroundRepeat = 'no-repeat';
                                    diamond.style.backgroundColor = 'transparent';
                                    diamond.style.transform = 'none';
                                    diamond.style.display = 'inline-block';
                                } else if (item.diamond_color) {
                                    var dSize = Math.round((item.diamond_size || item.fontsize) * 0.6);
                                    diamond.style.width = dSize + 'px';
                                    diamond.style.height = dSize + 'px';
                                    diamond.style.background = item.diamond_color;
                                    diamond.style.transform = 'rotate(45deg)';
                                    diamond.style.display = 'inline-block';
                                } else {
                                    diamond.style.display = 'none';
                                }

                                if (item.arrow) {
                                    var iconSize = Math.round(item.fontsize * 0.9);
                                    img.src = item.arrow;
                                    img.style.width = iconSize + 'px';
                                    img.style.height = iconSize + 'px';
                                    img.style.marginRight = item.icon2 ? '5px' : '0px';
                                    img.style.display = 'inline-block';
                                } else {
                                    img.style.display = 'none';
                                }

                                // Seul le point d'ancrage du bloc change selon le côté
                                // (gauche/droite de la ligne) — l'ordre interne flèche→texte
                                // reste toujours le même, des deux côtés de la carte.
                                var isRight = (item.anchor === 'right');
                                div.style.left = px + 'px';
                                div.style.top = py + 'px';
                                div.style.transform = isRight
                                    ? 'translate(-100%, -50%)'
                                    : 'translate(0, -50%)';
                            }
                        }
                    }
                }

                window.requestAnimationFrame(loop);
            }

            window.requestAnimationFrame(loop);
        }

        return '';
    }
    """,
    Output("label-overlay-dummy", "children"),
    Input("graph-region", "figure"),
    Input("label-overlay-store", "data"),
)

# ================= RUN =================
#if __name__ == "__main__":
#    app.run(debug=False, host="0.0.0.0", port=8050)

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=7860)