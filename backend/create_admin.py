
import getpass
from werkzeug.security import generate_password_hash
from database import get_db_connection

username = input("Enter admin username: ").strip()
password = input("Enter admin password: ")
confirm_password = input("Confirm admin password: ")

if not username or not password:
    print("Username and password cannot be empty.")
    raise SystemExit

if password != confirm_password:
    print("Passwords do not match.")
    raise SystemExit

if len(password) < 12:
    print("Use a password with at least 12 characters.")
    raise SystemExit

connection = None
cursor = None

try:
    connection = get_db_connection()
    cursor = connection.cursor()

    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO admins (username, password_hash)
        VALUES (%s, %s)
        """,
        (username, password_hash)
    )

    connection.commit()
    print("Admin account created successfully!")

except Exception as error:
    if connection:
        connection.rollback()

    print("Could not create admin account:", error)

finally:
    if cursor:
        cursor.close()

    if connection and connection.is_connected():
        connection.close()
