"""Shared look of the thesis figures: white ground, Arial, 0.6 pt black frames, colour-blind-safe station colours."""
import logging
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Polygon, PathPatch
from matplotlib.path import Path

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # quiet when Arial is missing; Liberation Sans has the same widths
PARCH, PARCH2, NAVY, GOLD, INK = "#FFFFFF", "#D9D9D9", "#33527A", "#E69F00", "#000000"
RIVER, CLAY, LEAF, STONE = "#0072B2", "#D55E00", "#009E73", "#595959"
STATION = {"S1": (RIVER, "o"), "S2": (CLAY, "s"), "S3": (LEAF, "^")}
ROLE = {"S1": "upstream reference", "S2": "proposed intake", "S3": "downstream"}
CLASS = {"Excellent": "#3D7F45", "Good": "#8DB36A", "Poor": "#F0CE7A", "Very poor": "#DE8B4A", "Unsuitable": "#A8382C"}
LIMITS = [0, 50, 100, 200, 300]


def base_rc():
    mpl.rcParams.update({"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 7.5, "axes.linewidth": 0.6, "hatch.linewidth": 0.5, "text.color": INK, "axes.labelcolor": INK,
                         "axes.edgecolor": INK, "xtick.color": INK, "ytick.color": INK, "mathtext.fontset": "custom",
                         "mathtext.rm": "Liberation Sans", "mathtext.it": "Liberation Sans:italic", "mathtext.bf": "Liberation Sans:bold",
                         "mathtext.fallback": "stixsans", "savefig.dpi": 300})

