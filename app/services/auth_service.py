from passlib.context import CryptContext


password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# This function turns a plain password into a safe password hash.
def hash_password(password: str):
    return password_context.hash(password)

# This function checks if a plain password matches a saved password hash.
def verify_password(password: str, password_hash: str):
    return password_context.verify(password, password_hash)