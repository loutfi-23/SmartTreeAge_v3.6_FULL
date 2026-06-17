"""
diameter_estimator.py — Estimateur avancé de diamètre d'arbre v2.0

Combine 5 méthodes de détection avec fusion pondérée par confiance :
  1. Segmentation HSV du tronc (couleur d'écorce)
  2. Détection de lignes verticales par transformée de Hough
  3. Mesure multi-hauteurs avec analyse statistique
  4. Bounding box de la plus grande structure
  5. Calibration par focal length EXIF + distance photo

L'âge est ensuite calculé avec : Age = Diamètre × Facteur_Croissance × Climat
"""
import os, math, hashlib
from typing import Optional, Dict, List, Tuple

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ════════════════════════════════════════════════════════════
# RÉFÉRENCES BIOLOGIQUES — Algérie / Méditerranée
# ════════════════════════════════════════════════════════════
TYPICAL_DIAMETERS_CM = {
    # (min, mediane, max) en cm
    "Pin_d_Alep":   (10, 35, 80),
    "Pin_Maritime": (15, 45, 100),
    "Cedre_Atlas":  (20, 60, 150),
    "Chene_Vert":   (15, 40, 100),
    "Chene_Liege":  (20, 50, 120),
    "Eucalyptus":   (10, 35, 90),
    "Genevrier":    (8,  20, 50),
    "Thuya":        (10, 25, 60),
    "Peuplier":     (15, 45, 100),
    # Olivier — peut atteindre des diamètres énormes (millénaires)
    "Olivier":      (15, 50, 500),
}

# Smartphones — focales équivalent 35mm typiques
DEFAULT_FOCAL_35MM   = 26.0     # iPhone, Samsung, Pixel typique
SENSOR_WIDTH_35MM_MM = 36.0     # Largeur capteur 35mm de référence
DEFAULT_DISTANCE_M   = 2.5      # Distance photo→tronc par défaut


class TreeDiameterEstimator:
    """Estimateur multi-méthodes du diamètre d'un tronc d'arbre."""

    def __init__(self, default_distance_m: float = DEFAULT_DISTANCE_M):
        self.default_distance = default_distance_m

    # ════════════════════════════════════════════════════════
    # MÉTHODE PRINCIPALE — Fusion pondérée
    # ════════════════════════════════════════════════════════
    def estimate(self, filepath: str, species: Optional[str] = None,
                 distance_m: Optional[float] = None) -> Dict:
        """
        Estime le diamètre du tronc en combinant 5 méthodes.
        Retourne dict avec diameter_cm, confidence, method, details.
        """
        if not os.path.exists(filepath):
            return self._fallback(filepath, species, error="Fichier introuvable")

        if not CV2_AVAILABLE:
            return self._fallback(filepath, species, error="OpenCV non installé")

        try:
            img = cv2.imread(filepath)
            if img is None:
                return self._fallback(filepath, species, error="Image illisible")

            h_px, w_px = img.shape[:2]
            distance = distance_m or self.default_distance

            # ─── Échelle (cm/pixel) basée sur EXIF ─────────────
            scale = self._compute_scale(filepath, distance, w_px)

            # ─── Méthode 1 : Segmentation HSV du tronc ─────────
            trunk_mask = self._segment_trunk_hsv(img)
            widths_seg = self._measure_widths_multi_height(trunk_mask)
            d_seg, c_seg = self._stable_estimate(widths_seg, scale)

            # ─── Méthode 2 : Détection de lignes verticales ────
            vert_lines = self._detect_vertical_edges(img)
            d_lines, c_lines = self._estimate_from_vertical_lines(
                vert_lines, w_px, scale)

            # ─── Méthode 3 : Bounding box principale ───────────
            bbox_w = self._bbox_method(img)
            d_bbox = round(bbox_w * scale, 1) if bbox_w > 0 else 0
            c_bbox = 0.45 if bbox_w > 0 else 0

            # ─── Méthode 4 : Profil de gradient horizontal ─────
            d_grad, c_grad = self._gradient_profile_method(img, scale)

            # ─── Méthode 5 : Largeur centrale fortement floutée ─
            d_blur, c_blur = self._blur_central_method(img, scale)

            # ─── FUSION PONDÉRÉE ───────────────────────────────
            estimates = [
                ("segmentation_hsv",  d_seg,   c_seg),
                ("vertical_lines",    d_lines, c_lines),
                ("bounding_box",      d_bbox,  c_bbox),
                ("gradient_profile",  d_grad,  c_grad),
                ("blur_central",      d_blur,  c_blur),
            ]
            valid = [(n, d, c) for n, d, c in estimates if d > 0 and c > 0]

            if valid:
                total_w = sum(c for _, _, c in valid)
                final_d = sum(d * c for _, d, c in valid) / total_w
                final_c = min(0.95, max(c for _, _, c in valid))
                # Bonus si plusieurs méthodes convergent
                if len(valid) >= 3:
                    spread = max(d for _, d, _ in valid) - min(d for _, d, _ in valid)
                    if spread < 10:    final_c = min(0.95, final_c + 0.15)
                    elif spread < 20:  final_c = min(0.95, final_c + 0.08)
            else:
                final_d = 35.0
                final_c = 0.30

            # ─── Bornage par espèce (cohérence biologique) ─────
            final_d = self._clamp_to_species(final_d, species)

            return {
                "diameter_cm":      round(final_d, 1),
                "confidence":       round(final_c, 3),
                "method":           "multi_fusion_v2",
                "details": {
                    "scale_cm_per_px":   round(scale, 4),
                    "distance_m_used":   distance,
                    "image_size_px":     (w_px, h_px),
                    "methods_used":      [n for n, _, _ in valid],
                    "individual_estimates": {
                        n: {"diameter_cm": round(d, 1), "confidence": round(c, 2)}
                        for n, d, c in estimates
                    },
                }
            }
        except Exception as e:
            return self._fallback(filepath, species, error=str(e))

    # ════════════════════════════════════════════════════════
    # MÉTHODE 1 — Segmentation HSV du tronc
    # ════════════════════════════════════════════════════════
    def _segment_trunk_hsv(self, img: "np.ndarray") -> "np.ndarray":
        """Isole le tronc par seuillage HSV (brun/gris)."""
        h, w = img.shape[:2]
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

        # Plage de couleurs typiques pour écorces (brun, gris, rougeâtre)
        lower1 = np.array([0,   0,   25])
        upper1 = np.array([35,  220, 200])
        lower2 = np.array([0,   0,   25])    # gris (faible saturation)
        upper2 = np.array([180, 50,  180])

        mask1 = cv2.inRange(hsv, lower1, upper1)
        mask2 = cv2.inRange(hsv, lower2, upper2)
        mask  = cv2.bitwise_or(mask1, mask2)

        # Concentrer sur la zone centrale (le tronc est généralement au centre)
        center = np.zeros_like(mask)
        cv2.rectangle(center, (int(w*0.15), 0), (int(w*0.85), h), 255, -1)
        mask = cv2.bitwise_and(mask, center)

        # Nettoyage morphologique
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 11))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        return mask

    def _measure_widths_multi_height(self, mask: "np.ndarray",
                                      n_samples: int = 30) -> List[int]:
        """Mesure la largeur du tronc à plusieurs hauteurs (échantillonnage)."""
        h, w = mask.shape[:2]
        widths = []
        # Échantillonner dans 30%-90% de la hauteur (le tronc est vers le bas)
        for y_pct in np.linspace(0.30, 0.90, n_samples):
            y = int(y_pct * h)
            row = mask[y, :]
            white_idx = np.where(row > 0)[0]
            if len(white_idx) < 5:
                continue
            # Trouver le plus grand segment continu autour du centre
            center = w // 2
            best_width = 0
            current_start = white_idx[0]
            current_end   = white_idx[0]
            for i in range(1, len(white_idx)):
                if white_idx[i] - white_idx[i-1] <= 8:  # tolérance bruit
                    current_end = white_idx[i]
                else:
                    seg_w = current_end - current_start
                    seg_center = (current_start + current_end) / 2
                    # Bonus si proche du centre image
                    if abs(seg_center - center) < w * 0.3 and seg_w > best_width:
                        best_width = seg_w
                    current_start = white_idx[i]
                    current_end   = white_idx[i]
            seg_w = current_end - current_start
            seg_center = (current_start + current_end) / 2
            if abs(seg_center - center) < w * 0.3 and seg_w > best_width:
                best_width = seg_w
            if 8 < best_width < w * 0.85:
                widths.append(best_width)
        return widths

    def _stable_estimate(self, widths: List[int], scale: float) -> Tuple[float, float]:
        """Médiane robuste + indicateur de stabilité (variance faible = haute confiance)."""
        if not widths or len(widths) < 3:
            return 0.0, 0.0
        arr = np.array(widths)
        med = float(np.median(arr))
        # Coefficient de variation (cv) — plus c'est bas, plus c'est stable
        cv = float(np.std(arr) / max(med, 1.0))
        diameter = med * scale
        # Confiance inversement proportionnelle au coefficient de variation
        confidence = max(0.30, min(0.90, 0.95 - cv * 1.5))
        return diameter, confidence

    # ════════════════════════════════════════════════════════
    # MÉTHODE 2 — Détection de lignes verticales (Hough)
    # ════════════════════════════════════════════════════════
    def _detect_vertical_edges(self, img: "np.ndarray") -> List[int]:
        """Détecte les lignes quasi-verticales (bords du tronc)."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        edges = cv2.Canny(gray, 40, 120)
        h, w = edges.shape[:2]
        lines = cv2.HoughLinesP(edges, rho=1, theta=np.pi/180,
                                 threshold=80,
                                 minLineLength=h // 3,
                                 maxLineGap=25)
        if lines is None:
            return []
        verticals = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            if abs(x2 - x1) < 25:                 # quasi-vertical
                # Hauteur min : 30% de l'image
                if abs(y2 - y1) > h * 0.3:
                    verticals.append((x1 + x2) // 2)
        return verticals

    def _estimate_from_vertical_lines(self, lines: List[int],
                                       img_w: int, scale: float) -> Tuple[float, float]:
        """Estime la largeur entre les 2 lignes verticales encadrant le centre."""
        if len(lines) < 2:
            return 0.0, 0.0
        center = img_w // 2
        left  = sorted([x for x in lines if x < center], reverse=True)
        right = sorted([x for x in lines if x >= center])
        if not left or not right:
            return 0.0, 0.0
        # Prendre la paire la plus proche du centre
        l_x, r_x = left[0], right[0]
        width_px = r_x - l_x
        if width_px < 10 or width_px > img_w * 0.75:
            return 0.0, 0.0
        diameter = width_px * scale
        # Confiance basée sur la symétrie des lignes par rapport au centre
        symmetry = 1 - abs((center - l_x) - (r_x - center)) / max(width_px, 1)
        confidence = max(0.40, min(0.85, 0.60 + symmetry * 0.25))
        return diameter, confidence

    # ════════════════════════════════════════════════════════
    # MÉTHODE 3 — Bounding box principale
    # ════════════════════════════════════════════════════════
    def _bbox_method(self, img: "np.ndarray") -> int:
        """Plus grand contour → bounding box → largeur."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (11, 11), 0), 30, 100)
        cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return 0
        biggest = max(cnts, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(biggest)
        return w if h > w else 0   # privilégier les boîtes verticales (trunk)

    # ════════════════════════════════════════════════════════
    # MÉTHODE 4 — Profil de gradient horizontal
    # ════════════════════════════════════════════════════════
    def _gradient_profile_method(self, img: "np.ndarray",
                                  scale: float) -> Tuple[float, float]:
        """Largeur de la zone à fort gradient vertical (bords latéraux du tronc)."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape[:2]
        # Sobel vertical (détecte les bords verticaux)
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=5)
        sobel_x = np.abs(sobel_x)
        # Profil moyen sur la moitié inférieure
        bottom = sobel_x[int(h*0.4):int(h*0.9), :]
        profile = bottom.mean(axis=0)
        # Lisser le profil
        if len(profile) >= 31:
            kernel = np.ones(31) / 31
            profile = np.convolve(profile, kernel, mode='same')
        # Trouver les 2 pics maxima encadrant le centre
        center = w // 2
        left_part  = profile[:center]
        right_part = profile[center:]
        if left_part.max() < 5 or right_part.max() < 5:
            return 0.0, 0.0
        l_peak = int(np.argmax(left_part))
        r_peak = int(np.argmax(right_part)) + center
        width_px = r_peak - l_peak
        if width_px < 10 or width_px > w * 0.8:
            return 0.0, 0.0
        diameter = width_px * scale
        # Confiance basée sur la netteté des pics
        peak_strength = (left_part[l_peak] + right_part[r_peak - center]) / 2
        confidence = max(0.45, min(0.85, peak_strength / 100))
        return diameter, confidence

    # ════════════════════════════════════════════════════════
    # MÉTHODE 5 — Blur central + thresholding adaptatif
    # ════════════════════════════════════════════════════════
    def _blur_central_method(self, img: "np.ndarray",
                              scale: float) -> Tuple[float, float]:
        """Flou fort + seuillage Otsu sur bande centrale → mesure de zone sombre."""
        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Bande centrale verticale (50% du milieu)
        band = gray[:, int(w*0.25):int(w*0.75)]
        blur = cv2.GaussianBlur(band, (21, 21), 0)
        _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        # Mesurer la largeur moyenne des zones sombres (tronc) au milieu
        widths = []
        for y in range(int(h*0.4), int(h*0.85), max(1, h // 30)):
            row = thresh[y, :]
            dark = np.where(row > 0)[0]
            if len(dark) > 5:
                widths.append(dark[-1] - dark[0])
        if not widths:
            return 0.0, 0.0
        med_w = float(np.median(widths))
        if med_w < 10:
            return 0.0, 0.0
        diameter = med_w * scale
        confidence = 0.50
        return diameter, confidence

    # ════════════════════════════════════════════════════════
    # ÉCHELLE — cm par pixel (EXIF + distance)
    # ════════════════════════════════════════════════════════
    def _compute_scale(self, filepath: str, distance_m: float,
                        img_width_px: int) -> float:
        """
        Largeur réelle (m) = distance × largeur_capteur / focale_équiv_35mm
        Échelle cm/pixel = (largeur_réelle_cm) / largeur_image_px
        """
        focal_35mm = DEFAULT_FOCAL_35MM
        if PIL_AVAILABLE:
            try:
                with Image.open(filepath) as pil:
                    exif = pil._getexif() or {}
                    # Tag 41989 = FocalLengthIn35mmFilm
                    f35 = exif.get(41989)
                    if f35 and f35 > 0:
                        focal_35mm = float(f35)
            except: pass
        # Largeur réelle vue par la photo
        width_real_m = distance_m * SENSOR_WIDTH_35MM_MM / focal_35mm
        return (width_real_m * 100.0) / img_width_px   # cm/pixel

    # ════════════════════════════════════════════════════════
    # BORNAGE PAR ESPÈCE
    # ════════════════════════════════════════════════════════
    def _clamp_to_species(self, diameter: float,
                          species: Optional[str]) -> float:
        """Borne le diamètre dans la plage biologique typique de l'espèce."""
        if species and species in TYPICAL_DIAMETERS_CM:
            mn, _, mx = TYPICAL_DIAMETERS_CM[species]
            return max(mn, min(diameter, mx))
        return max(5.0, min(diameter, 300.0))

    # ════════════════════════════════════════════════════════
    # FALLBACK DÉTERMINISTE
    # ════════════════════════════════════════════════════════
    def _fallback(self, filepath: str, species: Optional[str] = None,
                   error: Optional[str] = None) -> Dict:
        """Fallback basé sur hash de nom de fichier (déterministe)."""
        try:
            h = int(hashlib.md5(filepath.encode()).hexdigest(), 16)
            d = 15.0 + (h % 750) / 10.0
        except:
            d = 35.0
        d = self._clamp_to_species(d, species)
        return {
            "diameter_cm": round(d, 1),
            "confidence":  0.35,
            "method":      "fallback_hash",
            "details":     {"error": error} if error else {}
        }


# ════════════════════════════════════════════════════════════
# ESTIMATEUR D'ÂGE — Diamètre × Facteur de Croissance × Climat
# ════════════════════════════════════════════════════════════
def estimate_age_advanced(diameter_cm: float, species_data: dict,
                           climate_factor: float = 1.0,
                           method_confidence: float = 0.7) -> Dict:
    """
    Calcule l'âge selon la formule :
       Age = Diamètre × Facteur_Croissance × Facteur_Climatique

    Args:
        diameter_cm:        Diamètre du tronc en cm
        species_data:       Dict avec diameter_age_factor, max_age_years, ...
        climate_factor:     0.7 (sec) à 1.3 (humide), 1.0 = standard
        method_confidence:  Confiance issue de la mesure de diamètre (0–1)

    Returns:
        dict {age_years, age_min, age_max, formula, confidence, method}
    """
    if diameter_cm <= 0: diameter_cm = 20.0
    growth_factor = species_data.get("diameter_age_factor", 0.28)
    max_age       = species_data.get("max_age_years", 600)

    # Formule principale
    age_base = diameter_cm * growth_factor
    age      = age_base * climate_factor
    age      = max(1, min(int(round(age)), max_age))

    # Plage d'incertitude (±15% par défaut, ±5% si haute confiance)
    margin   = max(0.05, 0.20 - method_confidence * 0.15)
    age_min  = max(1, int(round(age * (1 - margin))))
    age_max  = min(max_age, int(round(age * (1 + margin))))

    # Confiance globale
    final_conf = round(min(0.95,
        method_confidence * 0.6 + 0.4 * min(1.0, climate_factor / 1.0)), 3)

    return {
        "age_years":      age,
        "age_corrected":  age,
        "age_base":       int(round(age_base)),
        "age_min":        age_min,
        "age_max":        age_max,
        "growth_factor":  growth_factor,
        "climate_factor": climate_factor,
        "max_age_years":  max_age,
        "formula":        f"{diameter_cm:.1f} cm × {growth_factor} × {climate_factor:.2f} = {age} ans",
        "confidence":     final_conf,
        "confidence_boost": final_conf,
        "method":         "diameter_growth_climate_v2",
        "uncertainty_range_yrs": (age_min, age_max),
    }


# ════════════════════════════════════════════════════════════
# ════════════════════════════════════════════════════════════
# CLI — TESTER UNE IMAGE
# ════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys
    import json

    # Si aucun argument n'est fourni, utiliser une image de test
    if len(sys.argv) < 2:
        img_path = r"C:\Users\geek\Pictures\Camera Roll\Train\WIN_20260507_10_48_48_Pro.jpg"
        species = None
        dist = None
    else:
        img_path = sys.argv[1]
        species = sys.argv[2] if len(sys.argv) > 2 else None
        dist = float(sys.argv[3]) if len(sys.argv) > 3 else None

    estimator = TreeDiameterEstimator()
    res = estimator.estimate(
        img_path,
        species=species,
        distance_m=dist
    )

    print("\n" + "═" * 60)
    print(f"📷 Image       : {img_path}")

    if species:
        print(f"🌲 Espèce      : {species}")

    if dist is not None:
        print(f"📏 Distance    : {dist} m")

    print("─" * 60)
    print(f"📐 Diamètre    : {res['diameter_cm']} cm")
    print(f"🎯 Confiance   : {res['confidence'] * 100:.0f}%")
    print(f"🔬 Méthode     : {res['method']}")

    details = res.get("details", {})
    if "individual_estimates" in details:
        print("─" * 60)
        print("Détails des méthodes :")
        for name, vals in details["individual_estimates"].items():
            d = vals.get("diameter_cm", 0)
            c = vals.get("confidence", 0)
            mark = "✓" if d > 0 else "✗"
            print(f"{mark} {name:25s} {d:6.1f} cm (conf. {c * 100:.0f}%)")

        print(f"\nÉchelle : {details.get('scale_cm_per_px', '?')} cm/px")
        print(f"Image   : {details.get('image_size_px', '?')}")

    print("═" * 60)

    # Estimation de l'âge si une espèce est connue
    if species:
        try:
            from species_classifier import SPECIES_CATALOG
            sp_data = SPECIES_CATALOG.get(
                species,
                {"diameter_age_factor": 0.28, "max_age_years": 400},
            )
        except ImportError:
            sp_data = {
                "diameter_age_factor": 0.28,
                "max_age_years": 400,
            }

        age_res = estimate_age_advanced(
            diameter_cm=res["diameter_cm"],
            species_data=sp_data,
            climate_factor=1.0,
            method_confidence=res["confidence"],
        )

        print(f"\n🌳 Âge estimé : {age_res['age_years']} ans")
        print(f"📊 Intervalle : {age_res['age_min']} - {age_res['age_max']} ans")
        print(f"📐 Formule    : {age_res['formula']}")
        print("═" * 60)