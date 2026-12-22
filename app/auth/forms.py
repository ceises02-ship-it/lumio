from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length


def clean_email(value):
    return value.strip().lower() if value else value


class LoginForm(FlaskForm):
    email = EmailField("Email", filters=[clean_email], validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log in")


class RegisterForm(FlaskForm):
    display_name = StringField("Name", validators=[DataRequired(), Length(max=80)])
    email = EmailField("Email", filters=[clean_email],
                       validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password (at least 10 characters)",
                             validators=[DataRequired(), Length(min=10, max=128)])
    submit = SubmitField("Create account")


class ProfileForm(FlaskForm):
    display_name = StringField("Name", validators=[DataRequired(), Length(max=80)])
    submit = SubmitField("Save profile")


class PasswordForm(FlaskForm):
    current = PasswordField("Current password", validators=[DataRequired(), Length(max=128)])
    new = PasswordField("New password (at least 10 characters)",
                        validators=[DataRequired(), Length(min=10, max=128)])
    submit = SubmitField("Change password")


class DeleteForm(FlaskForm):
    password = PasswordField("Your password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Delete my account forever")


class ResendForm(FlaskForm):
    email = EmailField("Your email", filters=[clean_email], validators=[DataRequired(), Email()])
    submit = SubmitField("Send me a new link")


class ForgotForm(FlaskForm):
    email = EmailField("Your email", filters=[clean_email], validators=[DataRequired(), Email()])
    submit = SubmitField("Send reset link")


class ResetForm(FlaskForm):
    password = PasswordField("New password (at least 10 characters)",
                             validators=[DataRequired(), Length(min=10, max=128)])
    submit = SubmitField("Change password")
