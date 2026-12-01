from __future__ import annotations

import cv2
import numpy as np
from sklearn.cluster import KMeans


COLOR_MAP = {
    "white": (255, 255, 255), "black": (20, 20, 20), "red": (220, 45, 45),
    "blue": (55, 95, 170), "green": (70, 140, 75), "yellow": (240, 200, 55),
    "orange": (235, 130, 45), "purple": (125, 70, 150), "pink": (225, 130, 160),
    "brown": (125, 85, 55), "grey": (135, 135, 135), "gray": (135, 135, 135),
    "navy": (30, 55, 95), "cream": (245, 235, 205), "maroon": (125, 35, 45),
    "olive": (125, 125, 65), "teal": (40, 145, 145),
}


def _resize(image):
    height, width = image.shape[:2]
    scale = min(1.0, 800.0 / max(height, width))
    return cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def _dominant_colors(image, k=3):
    pixels = image.reshape(-1, 3)
    pixels = pixels[np.any(pixels > 5, axis=1)]
    if not len(pixels):
        return [(0, 0, 0)] * k
    sample_size = min(5000, len(pixels))
    pixels = pixels[np.linspace(0, len(pixels) - 1, sample_size).astype(int)]
    kmeans = KMeans(n_clusters=min(k, len(pixels)), random_state=42, n_init=5)
    kmeans.fit(pixels)
    colors = [tuple(int(v) for v in center) for center in kmeans.cluster_centers_]
    return sorted(colors, key=lambda rgb: sum(rgb), reverse=True)


def analyze_user_photo(image_path):
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Could not decode the uploaded image")
    image = _resize(image)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hue, saturation, value = cv2.split(hsv)
    skin_mask = (
        (hue >= 0) & (hue <= 25)
        & (saturation >= 25) & (saturation <= 170)
        & (value >= 60)
    )
    skin_pixels = image[skin_mask]
    if len(skin_pixels):
        rgb = cv2.cvtColor(skin_pixels.reshape(-1, 1, 3), cv2.COLOR_BGR2RGB).reshape(-1, 3)
        mean_brightness = float(rgb.mean(axis=1).mean())
        skin_tone = "fair" if mean_brightness > 205 else "medium" if mean_brightness > 145 else "dark"
    else:
        skin_tone = "medium"

    dominant = _dominant_colors(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), k=3)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        x, y, width, height = cv2.boundingRect(largest)
    else:
        height, width = image.shape[:2]
    body_ratio = round(float(height / max(width, 1)), 2)
    estimated_build = "slim" if body_ratio > 2.5 else "broad" if body_ratio < 1.55 else "regular"
    return {
        "dominant_colors": dominant,
        "skin_tone": skin_tone,
        "body_ratio": body_ratio,
        "estimated_build": estimated_build,
    }


def analyze_clothing_photo(image_path):
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Could not decode the uploaded clothing image")
    image = _resize(image)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mask = np.zeros(rgb.shape[:2], np.uint8)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    height, width = rgb.shape[:2]
    rect = (max(1, width // 20), max(1, height // 20),
            max(1, width - width // 10), max(1, height - height // 10))
    cv2.grabCut(rgb, mask, rect, bg_model, fg_model, 2, cv2.GC_INIT_WITH_RECT)
    foreground = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), True, False)
    clothing_pixels = rgb[foreground]
    if len(clothing_pixels) < 100:
        clothing_pixels = rgb.reshape(-1, 3)
    dominant = _dominant_colors(clothing_pixels.reshape(-1, 1, 3).reshape(-1, 3).reshape(-1, 3), k=5)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _, binary = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        x, y, width_box, height_box = cv2.boundingRect(max(contours, key=cv2.contourArea))
        ratio = height_box / max(width_box, 1)
    else:
        ratio = 1.5
    if ratio > 1.8:
        estimated_type = "trousers or kurta"
    elif ratio < 0.8:
        estimated_type = "top or shirt"
    else:
        estimated_type = "jacket or blazer"

    color_names = []
    for rgb_value in dominant:
        nearest_name = min(COLOR_MAP, key=lambda name: sum((rgb_value[i] - COLOR_MAP[name][i]) ** 2 for i in range(3)))
        if nearest_name not in color_names:
            color_names.append(nearest_name)
    return {"dominant_colors": dominant, "estimated_type": estimated_type, "color_names": color_names}


def calculate_fit_score(user_data, product, user_entered_size):
    sizes = sorted(product.sizes, key=lambda size: ["XS", "S", "M", "L", "XL", "XXL"].index(size.size_label) if size.size_label in ["XS", "S", "M", "L", "XL", "XXL"] else 99)
    available = [size for size in sizes if size.stock_qty > 0]
    labels = [size.size_label.upper() for size in available]
    wanted = (user_entered_size or "").strip().upper()
    if wanted in labels:
        score = 95.0
    else:
        order = ["XS", "S", "M", "L", "XL", "XXL"]
        if wanted in order and available:
            wanted_index = order.index(wanted)
            nearest = min((order.index(s.size_label) for s in available if s.size_label in order), key=lambda index: abs(index - wanted_index), default=None)
            score = 70.0 if nearest is not None else 30.0
        else:
            score = 30.0
    build = user_data.get("estimated_build", "regular")
    fabric = f"{product.fabric} {product.material_composition}".lower()
    if build == "broad" and "stretch" in fabric:
        score += 10
    elif build == "slim" and "linen" in fabric:
        score -= 5
    return round(max(0.0, min(100.0, score)), 1)


def calculate_color_match(user_colors, product_color_string):
    if not user_colors:
        return 50.0
    product_name = (product_color_string or "").strip().lower()
    product_rgb = COLOR_MAP.get(product_name)
    if product_rgb is None:
        product_rgb = (128, 128, 128)
    distances = [sum((color[i] - product_rgb[i]) ** 2 for i in range(3)) ** 0.5 for color in user_colors]
    minimum = min(distances)
    return round(max(0.0, min(100.0, 100.0 * (1.0 - minimum / 441.0))), 1)


def find_similar_products(clothing_data, products_list):
    ranked = []
    for product in products_list:
        category = product.category.lower()
        garment_type = clothing_data["estimated_type"].lower()
        type_score = 30 if (("top" in garment_type or "shirt" in garment_type) and "shirt" in category) else 20
        if "trouser" in garment_type and "trou" in category:
            type_score = 30
        if "jacket" in garment_type and "jacket" in category:
            type_score = 30
        product_names = [color.color_name.lower() for color in product.colors]
        color_score = 70 if set(product_names).intersection(set(clothing_data["color_names"])) else 20
        ranked.append((product, float(type_score + color_score)))
    return sorted(ranked, key=lambda item: item[1], reverse=True)[:5]


def generate_recommendations(fit_score, color_match_score, user_size, product):
    recommendations = []
    if fit_score > 80:
        recommendations.append("Great fit for your build.")
    elif fit_score >= 60:
        recommendations.append("Good fit. Consider sizing up for comfort.")
    else:
        recommendations.append("This size may not be ideal. Check the size chart.")
    if color_match_score > 80:
        recommendations.append("This color complements your complexion well.")
    elif color_match_score >= 50:
        recommendations.append("Decent color match.")
    else:
        recommendations.append("This color may contrast strongly with your complexion.")
    return recommendations
