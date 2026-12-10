"""Register, log in, log out."""

from __future__ import annotations

import re
import sqlite3

from fastapi import APIRouter, Form, Request

from sut.shoplite import store
from sut.shoplite.bugs import active_bugs
from sut.shoplite.web import db_path, flash, redirect, render, safe_next

router = APIRouter()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LOOSE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+$")
MIN_PASSWORD = 8


def validate_account(
    name: str,
    email: str,
    password: str,
    loose_email: bool = False,
    min_password: int = MIN_PASSWORD,
) -> list[str]:
    errors = []
    if not name.strip():
        errors.append("Name is required.")
    if not (LOOSE_EMAIL_RE if loose_email else EMAIL_RE).match(email.strip()):
        errors.append("Enter a valid email address.")
    if len(password) < min_password:
        errors.append(f"Password must be at least {MIN_PASSWORD} characters.")
    return errors


@router.get("/login")
def login_form(request: Request, next: str = "/"):
    return render(request, "login.html", next=safe_next(next), email="")


@router.post("/login")
def login(request: Request, email: str = Form(""), password: str = Form(""), next: str = "/"):
    email = email.strip().lower()
    if active_bugs(request).on("b03"):
        email = email.encode("ascii").decode()
    with store.connect(db_path(request)) as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
    if row is None or not store.verify_password(password, row["password_hash"]):
        return render(
            request,
            "login.html",
            status_code=401,
            next=safe_next(next),
            email=email,
            errors=["Invalid email or password."],
        )
    request.session.clear()
    request.session["user_id"] = row["id"]
    return redirect("/" if active_bugs(request).on("b04") else safe_next(next))


@router.post("/logout")
def logout(request: Request):
    if active_bugs(request).on("b01"):
        request.session.pop("user", None)
    else:
        request.session.clear()
    flash(request, "You have been logged out.")
    return redirect("/")


@router.get("/register")
def register_form(request: Request):
    return render(
        request, "register.html", form={}, email_unlabelled=active_bugs(request).on("b28")
    )


@router.post("/register")
def register(
    request: Request, name: str = Form(""), email: str = Form(""), password: str = Form("")
):
    email = email.strip().lower()
    bug = active_bugs(request)
    errors = validate_account(
        name,
        email,
        password,
        loose_email=bug.on("b02"),
        min_password=MIN_PASSWORD - 1 if bug.on("b05") else MIN_PASSWORD,
    )
    if not errors:
        try:
            with store.connect(db_path(request)) as conn:
                cur = conn.execute(
                    "INSERT INTO users(email, name, password_hash) VALUES (?, ?, ?)",
                    (email, name.strip(), store.hash_password(password)),
                )
                user_id = cur.lastrowid
        except sqlite3.IntegrityError:
            errors.append("That email is already registered.")
    if errors:
        form = {"name": name, "email": email}
        return render(
            request,
            "register.html",
            status_code=422,
            form=form,
            errors=errors,
            email_unlabelled=bug.on("b28"),
        )
    request.session.clear()
    request.session["user_id"] = user_id
    flash(request, "Welcome to ShopLite!")
    return redirect("/")
