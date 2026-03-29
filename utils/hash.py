from werkzeug.security import generate_password_hash, check_password_hash
import base64

def hash_password(password):
    return generate_password_hash(password)

def verify_password(hashed_password, password):
    return check_password_hash(hashed_password, password)

def encode_base64(data):
    if data is None:
        return None
    return base64.b64encode(data).decode('utf-8')

def decode_base64(encoded_str):
    if not encoded_str:
        return None
    return base64.b64decode(encoded_str)
