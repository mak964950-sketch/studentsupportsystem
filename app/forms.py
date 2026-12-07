from flask_wtf import FlaskForm
from wtforms import BooleanField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp


class LoginForm(FlaskForm):
    email = StringField("University email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=256)])
    remember = BooleanField("Keep me signed in")
    submit = SubmitField("Sign in")


class RegistrationForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("University email", validators=[DataRequired(), Email(), Length(max=254)])
    student_number = StringField("Student number", validators=[DataRequired(), Length(min=3, max=40)])
    course = StringField("Course or programme", validators=[DataRequired(), Length(max=120)])
    year_of_study = StringField("Year of study", validators=[DataRequired(), Length(max=30)])
    phone = StringField("Phone (optional)", validators=[Optional(), Length(max=40)])
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(min=12, max=128),
                                Regexp(r"^(?=.*[A-Za-z])(?=.*\d).+$", message="Use at least one letter and one number.")]
    )
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create student account")


class ProfileForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    course = StringField("Course or programme", validators=[DataRequired(), Length(max=120)])
    year_of_study = StringField("Year of study", validators=[DataRequired(), Length(max=30)])
    phone = StringField("Phone (optional)", validators=[Optional(), Length(max=40)])
    submit = SubmitField("Save profile")


class CaseForm(FlaskForm):
    title = StringField("What do you need help with?", validators=[DataRequired(), Length(min=5, max=160)])
    category_id = SelectField("Support area", coerce=int, validators=[DataRequired()])
    description = TextAreaField("Tell us what happened", validators=[DataRequired(), Length(min=10, max=10000)])
    submit = SubmitField("Submit support request")


class MessageForm(FlaskForm):
    body = TextAreaField("Message", validators=[DataRequired(), Length(min=2, max=5000)])
    submit = SubmitField("Send message")


class StaffMessageForm(MessageForm):
    visibility = SelectField("Message type", choices=[("public", "Reply to student"), ("internal", "Private staff note")], validators=[DataRequired()])


class CaseUpdateForm(FlaskForm):
    status = SelectField("Status", choices=[
        ("new", "New"), ("in_progress", "In progress"),
        ("awaiting_student", "Awaiting student"), ("closed", "Closed"),
    ], validators=[DataRequired()])
    priority = SelectField("Priority", choices=[
        ("low", "Low"), ("normal", "Normal"), ("high", "High"), ("urgent", "Urgent"),
    ], validators=[DataRequired()])
    submit = SubmitField("Save changes")


class AssignmentForm(FlaskForm):
    staff_id = SelectField("Assign to", coerce=int, validators=[Optional()])
    submit = SubmitField("Save assignment")


class StaffCreateForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("University email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Temporary password", validators=[DataRequired(), Length(min=12, max=128)])
    submit = SubmitField("Create staff account")


class CategoryForm(FlaskForm):
    name = StringField("Category name", validators=[DataRequired(), Length(min=3, max=80)])
    submit = SubmitField("Add category")
