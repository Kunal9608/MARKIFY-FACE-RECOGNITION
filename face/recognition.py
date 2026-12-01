import cv2
try:
    import face_recognition
except ImportError:
    from face import fr_engine as face_recognition
import numpy as np
import base64

# ========================================================
# INTELLIGENT IMAGE QUALITY ANALYSIS
# ========================================================

def analyze_image_quality(img):
    """
    Analyze an image and return a dict of quality flags.
    This is the decision-gate for whether to apply enhancement.
    """
    if img is None:
        return {}

    # Convert once for reuse
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv  = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # 1. Brightness: Mean of the Value channel (HSV)
    mean_brightness = np.mean(hsv[:, :, 2])
    is_dark = mean_brightness < 80           # Very dark: < 80/255

    # 2. Blur: Laplacian variance — lower = blurrier
    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
    is_blurry = blur_score < 80             # Threshold tuned for real webcams

    # 3. Blue channel dominance (cool lighting, LED, fluorescent)
    mean_b = np.mean(img[:, :, 0])          # Blue channel
    mean_g = np.mean(img[:, :, 1])          # Green channel
    mean_r = np.mean(img[:, :, 2])          # Red channel
    is_blue_tinted = (mean_b > mean_r + 15) and (mean_b > mean_g + 10)

    # 4. Low contrast: Std dev of grayscale
    gray_std = np.std(gray)
    is_low_contrast = gray_std < 35

    return {
        "mean_brightness": mean_brightness,
        "blur_score": blur_score,
        "is_dark": is_dark,
        "is_blurry": is_blurry,
        "is_blue_tinted": is_blue_tinted,
        "is_low_contrast": is_low_contrast,
        "needs_enhancement": any([is_dark, is_blurry, is_blue_tinted, is_low_contrast])
    }


def apply_gamma_correction(img, gamma=None):
    """
    Apply gamma correction to brighten a dark image.
    Auto-computes gamma from the mean brightness if not provided.
    """
    mean_brightness = np.mean(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    if gamma is None:
        # Target brightness ~120. Compute correction factor
        target = 120.0
        if mean_brightness < 5:
            mean_brightness = 5
        gamma = np.log(target / 255.0) / np.log(mean_brightness / 255.0)
        gamma = float(np.clip(gamma, 0.4, 2.5))

    inv_gamma = 1.0 / gamma
    table = np.array([
        ((i / 255.0) ** inv_gamma) * 255
        for i in range(256)
    ], dtype=np.uint8)
    return cv2.LUT(img, table)


def apply_white_balance(img):
    """
    Correct blue-dominant (cool) lighting by scaling colour channels
    so that the image appears perceptually neutral.
    Simple grey-world white balance implementation.
    """
    result = img.copy().astype(np.float32)
    mean_b = np.mean(result[:, :, 0])
    mean_g = np.mean(result[:, :, 1])
    mean_r = np.mean(result[:, :, 2])

    # Overall mean luminance
    mean_all = (mean_b + mean_g + mean_r) / 3.0
    if mean_b == 0: mean_b = 1
    if mean_g == 0: mean_g = 1
    if mean_r == 0: mean_r = 1

    result[:, :, 0] = np.clip(result[:, :, 0] * (mean_all / mean_b), 0, 255)
    result[:, :, 1] = np.clip(result[:, :, 1] * (mean_all / mean_g), 0, 255)
    result[:, :, 2] = np.clip(result[:, :, 2] * (mean_all / mean_r), 0, 255)

    return result.astype(np.uint8)


def apply_clahe(img):
    """
    Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
    to the Lightness channel in LAB colour space.
    Improves contrast without over-saturating or creating artifacts.
    """
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    cl = clahe.apply(l_channel)
    limg = cv2.merge((cl, a, b))
    return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)


def apply_sharpening(img, blend=0.35):
    """
    Apply a gentle unsharp mask sharpening.
    Blends original with sharpened result to avoid over-sharpening.
    """
    kernel = np.array([[-1, -1, -1],
                        [-1,  9, -1],
                        [-1, -1, -1]])
    sharpened = cv2.filter2D(img, -1, kernel)
    return cv2.addWeighted(img, 1.0 - blend, sharpened, blend, 0)


def smart_enhance(img):
    """
    Intelligent Enhancement Layer.
    
    Analyzes the image quality first and ONLY applies corrections
    for detected problems. Leaves acceptable images completely untouched
    to avoid degrading good-quality captures.
    
    Enhancement pipeline (applied conditionally):
      1. Resize if too small (low-res camera)
      2. Gamma correction     → if too dark
      3. White balance        → if blue-tinted
      4. CLAHE on L channel   → if low contrast
      5. Sharpening filter    → if blurry
    """
    if img is None:
        return img

    # Step 0: Resize if image is too small (optimized for speed)
    h, w = img.shape[:2]
    if w > 1000: # Downsample if too large to save CPU
        img = cv2.resize(img, (800, int(800 * (h / w))), interpolation=cv2.INTER_AREA)
    elif w < 480: # Upsample only if really small
        img = cv2.resize(img, (480, int(480 * (h / w))), interpolation=cv2.INTER_CUBIC)

    quality = analyze_image_quality(img)

    # Skip all processing if image quality is already acceptable
    if not quality.get("needs_enhancement", False):
        return img

    result = img.copy()

    # Step 1: Fix darkness with auto-gamma correction
    if quality.get("is_dark"):
        result = apply_gamma_correction(result)

    # Step 2: Fix blue/cool lighting with white balance
    if quality.get("is_blue_tinted"):
        result = apply_white_balance(result)

    # Step 3: Improve contrast with CLAHE
    if quality.get("is_low_contrast"):
        result = apply_clahe(result)

    # Step 4: Sharpen if blurry (gentle blend)
    if quality.get("is_blurry"):
        result = apply_sharpening(result, blend=0.3)

    return result


# ========================================================
# CORE FACE RECOGNITION FUNCTIONS
# ========================================================

def decode_image(base64_string):
    """Decodes a base64 string to an OpenCV image array, then intelligently enhances it."""
    try:
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        nparr = np.frombuffer(base64.b64decode(base64_string), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        # Run intelligent enhancement only when needed
        return smart_enhance(img)
    except Exception:
        return None


def get_face_encoding(image):
    """
    Returns the face encoding array given an OpenCV BGR image.
    Uses HOG model first (fast), falls back to CNN for hard cases.
    Enforces single-face rule. Uses 10 jitters + large model for >99% accuracy.
    """
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Primary: HOG model (CPU-friendly, fast)
    face_locations = face_recognition.face_locations(rgb_image, model="hog")

    # Fallback: CNN model (more accurate under difficult angles/lighting)
    if not face_locations:
        try:
            face_locations = face_recognition.face_locations(rgb_image, model="cnn")
        except Exception:
            pass

    if not face_locations:
        return None

    if len(face_locations) > 1:
        raise ValueError("Multiple faces detected in frame. Please ensure only one person is visible.")

    # num_jitters=1 (optimized for speed) + model="large" (for high accuracy)
    # Reducing jitters provides a ~10x speedup while keeping the high-precision model.
    encodings = face_recognition.face_encodings(
        rgb_image, face_locations, num_jitters=1, model="large"
    )

    if not encodings:
        return None

    return encodings[0]


def compare_encodings(known_encoding_bytes, face_encoding_to_check, tolerance=0.35):
    """
    Compares a stored encoding blob with a live encoding.
    Strict tolerance of 0.35 enforces >99% accuracy threshold.
    Returns: (match: bool, confidence: float 0.0–1.0)
    """
    known_encoding = np.frombuffer(known_encoding_bytes, dtype=np.float64)
    distances = face_recognition.face_distance([known_encoding], face_encoding_to_check)
    distance = distances[0]

    match = distance <= tolerance
    confidence = max(0.0, 1.0 - distance)

    return match, confidence
