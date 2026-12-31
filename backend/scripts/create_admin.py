from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from app.database.session import SessionLocal
from app.services.auth.models import UserRole
from app.services.auth.schemas import UserRegister
from app.services.auth.service import create_user


def main():

    print("EduFinance ERP - Administrator Setup")

    name = input("Administrator name: ").strip()
    email = input("Administrator email: ").strip()

    password = getpass("Password: ")
    confirm = getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Use at least 12 characters.")
        return

    try:
        data = UserRegister(
            name=name,
            email=email,
            password=password,
        )

        with SessionLocal() as db:
            user = create_user(
                db,
                data,
                UserRole.ADMIN,
            )

            print("Administrator created successfully.")
            print(f"User ID: {user.id}")
            print(f"Email: {user.email}")
            print(f"Role: {user.role.value}")

    except ValidationError:
        print("Invalid registration details.")

    except HTTPException as exc:
        print(exc.detail)


if __name__ == "__main__":
    main()
