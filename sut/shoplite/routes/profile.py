"""View and edit profile, change password."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Form, Request

from sut.shoplite import store
from sut.shoplite.bugs import active_bugs
from sut.shoplite.routes.auth import EMAIL_RE, MIN_PASSWORD
from sut.shoplite.web import db_path, flash, redirect, render, require_user

router = APIRouter()


def _render(request: Request, form: dict, errors: list[str] = (), status_code: int = 200):
    return render(request, "profile.html", status_code=status_code, form=form, errors=errors)


@router.get("/profile")
def profile(request: Request, user=Depends(require_user)):
    return _render(request, {"name": user["name"], "email": user["email"]})


@router.post("/profile")
def update_profile(
    request: Request, name: str = Form(""), email: str = Form(""), user=Depends(require_user)
):
    email = email.strip().lower()
    form = {"name": name, "email": email}
    errors = []
    if not name.strip():
        errors.append("Name is required.")
    if not EMAIL_RE.match(email):
        errors.append("Enter a valid email address.")
    if not errors:
        try:
            with store.connect(db_path(request)) as conn:
                if active_bugs(request).on("b24"):
                    conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, user["id"]))
                else:
                    conn.execute(
                        "UPDATE users SET name = ?, email = ? WHERE id = ?",
                        (name.strip(), email, user["id"]),
                    )
        except sqlite3.IntegrityError:
            errors.append("That email is already registered.")
    if errors:
        return _render(request, form, errors, status_code=422)
    flash(request, "Profile updated.")
    return redirect("/profile")


@router.post("/profile/password")
def change_password(
    request: Request,
    current: str = Form(""),
    new: str = Form(""),
    confirm: str = Form(""),
    user=Depends(require_user),
):
    with store.connect(db_path(request)) as conn:
        stored = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
        ).fetchone()[0]
        errors = []
        checks_current = not active_bugs(request).on("b25")
        if checks_current and not store.verify_password(current, stored):
            errors.append("Current password is incorrect.")
        if len(new) < MIN_PASSWORD:
            errors.append(f"New password must be at least {MIN_PASSWORD} characters.")
        if new != confirm:
            errors.append("Passwords do not match.")
        if not errors:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (store.hash_password(new), user["id"]),
            )
    if errors:
        form = {"name": user["name"], "email": user["email"]}
        return _render(request, form, errors, status_code=422)
    flash(request, "Password changed.")
    return redirect("/profile")
