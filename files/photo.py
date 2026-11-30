"""
Photo à effets aléatoires - VERSION COMPLÈTE (un seul fichier) - 100 % locale.

Installation (une seule fois, avec Internet) :
    pip install opencv-python pillow numpy

Lancement :
    py photo_effets_aleatoires_complet.py

Contenu : 49 effets prédéfinis enchaînables + 29 curseurs réglables
(chaque position d'un curseur compte comme un effet) = plus de 4 000 effets.
"""

import random
import tkinter as tk
from math import perm, prod
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

TAILLE_MAX = 900          # les grosses photos sont réduites pour rester rapides
TAILLE_AFFICHAGE = 420
MAX_CHAINE = 6            # nombre maximum d'effets enchaînés
POIDS_AUTO = [1, 3, 3, 3, 2, 1]   # probabilité de tirer 1, 2, 3... effets en mode Auto


# ----------------------------------------------------------------------
# OUTILS
# ----------------------------------------------------------------------

def _gris_vers_bgr(gris):
    return cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)


def _grille_coords(img):
    h, w = img.shape[:2]
    x, y = np.meshgrid(np.arange(w, dtype=np.float32),
                       np.arange(h, dtype=np.float32))
    return x, y, h, w


def _remap(img, map_x, map_y):
    return cv2.remap(img, map_x.astype(np.float32), map_y.astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _couleur_vive():
    teinte = random.randint(0, 179)
    bgr = cv2.cvtColor(np.uint8([[[teinte, 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]
    return tuple(int(c) for c in bgr)


def _couleur_quelconque():
    return tuple(random.randint(0, 255) for _ in range(3))


def _bords(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gris = cv2.GaussianBlur(gris, (5, 5), 0)
    bords = cv2.Canny(gris, 80, 160)
    return cv2.dilate(bords, np.ones((2, 2), np.uint8))


_DETECTEUR_VISAGES = None


def _detecter_visages(img):
    """Petit modèle de détection de visages inclus dans OpenCV (hors ligne)."""
    global _DETECTEUR_VISAGES
    if _DETECTEUR_VISAGES is None:
        chemin = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _DETECTEUR_VISAGES = cv2.CascadeClassifier(chemin)
    if _DETECTEUR_VISAGES.empty():       # modèle introuvable : on ne plante pas
        return []
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return _DETECTEUR_VISAGES.detectMultiScale(gris, 1.1, 5)


# ----------------------------------------------------------------------
# EFFETS DE COULEUR
# ----------------------------------------------------------------------

def noir_et_blanc(img):
    return _gris_vers_bgr(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))


def noir_et_blanc_pur(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bin_ = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return _gris_vers_bgr(bin_)


def teinte_aleatoire(img):
    facteurs = np.array([random.uniform(0.2, 1.4) for _ in range(3)], np.float32)
    return np.clip(img.astype(np.float32) * facteurs, 0, 255).astype(np.uint8)


def _teinte_canal(img, canal):
    out = img.astype(np.float32) * 0.3
    out[:, :, canal] = np.clip(img[:, :, canal].astype(np.float32) * 1.3, 0, 255)
    return out.astype(np.uint8)


def teinte_rouge(img):
    return _teinte_canal(img, 2)


def teinte_verte(img):
    return _teinte_canal(img, 1)


def teinte_bleue(img):
    return _teinte_canal(img, 0)


def melange_canaux(img):
    ordre = [0, 1, 2]
    while ordre == [0, 1, 2]:
        random.shuffle(ordre)
    return np.ascontiguousarray(img[:, :, ordre])


def rotation_couleurs(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    decalage = random.randint(20, 160)
    hsv[:, :, 0] = ((hsv[:, :, 0].astype(np.int32) + decalage) % 180).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def _saturation(img, facteur):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * facteur, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def couleurs_saturees(img):
    return _saturation(img, random.uniform(1.8, 3.0))


def couleurs_ternes(img):
    return _saturation(img, random.uniform(0.1, 0.5))


def fort_contraste(img):
    alpha = random.uniform(1.4, 2.2)
    return cv2.convertScaleAbs(img, alpha=alpha, beta=-128 * (alpha - 1))


def luminosite(img):
    beta = random.choice([-1, 1]) * random.randint(35, 80)
    return cv2.convertScaleAbs(img, alpha=1, beta=beta)


def posterisation(img):
    niveaux = random.choice([2, 3, 4, 6])
    pas = 256 // niveaux
    out = (img.astype(np.int32) // pas) * pas + pas // 2
    return np.clip(out, 0, 255).astype(np.uint8)


def solarisation(img):
    seuil = random.randint(80, 180)
    out = img.copy()
    masque = img > seuil
    out[masque] = 255 - out[masque]
    return out


def duotone(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    t = (gris.astype(np.float32) / 255.0)[:, :, None]
    c1 = np.array(_couleur_quelconque(), np.float32)
    c2 = np.array(_couleur_quelconque(), np.float32)
    return (c1 * (1 - t) + c2 * t).astype(np.uint8)


_NOMS_CARTES = ["COLORMAP_JET", "COLORMAP_HOT", "COLORMAP_COOL", "COLORMAP_RAINBOW",
                "COLORMAP_OCEAN", "COLORMAP_SPRING", "COLORMAP_SUMMER",
                "COLORMAP_AUTUMN", "COLORMAP_WINTER", "COLORMAP_BONE",
                "COLORMAP_PINK", "COLORMAP_HSV", "COLORMAP_INFERNO",
                "COLORMAP_MAGMA", "COLORMAP_PLASMA", "COLORMAP_VIRIDIS",
                "COLORMAP_TWILIGHT"]
_CARTES = [getattr(cv2, n) for n in _NOMS_CARTES if hasattr(cv2, n)]


def carte_thermique(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.applyColorMap(gris, random.choice(_CARTES))


def negatif(img):
    return 255 - img


def sepia(img):
    matrice = np.array([[0.131, 0.534, 0.272],
                        [0.168, 0.686, 0.349],
                        [0.189, 0.769, 0.393]])
    return np.clip(cv2.transform(img, matrice), 0, 255).astype(np.uint8)


# ----------------------------------------------------------------------
# CONTOURS ET STYLES DE DESSIN
# ----------------------------------------------------------------------

def contours_rouges(img):
    out = img.copy()
    out[_bords(img) > 0] = (0, 0, 255)
    return out


def contours_couleur(img):
    out = img.copy()
    out[_bords(img) > 0] = _couleur_vive()
    return out


def neon_sur_noir(img):
    out = np.zeros_like(img)
    out[_bords(img) > 0] = _couleur_vive()
    return out


def cartoon(img):
    gris = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 7)
    bords = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                  cv2.THRESH_BINARY, 9, 9)
    couleur = img
    for _ in range(2):
        couleur = cv2.bilateralFilter(couleur, 9, 200, 200)
    couleur = (couleur // 32) * 32 + 16
    return cv2.bitwise_and(couleur, couleur, mask=bords)


def croquis(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    flou = cv2.GaussianBlur(255 - gris, (21, 21), 0)
    return _gris_vers_bgr(cv2.divide(gris, 255 - flou, scale=256))


def relief(img):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    noyau = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]], np.float32)
    res = cv2.filter2D(gris, -1, noyau) + 128
    return _gris_vers_bgr(np.clip(res, 0, 255).astype(np.uint8))


def aquarelle(img):
    return cv2.stylization(img, sigma_s=random.randint(40, 100),
                           sigma_r=random.uniform(0.3, 0.6))


# ----------------------------------------------------------------------
# DÉFORMATIONS
# ----------------------------------------------------------------------

def vagues(img):
    x, y, h, w = _grille_coords(img)
    amplitude = random.randint(8, 25)
    periode = random.randint(15, 40)
    return _remap(img, x + amplitude * np.sin(y / periode),
                  y + amplitude * np.sin(x / periode))


def tourbillon(img):
    x, y, h, w = _grille_coords(img)
    cx, cy = w / 2, h / 2
    dx, dy = x - cx, y - cy
    r = np.sqrt(dx ** 2 + dy ** 2)
    rayon = min(h, w) / 2 * random.uniform(0.6, 1.2)
    force = random.uniform(2, 6) * random.choice([-1, 1])
    theta = force * np.clip(1 - r / rayon, 0, 1) ** 2
    return _remap(img, cx + dx * np.cos(theta) - dy * np.sin(theta),
                  cy + dx * np.sin(theta) + dy * np.cos(theta))


def lentille(img):
    x, y, h, w = _grille_coords(img)
    cx, cy = w / 2, h / 2
    dx, dy = x - cx, y - cy
    r = np.sqrt(dx ** 2 + dy ** 2)
    rayon = min(h, w) / 2 * random.uniform(0.8, 1.4)
    g = random.uniform(1.5, 2.6)
    echelle = np.where(r < rayon, (r / rayon) ** (g - 1), 1.0)
    return _remap(img, cx + dx * echelle, cy + dy * echelle)


def miroir(img):
    return cv2.flip(img, random.choice([0, 1, -1]))


def symetrie(img):
    h, w = img.shape[:2]
    moitie = w // 2
    out = img.copy()
    out[:, w - moitie:] = cv2.flip(img[:, :moitie], 1)
    return out


def kaleidoscope(img):
    h, w = img.shape[:2]
    q = img[:h // 2, :w // 2]
    haut = np.hstack([q, cv2.flip(q, 1)])
    complet = np.vstack([haut, cv2.flip(haut, 0)])
    return cv2.resize(complet, (w, h))


def rotation(img):
    h, w = img.shape[:2]
    angle = random.choice([-1, 1]) * random.randint(5, 35)
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, random.uniform(1.0, 1.4))
    return cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REFLECT)


def zoom_centre(img):
    h, w = img.shape[:2]
    f = random.uniform(1.3, 2.5)
    ch, cw = int(h / f), int(w / f)
    y0, x0 = (h - ch) // 2, (w - cw) // 2
    return cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h))


def glitch(img):
    h, w = img.shape[:2]
    out = img.copy()
    for _ in range(random.randint(5, 20)):
        y = random.randint(0, h - 1)
        hauteur = random.randint(3, max(4, h // 15))
        decalage = random.randint(-w // 8, w // 8)
        out[y:y + hauteur] = np.roll(out[y:y + hauteur], decalage, axis=1)
    return out


def aberration_chromatique(img):
    d = random.randint(4, 15)
    b, g, r = cv2.split(img)
    return cv2.merge([np.roll(b, d, axis=1), g, np.roll(r, -d, axis=1)])


def puzzle(img):
    h, w = img.shape[:2]
    n = random.randint(2, 5)
    th, tw = h // n, w // n
    coords = [(i, j) for i in range(n) for j in range(n)]
    melange = coords[:]
    random.shuffle(melange)
    out = img.copy()
    for (i, j), (a, b) in zip(coords, melange):
        out[i * th:(i + 1) * th, j * tw:(j + 1) * tw] = \
            img[a * th:(a + 1) * th, b * tw:(b + 1) * tw]
    return out


def quadrants_colores(img):
    h, w = img.shape[:2]
    out = img.copy()
    for (y0, y1) in [(0, h // 2), (h // 2, h)]:
        for (x0, x1) in [(0, w // 2), (w // 2, w)]:
            out[y0:y1, x0:x1] = teinte_aleatoire(img[y0:y1, x0:x1])
    return out


# ----------------------------------------------------------------------
# FLOU, TEXTURE, DÉCORATION
# ----------------------------------------------------------------------

def flou_gaussien(img):
    k = random.choice([9, 15, 25, 41])
    return cv2.GaussianBlur(img, (k, k), 0)


def flou_mouvement(img):
    k = random.randint(15, 50)
    noyau = np.zeros((k, k), np.float32)
    noyau[k // 2, :] = 1.0 / k
    if random.random() < 0.5:
        noyau = noyau.T
    return cv2.filter2D(img, -1, noyau)


def nettete(img):
    noyau = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]], np.float32)
    return cv2.filter2D(img, -1, noyau)


def bruit(img):
    sigma = random.randint(20, 60)
    b = np.random.normal(0, sigma, img.shape)
    return np.clip(img.astype(np.float32) + b, 0, 255).astype(np.uint8)


def sel_et_poivre(img):
    h, w = img.shape[:2]
    p = random.uniform(0.02, 0.1)
    tirage = np.random.rand(h, w)
    out = img.copy()
    out[tirage < p / 2] = 0
    out[tirage > 1 - p / 2] = 255
    return out


def pixelisation(img):
    h, w = img.shape[:2]
    bloc = random.randint(12, 30)
    petit = cv2.resize(img, (max(1, w // bloc), max(1, h // bloc)))
    return cv2.resize(petit, (w, h), interpolation=cv2.INTER_NEAREST)


def vignette(img):
    h, w = img.shape[:2]
    X = cv2.getGaussianKernel(w, w / random.uniform(1.2, 2.5))
    Y = cv2.getGaussianKernel(h, h / random.uniform(1.2, 2.5))
    masque = Y @ X.T
    masque = masque / masque.max()
    return (img.astype(np.float32) * masque[:, :, None]).astype(np.uint8)


def lignes_de_scan(img):
    out = img.copy()
    pas = random.randint(2, 6)
    out[::pas] = (out[::pas] * 0.4).astype(np.uint8)
    return out


def bordure(img):
    h, w = img.shape[:2]
    e = random.randint(10, max(11, min(h, w) // 10))
    out = img.copy()
    cv2.rectangle(out, (0, 0), (w - 1, h - 1), _couleur_quelconque(), thickness=2 * e)
    return out


def grille(img):
    out = img.copy()
    pas = random.randint(20, 60)
    couleur = _couleur_quelconque()
    out[::pas, :] = couleur
    out[:, ::pas] = couleur
    return out


# ----------------------------------------------------------------------
# EFFETS AVEC DÉTECTION DE VISAGES (petit modèle d'IA local)
# ----------------------------------------------------------------------

def visages_encadres_en_rouge(img):
    visages = _detecter_visages(img)
    if len(visages) == 0:
        return contours_rouges(img)
    out = img.copy()
    for (x, y, w, h) in visages:
        cv2.rectangle(out, (x, y), (x + w, y + h), (0, 0, 255), 4)
    return out


def visages_floutes(img):
    visages = _detecter_visages(img)
    if len(visages) == 0:
        return pixelisation(img)
    out = img.copy()
    for (x, y, w, h) in visages:
        zone = out[y:y + h, x:x + w]
        out[y:y + h, x:x + w] = cv2.GaussianBlur(zone, (0, 0), max(5, w // 6))
    return out


# ----------------------------------------------------------------------
# CATALOGUE
# ----------------------------------------------------------------------

EFFETS = {
    "Noir et blanc": noir_et_blanc,
    "Noir et blanc pur": noir_et_blanc_pur,
    "Teinte aléatoire": teinte_aleatoire,
    "Teinte rouge": teinte_rouge,
    "Teinte verte": teinte_verte,
    "Teinte bleue": teinte_bleue,
    "Canaux mélangés": melange_canaux,
    "Rotation des couleurs": rotation_couleurs,
    "Couleurs saturées": couleurs_saturees,
    "Couleurs ternes": couleurs_ternes,
    "Fort contraste": fort_contraste,
    "Luminosité": luminosite,
    "Posterisation": posterisation,
    "Solarisation": solarisation,
    "Duotone": duotone,
    "Carte thermique": carte_thermique,
    "Négatif": negatif,
    "Sépia": sepia,
    "Contours rouges": contours_rouges,
    "Contours en couleur": contours_couleur,
    "Néon sur noir": neon_sur_noir,
    "Cartoon": cartoon,
    "Croquis": croquis,
    "Relief": relief,
    "Aquarelle": aquarelle,
    "Vagues": vagues,
    "Tourbillon": tourbillon,
    "Lentille": lentille,
    "Miroir": miroir,
    "Symétrie": symetrie,
    "Kaléidoscope": kaleidoscope,
    "Rotation": rotation,
    "Zoom": zoom_centre,
    "Glitch": glitch,
    "Aberration chromatique": aberration_chromatique,
    "Puzzle": puzzle,
    "Quadrants colorés": quadrants_colores,
    "Flou gaussien": flou_gaussien,
    "Flou de mouvement": flou_mouvement,
    "Netteté": nettete,
    "Bruit": bruit,
    "Sel et poivre": sel_et_poivre,
    "Pixelisation": pixelisation,
    "Vignette": vignette,
    "Lignes de scan": lignes_de_scan,
    "Bordure": bordure,
    "Grille": grille,
    "Visages encadrés en rouge": visages_encadres_en_rouge,
    "Visages floutés": visages_floutes,
}


def nombre_de_combinaisons():
    """Combien de chaînes d'effets différentes (sans compter les réglages aléatoires)."""
    n = len(EFFETS)
    return sum(perm(n, k) for k in range(1, MAX_CHAINE + 1))


def appliquer_chaine(img, nb_effets=None):
    """Tire au hasard 1 à 6 effets, les enchaîne, renvoie (image, noms appliqués)."""
    if nb_effets is None:
        nb_effets = random.choices(range(1, MAX_CHAINE + 1), weights=POIDS_AUTO)[0]
    noms = random.sample(list(EFFETS), nb_effets)
    resultat = img
    appliques = []
    for nom in noms:
        try:
            resultat = EFFETS[nom](resultat)
            appliques.append(nom)
        except Exception as erreur:      # un effet qui plante est simplement ignoré
            print(f"Effet ignoré ({nom}) : {erreur}")
    return resultat, appliques




TAILLE_AFF = 380


# ----------------------------------------------------------------------
# OUTILS
# ----------------------------------------------------------------------

def _coords(img):
    h, w = img.shape[:2]
    x, y = np.meshgrid(np.arange(w, dtype=np.float32),
                       np.arange(h, dtype=np.float32))
    return x, y, h, w


def _remap(img, mx, my):
    return cv2.remap(img, mx.astype(np.float32), my.astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _gris3(img):
    return cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)


def _hsv_modifie(img, canal, fonction):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, canal] = fonction(hsv[:, :, canal])
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


# ----------------------------------------------------------------------
# LES CURSEURS : chaque fonction reçoit (image, valeur, générateur aléatoire)
# ----------------------------------------------------------------------

# --- géométrie ---
def c_rotation(img, v, rng):
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), v, 1.0)
    return cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REFLECT)


def c_zoom(img, v, rng):
    h, w = img.shape[:2]
    f = 1 + v / 50
    ch, cw = max(1, int(h / f)), max(1, int(w / f))
    y0, x0 = (h - ch) // 2, (w - cw) // 2
    return cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h))


def c_vagues(img, v, rng):
    x, y, h, w = _coords(img)
    amp = v / 3
    return _remap(img, x + amp * np.sin(y / 30), y + amp * np.sin(x / 30))


def c_tourbillon(img, v, rng):
    x, y, h, w = _coords(img)
    cx, cy = w / 2, h / 2
    dx, dy = x - cx, y - cy
    r = np.sqrt(dx ** 2 + dy ** 2)
    rayon = min(h, w) / 2
    theta = (v / 20) * np.clip(1 - r / rayon, 0, 1) ** 2
    return _remap(img, cx + dx * np.cos(theta) - dy * np.sin(theta),
                  cy + dx * np.sin(theta) + dy * np.cos(theta))


def c_lentille(img, v, rng):
    x, y, h, w = _coords(img)
    cx, cy = w / 2, h / 2
    dx, dy = x - cx, y - cy
    r = np.sqrt(dx ** 2 + dy ** 2)
    rayon = min(h, w) / 2 * 1.2
    g = 1 + v / 50
    echelle = np.where(r < rayon, (r / rayon) ** (g - 1), 1.0)
    return _remap(img, cx + dx * echelle, cy + dy * echelle)


# --- lumière et couleurs ---
def c_luminosite(img, v, rng):
    return cv2.convertScaleAbs(img, alpha=1, beta=v)


def c_contraste(img, v, rng):
    alpha = 1 + v / 110
    return cv2.convertScaleAbs(img, alpha=alpha, beta=-128 * (alpha - 1))


def c_gamma(img, v, rng):
    gamma = 2 ** (v / 50)
    table = (((np.arange(256) / 255.0) ** (1 / gamma)) * 255).astype(np.uint8)
    return cv2.LUT(img, table)


def c_saturation(img, v, rng):
    return _hsv_modifie(img, 1, lambda s: np.clip(s * (1 + v / 100), 0, 255))


def c_teinte(img, v, rng):
    return _hsv_modifie(img, 0, lambda t: (t + v) % 180)


def _gain_canal(canal):
    def f(img, v, rng):
        out = img.astype(np.float32)
        out[:, :, canal] *= max(0.0, 1 + v / 100)
        return np.clip(out, 0, 255).astype(np.uint8)
    return f


def c_temperature(img, v, rng):
    out = img.astype(np.float32)
    out[:, :, 2] *= 1 + v / 200
    out[:, :, 0] *= 1 - v / 200
    return np.clip(out, 0, 255).astype(np.uint8)


def c_noir_et_blanc(img, v, rng):
    return cv2.addWeighted(img, 1 - v / 100, _gris3(img), v / 100, 0)


def c_sepia(img, v, rng):
    m = np.array([[0.131, 0.534, 0.272],
                  [0.168, 0.686, 0.349],
                  [0.189, 0.769, 0.393]])
    sep = np.clip(cv2.transform(img, m), 0, 255).astype(np.uint8)
    return cv2.addWeighted(img, 1 - v / 100, sep, v / 100, 0)


def c_negatif(img, v, rng):
    return cv2.addWeighted(img, 1 - v / 100, 255 - img, v / 100, 0)


def c_solarisation(img, v, rng):
    seuil = 256 - v
    out = img.copy()
    masque = img >= seuil
    out[masque] = 255 - out[masque]
    return out


def c_posterisation(img, v, rng):
    niveaux = 12 - v
    pas = 256 // niveaux
    out = (img.astype(np.int32) // pas) * pas + pas // 2
    return np.clip(out, 0, 255).astype(np.uint8)


def c_seuil(img, v, rng):
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bin_ = cv2.threshold(gris, v, 255, cv2.THRESH_BINARY)
    return cv2.cvtColor(bin_, cv2.COLOR_GRAY2BGR)


# --- flou, netteté, texture ---
def c_flou(img, v, rng):
    return cv2.GaussianBlur(img, (0, 0), v / 3)


def c_nettete(img, v, rng):
    flou = cv2.GaussianBlur(img, (0, 0), 3)
    a = v / 40
    return cv2.addWeighted(img, 1 + a, flou, -a, 0)


def c_bruit(img, v, rng):
    bruit = rng.normal(0, v * 0.8, img.shape).astype(np.float32)
    return np.clip(img.astype(np.float32) + bruit, 0, 255).astype(np.uint8)


def c_pixelisation(img, v, rng):
    h, w = img.shape[:2]
    bloc = max(2, v)
    petit = cv2.resize(img, (max(1, w // bloc), max(1, h // bloc)))
    return cv2.resize(petit, (w, h), interpolation=cv2.INTER_NEAREST)


def c_vignette(img, v, rng):
    h, w = img.shape[:2]
    X = cv2.getGaussianKernel(w, w / 1.8)
    Y = cv2.getGaussianKernel(h, h / 1.8)
    masque = Y @ X.T
    masque = masque / masque.max()
    masque = 1 - (v / 100) * (1 - masque)
    return (img.astype(np.float32) * masque[:, :, None]).astype(np.uint8)


def c_lignes_de_scan(img, v, rng):
    out = img.copy()
    out[::3] = (out[::3].astype(np.float32) * (1 - 0.8 * v / 100)).astype(np.uint8)
    return out


def c_contours_rouges(img, v, rng):
    seuil = max(10, 250 - 2 * v)
    gris = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    bords = cv2.dilate(cv2.Canny(gris, seuil, seuil * 2), np.ones((2, 2), np.uint8))
    out = img.copy()
    out[bords > 0] = (0, 0, 255)
    return out


def c_decalage_rgb(img, v, rng):
    b, g, r = cv2.split(img)
    return cv2.merge([np.roll(b, v, axis=1), g, np.roll(r, -v, axis=1)])


def c_glitch(img, v, rng):
    h, w = img.shape[:2]
    out = img.copy()
    for _ in range(v // 4 + 1):
        y = int(rng.integers(0, h))
        hauteur = int(rng.integers(3, max(4, h // 15)))
        decalage = int(rng.integers(-w // 8, w // 8 + 1))
        out[y:y + hauteur] = np.roll(out[y:y + hauteur], decalage, axis=1)
    return out


# (nom, minimum, maximum, valeur neutre, fonction)
CURSEURS = [
    ("Rotation", -180, 180, 0, c_rotation),
    ("Zoom", 0, 100, 0, c_zoom),
    ("Vagues", 0, 60, 0, c_vagues),
    ("Tourbillon", -100, 100, 0, c_tourbillon),
    ("Lentille", 0, 100, 0, c_lentille),
    ("Luminosité", -100, 100, 0, c_luminosite),
    ("Contraste", -100, 100, 0, c_contraste),
    ("Gamma", -100, 100, 0, c_gamma),
    ("Saturation", -100, 100, 0, c_saturation),
    ("Rotation des couleurs", 0, 179, 0, c_teinte),
    ("Rouge", -100, 100, 0, _gain_canal(2)),
    ("Vert", -100, 100, 0, _gain_canal(1)),
    ("Bleu", -100, 100, 0, _gain_canal(0)),
    ("Température (froid / chaud)", -100, 100, 0, c_temperature),
    ("Noir et blanc", 0, 100, 0, c_noir_et_blanc),
    ("Sépia", 0, 100, 0, c_sepia),
    ("Négatif", 0, 100, 0, c_negatif),
    ("Solarisation", 0, 255, 0, c_solarisation),
    ("Posterisation", 0, 10, 0, c_posterisation),
    ("Seuil noir / blanc", 0, 255, 0, c_seuil),
    ("Flou", 0, 50, 0, c_flou),
    ("Netteté", 0, 100, 0, c_nettete),
    ("Bruit", 0, 100, 0, c_bruit),
    ("Pixelisation", 0, 60, 0, c_pixelisation),
    ("Vignette", 0, 100, 0, c_vignette),
    ("Lignes de scan", 0, 100, 0, c_lignes_de_scan),
    ("Contours rouges", 0, 100, 0, c_contours_rouges),
    ("Décalage des couleurs", 0, 40, 0, c_decalage_rgb),
    ("Glitch", 0, 100, 0, c_glitch),
]


def nombre_positions_curseurs():
    """Chaque position non neutre d'un curseur compte comme un effet."""
    return sum(mx - mn for (_, mn, mx, _, _) in CURSEURS)


def nombre_reglages_possibles():
    return nombre_de_combinaisons() * prod(mx - mn + 1 for (_, mn, mx, _, _) in CURSEURS)


def appliquer_curseurs(img, valeurs, graine):
    """Applique tous les curseurs non neutres. Renvoie (image, descriptions)."""
    actifs = []
    for i, ((nom, mn, mx, defaut, fonction), v) in enumerate(zip(CURSEURS, valeurs)):
        if v == defaut:
            continue
        try:
            img = fonction(img, v, np.random.default_rng(graine + i))
            actifs.append(f"{nom} {v}")
        except Exception as erreur:
            print(f"Curseur ignoré ({nom}) : {erreur}")
    return img, actifs


def valeurs_aleatoires(mini=2, maxi=6):
    """Remet tout à zéro puis déplace entre `mini` et `maxi` curseurs au hasard."""
    valeurs = [defaut for (_, _, _, defaut, _) in CURSEURS]
    for i in random.sample(range(len(CURSEURS)), random.randint(mini, maxi)):
        _, mn, mx, defaut, _ = CURSEURS[i]
        v = defaut
        while v == defaut:
            v = random.randint(mn, mx)
        valeurs[i] = v
    return valeurs


# ----------------------------------------------------------------------
# INTERFACE GRAPHIQUE
# ----------------------------------------------------------------------

C = {
    "fond": "#12121a",
    "panneau": "#1b1b27",
    "carte": "#262637",
    "bord": "#34344a",
    "image": "#0e0e14",
    "texte": "#ececf4",
    "texte_doux": "#9393ab",
    "accent": "#7c5cff",
    "accent_survol": "#9a82ff",
    "modifie": "#b9a8ff",
}
POLICE = "Segoe UI"

# Regroupement des curseurs dans le panneau (le fonctionnement ne change pas)
GROUPES = [
    ("Géométrie", ["Rotation", "Zoom", "Vagues", "Tourbillon", "Lentille"]),
    ("Lumière", ["Luminosité", "Contraste", "Gamma"]),
    ("Couleurs", ["Saturation", "Rotation des couleurs", "Rouge", "Vert", "Bleu",
                  "Température (froid / chaud)", "Noir et blanc", "Sépia", "Négatif",
                  "Solarisation", "Posterisation", "Seuil noir / blanc"]),
    ("Flou et texture", ["Flou", "Netteté", "Bruit", "Pixelisation"]),
    ("Effets spéciaux", ["Vignette", "Lignes de scan", "Contours rouges",
                         "Décalage des couleurs", "Glitch"]),
]


def court(texte, n=170):
    return texte if len(texte) <= n else texte[:n - 1] + "…"


def espaces(n):
    return f"{n:,}".replace(",", " ")


class Curseur(tk.Canvas):
    """Curseur dessiné à la main. Double-clic = retour à la valeur neutre."""

    def __init__(self, parent, mini, maxi, defaut, commande, f=1.0):
        super().__init__(parent, width=10, height=int(24 * f), bg=C["panneau"],
                         highlightthickness=0, bd=0, cursor="hand2")
        self.mini, self.maxi, self.defaut = mini, maxi, defaut
        self.valeur = defaut
        self.commande = commande
        self.f = f
        self.bind("<Configure>", lambda e: self.dessiner())
        self.bind("<Button-1>", self._clic)
        self.bind("<B1-Motion>", self._clic)
        self.bind("<Double-Button-1>", self._double_clic)

    def _x(self, v):
        marge = 10 * self.f
        largeur = max(1, self.winfo_width() - 2 * marge)
        return marge + (v - self.mini) / (self.maxi - self.mini) * largeur

    def dessiner(self):
        self.delete("all")
        marge = 10 * self.f
        w, h = self.winfo_width(), self.winfo_height()
        y = h / 2
        x, x0 = self._x(self.valeur), self._x(self.defaut)
        epaisseur = max(2, int(4 * self.f))
        self.create_line(marge, y, w - marge, y, fill=C["bord"],
                         width=epaisseur, capstyle="round")
        self.create_line(x0, y, x, y, fill=C["accent"],
                         width=epaisseur, capstyle="round")
        r = 7 * self.f
        self.create_oval(x - r, y - r, x + r, y + r, fill=C["texte"],
                         outline=C["accent"], width=2)

    def _clic(self, e):
        marge = 10 * self.f
        t = (e.x - marge) / max(1, self.winfo_width() - 2 * marge)
        t = min(1.0, max(0.0, t))
        self.definir(round(self.mini + t * (self.maxi - self.mini)), notifier=True)

    def _double_clic(self, _e):
        self.definir(self.defaut, notifier=True)

    def definir(self, v, notifier=False):
        v = max(self.mini, min(self.maxi, int(v)))
        change = v != self.valeur
        self.valeur = v
        self.dessiner()
        if notifier and change:
            self.commande(v)


class Application:
    def __init__(self, fenetre):
        self.fenetre = fenetre
        self.f = max(1.0, fenetre.winfo_fpixels("1i") / 96)   # écrans haute résolution
        self.original = None
        self.base = None          # original + effets prédéfinis éventuels
        self.resultat = None
        self.pil_original = None
        self.pil_resultat = None
        self.noms_predefinis = []
        self.graine = random.randint(0, 10 ** 6)
        self.tache = None

        n = len(CURSEURS)
        self.valeurs = [d for (_, _, _, d, _) in CURSEURS]
        self.echelles = [None] * n
        self.textes = [None] * n
        self.etiquettes = [None] * n

        self.configurer_fenetre()
        self.creer_styles()
        self.creer_entete()
        self.creer_barre_outils()
        self.creer_barre_info()        # packée en bas avant le corps pour garder sa place
        self.creer_corps()
        self.creer_raccourcis()
        self.maj_info()

    def px(self, n):
        return int(n * self.f)

    # ------------------------------------------------------------------
    # CONSTRUCTION DE L'INTERFACE
    # ------------------------------------------------------------------
    def configurer_fenetre(self):
        fen = self.fenetre
        fen.title("Photo à effets aléatoires")
        fen.configure(bg=C["fond"])
        largeur = min(self.px(1380), fen.winfo_screenwidth() - 60)
        hauteur = min(self.px(840), fen.winfo_screenheight() - 100)
        x = max(0, (fen.winfo_screenwidth() - largeur) // 2)
        y = max(0, (fen.winfo_screenheight() - hauteur) // 2 - 20)
        fen.geometry(f"{largeur}x{hauteur}+{x}+{y}")   # taille fixée : ne bouge plus
        fen.minsize(self.px(1150), self.px(660))

    def creer_styles(self):
        p = self.px
        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TButton", background=C["carte"], foreground=C["texte"],
                     bordercolor=C["carte"], lightcolor=C["carte"],
                     darkcolor=C["carte"], focuscolor=C["carte"], borderwidth=0,
                     padding=(p(14), p(8)), font=(POLICE, 10), relief="flat")
        st.map("TButton",
               background=[("disabled", C["panneau"]), ("pressed", C["bord"]),
                           ("active", C["bord"])],
               foreground=[("disabled", "#5d5d73")])
        st.configure("Accent.TButton", background=C["accent"], foreground="#ffffff",
                     bordercolor=C["accent"], lightcolor=C["accent"],
                     darkcolor=C["accent"], focuscolor=C["accent"],
                     padding=(p(20), p(8)), font=(POLICE, 10, "bold"))
        st.map("Accent.TButton",
               background=[("disabled", "#3a3360"), ("pressed", "#6a4be0"),
                           ("active", C["accent_survol"])],
               foreground=[("disabled", "#8f88b5")])
        st.configure("Sombre.Vertical.TScrollbar", background=C["bord"],
                     troughcolor=C["panneau"], bordercolor=C["panneau"],
                     lightcolor=C["bord"], darkcolor=C["bord"],
                     arrowcolor=C["texte_doux"], relief="flat")
        st.map("Sombre.Vertical.TScrollbar",
               background=[("active", C["texte_doux"])])

    def creer_entete(self):
        p = self.px
        entete = tk.Frame(self.fenetre, bg=C["fond"])
        entete.pack(fill="x", padx=p(24), pady=(p(18), 0))
        tk.Label(entete, text="Photo à effets aléatoires", bg=C["fond"],
                 fg=C["texte"], font=(POLICE, 20, "bold")).pack(anchor="w")
        positions = nombre_positions_curseurs()
        exposant = len(str(nombre_reglages_possibles())) - 1
        tk.Label(entete, bg=C["fond"], fg=C["texte_doux"], font=(POLICE, 9),
                 text=(f"{len(EFFETS)} effets prédéfinis  +  {espaces(positions)} "
                       f"positions de curseurs  =  {espaces(len(EFFETS) + positions)} "
                       f"effets   ·   environ 10^{exposant} réglages possibles")
                 ).pack(anchor="w", pady=(2, 0))

    def creer_barre_outils(self):
        p = self.px
        barre = tk.Frame(self.fenetre, bg=C["fond"])
        barre.pack(fill="x", padx=p(24), pady=(p(14), p(12)))

        ttk.Button(barre, text="Choisir une photo",
                   command=self.choisir_photo).pack(side="left", padx=(0, p(14)))

        self.boutons = [
            ttk.Button(barre, text="Effets aléatoires", style="Accent.TButton",
                       command=self.effets_aleatoires),
            ttk.Button(barre, text="Effets prédéfinis aléatoires",
                       command=self.effets_predefinis),
            ttk.Button(barre, text="Curseurs aléatoires",
                       command=self.curseurs_aleatoires),
        ]
        for b in self.boutons:
            b.pack(side="left", padx=(0, p(8)))

        enregistrer = ttk.Button(barre, text="Enregistrer", command=self.enregistrer)
        enregistrer.pack(side="right")
        reinit = ttk.Button(barre, text="Réinitialiser", command=self.reinitialiser)
        reinit.pack(side="right", padx=(0, p(8)))
        self.boutons += [reinit, enregistrer]
        for b in self.boutons:
            b.state(["disabled"])

    def creer_barre_info(self):
        p = self.px
        barre = tk.Frame(self.fenetre, bg=C["panneau"], height=p(66))
        barre.pack(side="bottom", fill="x", padx=p(24), pady=(0, p(16)))
        barre.pack_propagate(False)           # la hauteur ne dépend jamais du texte
        # width=1 + fill="x" : la largeur ne dépend jamais du texte non plus
        self.info_predefinis = tk.Label(barre, bg=C["panneau"], fg=C["texte"],
                                        anchor="w", width=1, font=(POLICE, 10))
        self.info_predefinis.pack(fill="x", padx=p(14), pady=(p(10), 0))
        self.info_curseurs = tk.Label(barre, bg=C["panneau"], fg=C["texte_doux"],
                                      anchor="w", width=1, font=(POLICE, 10))
        self.info_curseurs.pack(fill="x", padx=p(14), pady=(p(2), 0))

    def creer_corps(self):
        p = self.px
        corps = tk.Frame(self.fenetre, bg=C["fond"])
        corps.pack(fill="both", expand=True, padx=p(24), pady=(0, p(12)))

        # zone des images (s'adapte à la fenêtre, ne la fait jamais changer de taille)
        images = tk.Frame(corps, bg=C["fond"])
        images.pack(side="left", fill="both", expand=True)
        images.columnconfigure(0, weight=1, uniform="img")
        images.columnconfigure(1, weight=1, uniform="img")
        images.rowconfigure(0, weight=1)
        self.canvas_original = self.creer_carte_image(images, 0, "ORIGINAL",
                                                      (0, p(6)))
        self.canvas_resultat = self.creer_carte_image(images, 1, "RÉSULTAT",
                                                      (p(6), 0))

        # panneau de curseurs
        self.panneau = tk.Frame(corps, bg=C["panneau"], width=p(360))
        self.panneau.pack(side="right", fill="y", padx=(p(12), 0))
        self.panneau.pack_propagate(False)
        tk.Label(self.panneau, text="RÉGLAGES", bg=C["panneau"], fg=C["texte"],
                 font=(POLICE, 11, "bold")).pack(anchor="w", padx=p(14),
                                                 pady=(p(12), 0))
        tk.Label(self.panneau, bg=C["panneau"], fg=C["texte_doux"],
                 font=(POLICE, 9), anchor="w", justify="left",
                 text="Tape un nombre dans la case pour plus de précision.\n"
                      "Double-clic sur un curseur : valeur neutre."
                 ).pack(anchor="w", padx=p(14), pady=(p(2), p(8)))

        zone = tk.Frame(self.panneau, bg=C["panneau"])
        zone.pack(fill="both", expand=True)
        self.canvas_curseurs = tk.Canvas(zone, bg=C["panneau"],
                                         highlightthickness=0, bd=0)
        defil = ttk.Scrollbar(zone, orient="vertical", style="Sombre.Vertical.TScrollbar",
                              command=self.canvas_curseurs.yview)
        self.canvas_curseurs.configure(yscrollcommand=defil.set)
        defil.pack(side="right", fill="y")
        self.canvas_curseurs.pack(side="left", fill="both", expand=True)

        interieur = tk.Frame(self.canvas_curseurs, bg=C["panneau"])
        id_interieur = self.canvas_curseurs.create_window((0, 0), window=interieur,
                                                          anchor="nw")
        self.canvas_curseurs.bind(
            "<Configure>",
            lambda e: self.canvas_curseurs.itemconfigure(id_interieur, width=e.width))
        interieur.bind(
            "<Configure>",
            lambda e: self.canvas_curseurs.configure(
                scrollregion=self.canvas_curseurs.bbox("all")))

        noms = [c[0] for c in CURSEURS]
        for titre, liste in GROUPES:
            self.creer_groupe(interieur, titre, [noms.index(nom) for nom in liste])

        self.fenetre.bind_all("<MouseWheel>", self._molette)
        self.fenetre.bind_all("<Button-4>", self._molette)
        self.fenetre.bind_all("<Button-5>", self._molette)

    def creer_carte_image(self, parent, colonne, titre, padx):
        p = self.px
        carte = tk.Frame(parent, bg=C["panneau"])
        carte.grid(row=0, column=colonne, sticky="nsew", padx=padx)
        tk.Label(carte, text=titre, bg=C["panneau"], fg=C["texte_doux"],
                 font=(POLICE, 9, "bold")).pack(anchor="w", padx=p(14), pady=(p(10), p(6)))
        canvas = tk.Canvas(carte, width=10, height=10, bg=C["image"],
                           highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True, padx=p(10), pady=(0, p(10)))
        canvas.bind("<Configure>", lambda e: self.redessiner())
        return canvas

    def creer_groupe(self, parent, titre, indices):
        p = self.px
        groupe = tk.Frame(parent, bg=C["panneau"])
        groupe.pack(fill="x", pady=(p(8), 0))
        entete = tk.Label(groupe, text=f"▾  {titre.upper()}", bg=C["panneau"],
                          fg=C["accent_survol"], font=(POLICE, 9, "bold"),
                          anchor="w", cursor="hand2")
        entete.pack(fill="x", padx=p(14), pady=(0, p(2)))
        contenu = tk.Frame(groupe, bg=C["panneau"])
        contenu.pack(fill="x")

        def basculer(_e=None):
            if contenu.winfo_ismapped():
                contenu.pack_forget()
                entete.config(text=f"▸  {titre.upper()}")
            else:
                contenu.pack(fill="x")
                entete.config(text=f"▾  {titre.upper()}")

        entete.bind("<Button-1>", basculer)
        for i in indices:
            self.creer_ligne(contenu, i)

    def creer_ligne(self, parent, i):
        p = self.px
        nom, mn, mx, defaut, _ = CURSEURS[i]
        ligne = tk.Frame(parent, bg=C["panneau"])
        ligne.pack(fill="x", padx=p(14), pady=(p(4), p(6)))
        haut = tk.Frame(ligne, bg=C["panneau"])
        haut.pack(fill="x")

        etiquette = tk.Label(haut, text=nom, bg=C["panneau"], fg=C["texte"],
                             font=(POLICE, 10), anchor="w")
        etiquette.pack(side="left")
        self.etiquettes[i] = etiquette

        reset = tk.Label(haut, text="↺", bg=C["panneau"], fg=C["texte_doux"],
                         font=(POLICE, 12), cursor="hand2")
        reset.pack(side="right")
        reset.bind("<Button-1>", lambda e, i=i: self.remettre_neutre(i))
        reset.bind("<Enter>", lambda e, w=reset: w.config(fg=C["accent_survol"]))
        reset.bind("<Leave>", lambda e, w=reset: w.config(fg=C["texte_doux"]))

        texte = tk.StringVar(value=str(defaut))
        self.textes[i] = texte
        champ = tk.Entry(haut, textvariable=texte, width=5, justify="center",
                         bg=C["carte"], fg=C["texte"], insertbackground=C["texte"],
                         relief="flat", highlightthickness=1,
                         highlightbackground=C["bord"], highlightcolor=C["accent"],
                         font=(POLICE, 10))
        champ.pack(side="right", padx=(0, p(6)))
        champ.bind("<Return>", lambda e, i=i: self.valider_champ(i, quitter=True))
        champ.bind("<KP_Enter>", lambda e, i=i: self.valider_champ(i, quitter=True))
        champ.bind("<FocusOut>", lambda e, i=i: self.valider_champ(i))
        champ.bind("<Up>", lambda e, i=i: self.pas_clavier(i, 1))
        champ.bind("<Down>", lambda e, i=i: self.pas_clavier(i, -1))
        champ.bind("<Shift-Up>", lambda e, i=i: self.pas_clavier(i, 10))
        champ.bind("<Shift-Down>", lambda e, i=i: self.pas_clavier(i, -10))
        champ.bind("<FocusIn>", lambda e, c=champ: c.after(
            1, lambda: c.selection_range(0, "end")))

        curseur = Curseur(ligne, mn, mx, defaut,
                          lambda v, i=i: self.depuis_curseur(i, v), self.f)
        curseur.pack(fill="x", pady=(p(2), 0))
        self.echelles[i] = curseur

    def creer_raccourcis(self):
        self.fenetre.bind_all("<Control-o>", lambda e: self.choisir_photo())
        self.fenetre.bind_all("<Control-s>", lambda e: self.enregistrer())
        self.fenetre.bind_all("<Control-r>", lambda e: self.effets_aleatoires())

    # ------------------------------------------------------------------
    # DÉFILEMENT À LA MOLETTE (uniquement quand la souris est sur le panneau)
    # ------------------------------------------------------------------
    def _molette(self, event):
        try:
            w = self.fenetre.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        while w is not None:
            if w is self.panneau:
                break
            w = w.master
        else:
            return
        if event.num == 4:
            sens = -1
        elif event.num == 5:
            sens = 1
        else:
            sens = -1 if event.delta > 0 else 1
        self.canvas_curseurs.yview_scroll(sens, "units")

    # ------------------------------------------------------------------
    # VALEURS DES CURSEURS (curseur <-> champ numérique)
    # ------------------------------------------------------------------
    def maj_couleur(self, i):
        defaut = CURSEURS[i][3]
        self.etiquettes[i].config(
            fg=C["modifie"] if self.valeurs[i] != defaut else C["texte"])

    def definir_valeur(self, i, v):
        """Change un curseur par le code (aléatoire, réinitialisation, champ...)."""
        _, mn, mx, _, _ = CURSEURS[i]
        v = max(mn, min(mx, int(v)))
        self.valeurs[i] = v
        self.echelles[i].definir(v)
        self.textes[i].set(str(v))
        self.maj_couleur(i)

    def depuis_curseur(self, i, v):
        self.valeurs[i] = v
        self.textes[i].set(str(v))
        self.maj_couleur(i)
        self.planifier_rendu()

    def valider_champ(self, i, quitter=False):
        try:
            v = int(round(float(self.textes[i].get().replace(",", ".").strip())))
        except ValueError:
            v = self.valeurs[i]               # texte invalide : on remet l'ancienne valeur
        self.definir_valeur(i, v)
        self.planifier_rendu()
        if quitter:
            self.fenetre.focus_set()

    def pas_clavier(self, i, delta):
        self.valider_champ(i)
        self.definir_valeur(i, self.valeurs[i] + delta)
        self.planifier_rendu()
        return "break"

    def remettre_neutre(self, i):
        self.definir_valeur(i, CURSEURS[i][3])
        self.planifier_rendu()

    # ------------------------------------------------------------------
    # ACTIONS (le fonctionnement est identique à la version précédente)
    # ------------------------------------------------------------------
    def choisir_photo(self):
        chemin = filedialog.askopenfilename(
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if not chemin:
            return
        img = cv2.imdecode(np.fromfile(chemin, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            messagebox.showerror("Erreur", "Impossible de lire cette image.")
            return
        h, w = img.shape[:2]
        echelle = TAILLE_MAX / max(h, w)
        if echelle < 1:
            img = cv2.resize(img, (int(w * echelle), int(h * echelle)))
        self.original = img
        self.base = img
        self.noms_predefinis = []
        self.pil_original = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        for b in self.boutons:
            b.state(["!disabled"])
        self.rendre()
        self.redessiner()

    def effets_predefinis(self):
        """Effets prédéfinis aléatoires + un léger mélange de curseurs (1 à 3)."""
        if self.original is None:
            return
        self.base, self.noms_predefinis = appliquer_chaine(self.original)
        self.graine = random.randint(0, 10 ** 6)
        for i, v in enumerate(valeurs_aleatoires(1, 3)):
            self.definir_valeur(i, v)
        self.rendre()

    def curseurs_aleatoires(self):
        if self.original is None:
            return
        self.graine = random.randint(0, 10 ** 6)
        for i, v in enumerate(valeurs_aleatoires()):
            self.definir_valeur(i, v)
        self.rendre()

    def effets_aleatoires(self):
        """Surprise maximum : 3 à 6 effets prédéfinis enchaînés + 5 à 10 curseurs."""
        if self.original is None:
            return
        self.base, self.noms_predefinis = appliquer_chaine(
            self.original, random.randint(3, MAX_CHAINE))
        self.graine = random.randint(0, 10 ** 6)
        for i, v in enumerate(valeurs_aleatoires(5, 10)):
            self.definir_valeur(i, v)
        self.rendre()

    def reinitialiser(self):
        if self.original is None:
            return
        self.base = self.original
        self.noms_predefinis = []
        for i, (_, _, _, defaut, _) in enumerate(CURSEURS):
            self.definir_valeur(i, defaut)
        self.rendre()

    def planifier_rendu(self):
        """Évite de recalculer à chaque pixel de déplacement du curseur."""
        if self.original is None:
            return
        if self.tache is not None:
            self.fenetre.after_cancel(self.tache)
        self.tache = self.fenetre.after(70, self.rendre)

    def rendre(self):
        self.tache = None
        if self.original is None:
            return
        self.resultat, actifs = appliquer_curseurs(self.base, self.valeurs, self.graine)
        self.pil_resultat = Image.fromarray(cv2.cvtColor(self.resultat, cv2.COLOR_BGR2RGB))
        self.dessiner_image(self.canvas_resultat, self.pil_resultat,
                            "Le résultat apparaîtra ici")
        self.maj_info(actifs)

    def maj_info(self, actifs=None):
        if self.original is None:
            self.info_predefinis.config(text="Choisis une photo pour commencer.")
            self.info_curseurs.config(text="Raccourcis :  Ctrl+O ouvrir   ·   "
                                           "Ctrl+R effets aléatoires   ·   Ctrl+S enregistrer")
            return
        pre = " → ".join(self.noms_predefinis) if self.noms_predefinis else "aucun"
        cur = ", ".join(actifs) if actifs else "aucun"
        self.info_predefinis.config(text=court(f"Effets prédéfinis :  {pre}"))
        self.info_curseurs.config(text=court(f"Curseurs actifs :  {cur}"))

    # ------------------------------------------------------------------
    # AFFICHAGE DES IMAGES
    # ------------------------------------------------------------------
    def redessiner(self):
        self.dessiner_image(self.canvas_original, self.pil_original,
                            "Aucune photo\n\nClique sur « Choisir une photo »  (Ctrl+O)")
        self.dessiner_image(self.canvas_resultat, self.pil_resultat,
                            "Le résultat apparaîtra ici")

    def dessiner_image(self, canvas, pil, texte_vide):
        canvas.delete("all")
        cw, ch = canvas.winfo_width(), canvas.winfo_height()
        if cw < 20 or ch < 20:
            return
        if pil is None:
            canvas.create_text(cw / 2, ch / 2, text=texte_vide, fill=C["texte_doux"],
                               font=(POLICE, 11), justify="center")
            return
        w, h = pil.size
        marge = self.px(8)
        e = min((cw - 2 * marge) / w, (ch - 2 * marge) / h)
        nouvelle = (max(1, int(w * e)), max(1, int(h * e)))
        photo = ImageTk.PhotoImage(pil.resize(nouvelle, Image.BILINEAR))
        canvas.create_image(cw / 2, ch / 2, image=photo)
        canvas.image = photo                  # évite que l'image disparaisse

    def enregistrer(self):
        if self.resultat is None:
            return
        chemin = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if not chemin:
            return
        ok, tampon = cv2.imencode("." + chemin.rsplit(".", 1)[-1], self.resultat)
        if ok:
            tampon.tofile(chemin)


if __name__ == "__main__":
    try:                                       # image nette sur les écrans Windows HD
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    racine = tk.Tk()
    Application(racine)
    racine.mainloop()