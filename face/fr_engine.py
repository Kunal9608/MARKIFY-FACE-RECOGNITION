"""Pure-Python dlib + face_recognition_models wrapper (no C++ face_recognition build dependency)."""
import dlib
import numpy as np
import face_recognition_models

_face_detector = dlib.get_frontal_face_detector()
_pose_predictor_68 = dlib.shape_predictor(face_recognition_models.pose_predictor_model_location())
_pose_predictor_5 = dlib.shape_predictor(face_recognition_models.pose_predictor_five_point_model_location())
_cnn_face_detector = dlib.cnn_face_detection_model_v1(face_recognition_models.cnn_face_detector_model_location())
_face_encoder = dlib.face_recognition_model_v1(face_recognition_models.face_recognition_model_location())


def _rect_to_css(rect):
    return rect.top(), rect.right(), rect.bottom(), rect.left()


def _css_to_rect(css):
    return dlib.rectangle(css[3], css[0], css[1], css[2])


def _trim_css_to_bounds(css, image_shape):
    return max(css[0], 0), min(css[1], image_shape[1]), min(css[2], image_shape[0]), max(css[3], 0)


def face_distance(face_encodings, face_to_compare):
    if len(face_encodings) == 0:
        return np.empty((0,))
    return np.linalg.norm(np.asarray(face_encodings) - face_to_compare, axis=1)


def face_locations(img, number_of_times_to_upsample=1, model="hog"):
    if model == "cnn":
        raw = _cnn_face_detector(img, number_of_times_to_upsample)
        return [_trim_css_to_bounds(_rect_to_css(face.rect), img.shape) for face in raw]
    raw = _face_detector(img, number_of_times_to_upsample)
    return [_trim_css_to_bounds(_rect_to_css(face), img.shape) for face in raw]


def face_encodings(face_image, known_face_locations=None, num_jitters=1, model="small"):
    if known_face_locations is None:
        rects = _face_detector(face_image, 1)
    else:
        rects = [_css_to_rect(loc) for loc in known_face_locations]

    predictor = _pose_predictor_68 if model == "large" else _pose_predictor_5
    raw_landmarks = [predictor(face_image, rect) for rect in rects]
    return [
        np.array(_face_encoder.compute_face_descriptor(face_image, lm, num_jitters))
        for lm in raw_landmarks
    ]


def compare_faces(known_face_encodings, face_encoding_to_check, tolerance=0.6):
    return list(face_distance(known_face_encodings, face_encoding_to_check) <= tolerance)
