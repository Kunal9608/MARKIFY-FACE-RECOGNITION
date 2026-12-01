import cv2
import numpy as np
try:
    import face_recognition
except ImportError:
    from face import fr_engine as face_recognition

def check_liveness(image_data):
    """
    Advanced Stateless 2D Anti-Spoofing Heuristics
    Since we cannot enforce temporal liveness (blinking/motion) in a single frame API, 
    we evaluate the absolute geometry and color-space variance of the detected facial region.
    """
    gray = cv2.cvtColor(image_data, cv2.COLOR_BGR2GRAY)
    
    # 1. Base Structural Blur (Standard) - Relaxed
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    if variance < 10:  # Very low threshold to prevent false positives
        return False, "Image too blurry. Please clean your camera."

    # Locate the definitive bounding box for localized texture testing
    rgb_image = cv2.cvtColor(image_data, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb_image, model="hog")
    if not face_locations:
        return False, "No bounding face box found for liveness mapping."
    if len(face_locations) > 1:
        return False, "Multiple faces detected. Registration requires exactly one face."

    top, right, bottom, left = face_locations[0]
    
    # 2. Geometric Edge Detection (Phone Bezel / Paper Border Hunt)
    # We dangerously expand the bounding box by 50% to look for perfectly straight
    # structural edges (like a phone holding the photo) immediately surrounding the face.
    h, w = gray.shape
    exp_t = max(0, int(top - (bottom - top) * 0.5))
    exp_b = min(h, int(bottom + (bottom - top) * 0.5))
    exp_l = max(0, int(left - (right - left) * 0.5))
    exp_r = min(w, int(right + (right - left) * 0.5))
    
    bg_region = gray[exp_t:exp_b, exp_l:exp_r]
    if bg_region.size > 0:
        edges = cv2.Canny(bg_region, 100, 200)
        # If the background immediately hugging the face is overwhelmingly solid rigid edges
        edge_density = np.sum(edges > 0) / (bg_region.size + 1)
        # Relaxed from 0.15 to 0.35 to account for common items in background
        if edge_density > 0.35:
            return False, "Unnatural rigid borders detected. Remove physical devices or printed borders."

    # 3. HSV Color Gamut Saturation (LCD vs Skin)
    # LCD/OLED screens artificially map human skin saturation into highly compressed variance curves
    # as they emit pixel light rather than absorbing/scattering ambient room light. 
    face_bgr = image_data[top:bottom, left:right]
    if face_bgr.size > 0:
        hsv_face = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2HSV)
        h_chan, s_chan, v_chan = cv2.split(hsv_face)
        
        sat_std = np.std(s_chan)
        val_std = np.std(v_chan)
        
        # Genuine 3D faces cast dynamic gradients and shadows across cheeks/noses.
        # Phone screens often heavily flatten the math of these specific channels.
        # Relaxed from 15/30 to 8/15 to handle flat lighting
        if sat_std < 8 and val_std < 15:
            return False, "Flat light emission detected. Cannot verify 3D skin texture."
            
        mean_brightness = np.mean(v_chan) # Fixed from val_std to v_chan mean
        if mean_brightness < 15: return False, "Face heavily underexposed."
        if mean_brightness > 245: return False, "Heavy screen glare detected."

    return True, "Liveness Check Passed"
