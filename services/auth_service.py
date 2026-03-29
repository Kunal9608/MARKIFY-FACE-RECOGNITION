from models.admin_model import AdminModel
from utils.hash import verify_password, hash_password

class AuthService:
    @staticmethod
    async def login(username, password):
        admin = await AdminModel.get_admin_by_username(username)
        if not admin:
            return False, "Invalid credentials."
            
        if verify_password(admin['password'], password):
            return True, "Login successful."
        return False, "Invalid credentials."

    @staticmethod
    async def change_password(username, old_password, new_password):
        admin = await AdminModel.get_admin_by_username(username)
        if not admin or not verify_password(admin['password'], old_password):
            return False, "Incorrect old password."
            
        new_hash = hash_password(new_password)
        await AdminModel.update_password(admin['id'], new_hash)
        return True, "Password updated successfully."
