"""
Student Profile Blueprint.
Handles student profile viewing, editing, avatar upload, validation,
and academic enrollment metadata for Gurugram University students.
"""

import base64
import os
import uuid
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.semester import Semester
from app.services.gpa_service import calculate_cgpa

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2MB max avatar size


def allowed_file(filename: str) -> bool:
    """Checks whether the uploaded file carries an approved image extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@profile_bp.route("/")
@login_required
def index():
    """Renders student profile showcase with enrollment info and academic statistics."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    cgpa_data = calculate_cgpa(semesters)

    return render_template(
        "profile/index.html",
        user=current_user,
        cgpa_data=cgpa_data,
        semesters_count=len(semesters),
    )


@profile_bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    """Renders and processes student profile edit form including secure avatar uploads."""
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        student_id = request.form.get("student_id", "").strip()
        registration_number = request.form.get("registration_number", "").strip()
        father_name = request.form.get("father_name", "").strip()
        mother_name = request.form.get("mother_name", "").strip()
        date_of_birth = request.form.get("date_of_birth", "").strip()
        academic_session = request.form.get("academic_session", "").strip()
        exam_type = request.form.get("exam_type", "").strip()
        phone = request.form.get("phone", "").strip()
        college_name = request.form.get("college_name", "").strip()
        university_name = request.form.get("university_name", "Gurugram University").strip()
        course = request.form.get("course", "B.Tech").strip()
        branch = request.form.get("branch", "Artificial Intelligence & Machine Learning").strip()
        bio = request.form.get("bio", "").strip()

        # Input validations
        if not full_name:
            flash("Full Name is required.", "danger")
            return redirect(url_for("profile.edit"))

        try:
            current_year = int(request.form.get("current_year", 2))
            if not 1 <= current_year <= 6:
                current_year = 2
        except (ValueError, TypeError):
            current_year = 2

        try:
            current_semester = int(request.form.get("current_semester", 4))
            if not 1 <= current_semester <= 12:
                current_semester = 4
        except (ValueError, TypeError):
            current_semester = 4

        try:
            admission_year = int(request.form.get("admission_year", 2023))
            if not 2000 <= admission_year <= 2035:
                admission_year = 2023
        except (ValueError, TypeError):
            admission_year = 2023

        target_cgpa_str = request.form.get("target_cgpa", "").strip()
        target_cgpa = None
        if target_cgpa_str:
            try:
                target_cgpa = Decimal(target_cgpa_str)
                if not Decimal("0.00") <= target_cgpa <= Decimal("10.00"):
                    flash("Target CGPA must be between 0.00 and 10.00.", "warning")
                    target_cgpa = None
            except InvalidOperation:
                flash("Invalid target CGPA format.", "warning")
                target_cgpa = None

        # Avatar file upload handling
        file = request.files.get("profile_pic")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Only JPG, JPEG, PNG, and WEBP image files are allowed.", "danger")
                return redirect(url_for("profile.edit"))

            # Read image bytes safely and validate size
            raw_bytes = file.read()
            if len(raw_bytes) > MAX_AVATAR_BYTES:
                flash("Profile picture exceeds maximum allowed size (2MB).", "danger")
                return redirect(url_for("profile.edit"))

            # Generate unique safe filename & persistent database data URI for serverless hosting
            ext = file.filename.rsplit(".", 1)[1].lower()
            mime_ext = "jpeg" if ext == "jpg" else ext
            encoded_b64 = base64.b64encode(raw_bytes).decode("ascii")
            current_user.avatar_data = f"data:image/{mime_ext};base64,{encoded_b64}"

            safe_name = f"avatar_{current_user.id}_{uuid.uuid4().hex[:10]}.{ext}"
            upload_dir = os.path.join(current_app.root_path, "static", "uploads", "avatars")
            save_path = os.path.join(upload_dir, safe_name)

            old_pic = current_user.profile_pic
            current_user.profile_pic = safe_name
            try:
                os.makedirs(upload_dir, exist_ok=True)
                with open(save_path, "wb") as fh:
                    fh.write(raw_bytes)
                if old_pic:
                    old_path = os.path.join(upload_dir, old_pic)
                    if os.path.isfile(old_path) and old_path != save_path:
                        os.remove(old_path)
            except OSError:
                # Serverless read-only filesystems rely on avatar_data in database
                pass

        # Update user attributes
        current_user.full_name = full_name
        current_user.student_id = student_id or None
        current_user.registration_number = registration_number or None
        current_user.father_name = father_name or None
        current_user.mother_name = mother_name or None
        current_user.date_of_birth = date_of_birth or None
        current_user.academic_session = academic_session or None
        current_user.exam_type = exam_type or None
        current_user.phone = phone or None
        current_user.college_name = college_name or None
        current_user.university_name = university_name or "Gurugram University"
        current_user.course = course or "B.Tech"
        current_user.branch = branch or "Artificial Intelligence & Machine Learning"
        current_user.current_year = current_year
        current_user.current_semester = current_semester
        current_user.admission_year = admission_year
        if target_cgpa is not None:
            current_user.target_cgpa = target_cgpa
        current_user.bio = bio or None

        db.session.commit()
        flash("Your profile information has been successfully updated!", "success")
        return redirect(url_for("profile.index"))

    return render_template("profile/edit.html", user=current_user)


@profile_bp.route("/remove-avatar", methods=["POST"])
@login_required
def remove_avatar():
    """Removes current user profile picture and reverts to default avatar."""
    if current_user.profile_pic or current_user.avatar_data:
        if current_user.profile_pic:
            upload_dir = os.path.join(current_app.root_path, "static", "uploads", "avatars")
            file_path = os.path.join(upload_dir, current_user.profile_pic)
            if os.path.isfile(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    pass
        current_user.profile_pic = None
        current_user.avatar_data = None
        db.session.commit()
        flash("Profile picture removed. Reverted to default avatar.", "info")

    return redirect(url_for("profile.edit"))

