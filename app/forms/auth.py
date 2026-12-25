"""
Authentication Form Models.
Provides WTForms definitions for student login and account registration.
"""

from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional


class LoginForm(FlaskForm):
    """Form for student authentication."""

    email = EmailField(
        "College Email",
        validators=[
            DataRequired(message="College email is required."),
            Email(message="Please enter a valid email address."),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required."),
        ],
    )
    remember = BooleanField("Remember Me", validators=[Optional()])
    submit = SubmitField("Sign In")


class RegistrationForm(FlaskForm):
    """Form for registering a new student account."""

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Full name is required."),
            Length(min=2, max=100, message="Name must be between 2 and 100 characters."),
        ],
    )
    email = EmailField(
        "College Email",
        validators=[
            DataRequired(message="College email is required."),
            Email(message="Please enter a valid email address."),
            Length(max=120, message="Email cannot exceed 120 characters."),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required."),
            Length(min=8, message="Password must be at least 8 characters long."),
        ],
    )
    submit = SubmitField("Create Student Account")

