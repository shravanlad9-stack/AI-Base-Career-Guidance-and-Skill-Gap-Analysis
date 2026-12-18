import os
import uuid
import logging
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, current_app, jsonify
from werkzeug.utils import secure_filename
from utils.auth import login_required
from database.db import Database
from ml.resume_parser import ResumeParser, clean_resume_text, validate_resume_magic_bytes
from ml.skill_extractor import SkillExtractor
from ml.skill_normalizer import SkillNormalizer
from services.activity_service import log_activity

logger = logging.getLogger(__name__)

resume_bp = Blueprint('resume', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'docx'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB limit
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/x-pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/msword',
    'application/octet-stream'
}


def allowed_file(filename):
    """Checks if file extension is allowed (.pdf or .docx)."""
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


@resume_bp.route('/resume', methods=['GET'])
@login_required
def upload_resume_page():
    """
    Renders the resume upload management page and lists candidate upload history.
    """
    user_id = session.get('user_id')

    user_resumes = Database.get_user_resumes(user_id) if Database.check_connection() else []
    return render_template('upload_resume.html', resumes=user_resumes)


@resume_bp.route('/resume/upload', methods=['POST'])
@login_required
def upload_resume():
    """
    Handles resume file upload, comprehensive validation (extension, size, magic bytes),
    secure UUID physical storage, plain text extraction, text cleaning,
    NLP skill extraction + canonical normalization, database association, and activity logging.
    """
    user_id = session.get('user_id')
    is_json_request = request.is_json or request.headers.get('Accept') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    def error_response(message, status_code=400):
        if is_json_request:
            return jsonify({'success': False, 'error': message}), status_code
        flash(message, 'danger')
        return redirect(url_for('resume.upload_resume_page'))

    if 'resume_file' not in request.files:
        return error_response('Please upload a PDF or DOCX resume.')

    file = request.files['resume_file']
    if not file or not file.filename or file.filename.strip() == '':
        return error_response('Please upload a PDF or DOCX resume.')

    # 1. Validate File Extension
    raw_filename = file.filename
    original_filename = secure_filename(raw_filename)
    if not original_filename:
        original_filename = f"resume_{uuid.uuid4().hex[:6]}.pdf"

    if not allowed_file(original_filename):
        return error_response('Please upload a PDF or DOCX resume.')

    file_ext = original_filename.rsplit('.', 1)[1].lower()

    # 2. Read header bytes and validate file size & magic bytes
    try:
        header_bytes = file.read(512)
        if not header_bytes or len(header_bytes) == 0:
            return error_response('Uploaded resume file is empty or corrupted.')

        # Magic bytes validation
        if not validate_resume_magic_bytes(header_bytes, file_ext):
            return error_response('Please upload a valid PDF or DOCX resume.')

        # Determine total file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size > MAX_FILE_SIZE:
            return error_response('Resume file is too large. Maximum size is 5 MB.')

        if file_size == 0:
            return error_response('Uploaded resume file is empty or corrupted.')

    except Exception as e:
        logger.error(f"Error validating uploaded resume file: {e}")
        return error_response('Unable to process this resume.')

    # 3. Generate Safe Storage Filename (UUID + sanitized basename)
    unique_prefix = uuid.uuid4().hex
    stored_filename = f"{unique_prefix}_{original_filename}"

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes')
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, stored_filename)

    # 4. Save File to Storage
    try:
        file.save(file_path)
    except Exception as e:
        logger.error(f"Failed to save resume file to storage: {e}")
        return error_response('Failed to save file to server storage.', 500)

    # 5. Create Initial Database Metadata Record
    resume_id = None
    if Database.check_connection():
        resume_id = Database.create_resume_record(
            user_id=user_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_type=file_ext,
            file_size=file_size,
            processing_status='processing'
        )

    # 6. Execute Text Extraction and Cleaning
    try:
        parser = ResumeParser()
        raw_text = parser.extract_resume_text(file_path, file_ext)
        cleaned_text = clean_resume_text(raw_text)

        if not cleaned_text or len(cleaned_text.strip()) < 10:
            if resume_id and Database.check_connection():
                Database.update_resume_status(resume_id, user_id, 'failed', '')
            return error_response('We could not read text from this resume. Please upload another file.')

        # 7. Update DB Record with Extracted Text and Completed Status
        if resume_id and Database.check_connection():
            Database.update_resume_status(resume_id, user_id, 'completed', cleaned_text)

        # 8. Trigger NLP Skill Extraction Pipeline + Canonical Normalization
        extractor = SkillExtractor()
        raw_extracted_skills = extractor.extract_skills_structured(cleaned_text)
        normalized_skills = SkillNormalizer.normalize_extracted_skills(raw_extracted_skills)

        # 9. Sync canonical skills to database, replacing previous resume skills so re-upload leaves no stale skills
        if Database.check_connection() and user_id:
            try:
                Database.execute_query(
                    "DELETE FROM user_skills WHERE user_id = %s AND source = 'Resume'",
                    (user_id,),
                    commit=True
                )
                for sk_item in normalized_skills:
                    c_name = sk_item.get('canonical_name') or sk_item.get('skill_name')
                    if not c_name:
                        continue
                    sk = Database.get_skill_by_name_or_alias(c_name)
                    if not sk:
                        sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = %s", (c_name.lower(),), fetchone=True)
                    if isinstance(sk, dict) and 'id' in sk:
                        sk_id = sk['id']
                    elif isinstance(sk, (int, str)) and sk:
                        sk_id = int(sk)
                    else:
                        sk_id = Database.execute_query(
                            "INSERT INTO skills (name, category) VALUES (%s, %s)",
                            (c_name, sk_item.get('category', 'Technical')),
                            commit=True
                        )
                    if sk_id:
                        Database.execute_query(
                            """
                            INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience, source)
                            VALUES (%s, %s, 'Intermediate', 1, 'Resume')
                            ON DUPLICATE KEY UPDATE source = 'Resume'
                            """,
                            (user_id, sk_id),
                            commit=True
                        )
            except Exception as sync_err:
                logger.warning(f"Error auto-syncing resume skills to database: {sync_err}")

        # 10. Store in session for immediate review
        active_id = resume_id or 1
        session[f'resume_text_{active_id}'] = cleaned_text
        session[f'resume_skills_{active_id}'] = normalized_skills

        # 11. Log User Activity
        log_activity(user_id, 'RESUME_ANALYZED', 'Resume Uploaded & Processed', f"Uploaded {original_filename} - {len(normalized_skills)} canonical skills identified")

        if is_json_request:
            return jsonify({
                'success': True,
                'message': 'Resume uploaded, extracted, and skills normalized successfully.',
                'resume': {
                    'id': resume_id,
                    'original_filename': original_filename,
                    'file_type': file_ext,
                    'file_size': file_size,
                    'status': 'completed',
                    'extracted_text_preview': cleaned_text[:500],
                    'extracted_text_length': len(cleaned_text),
                    'word_count': len(cleaned_text.split()),
                    'skill_count': len(normalized_skills),
                    'skills': normalized_skills
                }
            }), 200

        flash(f'Resume uploaded successfully! {len(normalized_skills)} skills detected and normalized.', 'success')
        return redirect(url_for('resume.resume_result', resume_id=active_id))

    except Exception as e:
        logger.error(f"Error processing resume text extraction: {e}")
        if resume_id and Database.check_connection():
            Database.update_resume_status(resume_id, user_id, 'failed', '')
        return error_response('Unable to process this resume. Please check the file format.')


@resume_bp.route('/api/resume/upload', methods=['POST'])
@login_required
def api_upload_resume():
    """Programmatic REST API endpoint for AJAX resume upload and text extraction."""
    return upload_resume()


@resume_bp.route('/api/extract-skills', methods=['POST'])
@login_required
def api_extract_skills():
    """
    NLP Skill Extraction and Normalization API endpoint.
    Extracts and normalizes skills from authenticated user's resume or raw text input.
    """
    user_id = session.get('user_id')
    data = request.get_json(silent=True) or request.form

    text_to_process = ""
    resume_id = data.get('resume_id')

    if resume_id and Database.check_connection():
        resume_record = Database.get_resume_by_id(int(resume_id), user_id)
        if resume_record and resume_record.get('extracted_text'):
            text_to_process = resume_record['extracted_text']

    if not text_to_process and 'text' in data:
        text_to_process = data.get('text', '')

    if not text_to_process:
        if Database.check_connection():
            latest = Database.get_latest_user_resume(user_id)
            if latest and latest.get('extracted_text'):
                text_to_process = latest['extracted_text']

    if not text_to_process:
        return jsonify({
            'success': False,
            'error': 'No resume text available for skill extraction.'
        }), 400

    extractor = SkillExtractor()
    raw_skills = extractor.extract_skills_structured(text_to_process)
    normalized_skills = SkillNormalizer.normalize_extracted_skills(raw_skills)

    # Group by domain category
    categorized = {}
    for sk in normalized_skills:
        cat = sk.get('category', 'Technical')
        if cat not in categorized:
            categorized[cat] = []
        categorized[cat].append(sk)

    return jsonify({
        'success': True,
        'skill_count': len(normalized_skills),
        'skills': normalized_skills,
        'categories': categorized
    }), 200


@resume_bp.route('/api/normalize-skills', methods=['POST'])
@login_required
def api_normalize_skills():
    """
    Programmatic REST API endpoint for normalizing a list of raw skill tokens into canonical ontology.
    """
    data = request.get_json(silent=True) or {}
    skills_input = data.get('skills', [])

    if not skills_input or not isinstance(skills_input, list):
        return jsonify({
            'success': False,
            'error': 'Please provide a "skills" array of strings.'
        }), 400

    normalized_items = [SkillNormalizer.normalize_skill_item(s) for s in skills_input]
    canonical_list = SkillNormalizer.normalize_skill_list(skills_input)

    return jsonify({
        'success': True,
        'raw_count': len(skills_input),
        'canonical_count': len(canonical_list),
        'canonical_skills': canonical_list,
        'normalized_items': normalized_items
    }), 200


@resume_bp.route('/api/resume/<int:resume_id>', methods=['GET'])
@login_required
def api_get_resume(resume_id):
    """Returns JSON metadata, extracted text, and normalized skills for a candidate's resume."""
    user_id = session.get('user_id')
    resume_record = None

    if Database.check_connection():
        resume_record = Database.get_resume_by_id(resume_id, user_id)

    if not resume_record:
        session_text = session.get(f'resume_text_{resume_id}')
        if session_text:
            return jsonify({
                'success': True,
                'resume': {
                    'id': resume_id,
                    'original_filename': 'Uploaded_Resume.pdf',
                    'file_type': 'pdf',
                    'processing_status': 'completed',
                    'extracted_text': session_text,
                    'word_count': len(session_text.split())
                }
            })
        return jsonify({'success': False, 'error': 'Resume record not found.'}), 404

    # Extract and normalize skills for complete response
    extractor = SkillExtractor()
    extracted_text = resume_record.get('extracted_text', '')
    if extracted_text:
        raw_skills = extractor.extract_skills_structured(extracted_text)
        skills = SkillNormalizer.normalize_extracted_skills(raw_skills)
    else:
        skills = []

    return jsonify({
        'success': True,
        'resume': {
            'id': resume_record['id'],
            'original_filename': resume_record['original_filename'],
            'file_type': resume_record['file_type'],
            'file_size': resume_record['file_size'],
            'processing_status': resume_record['processing_status'],
            'uploaded_at': str(resume_record.get('uploaded_at', '')),
            'extracted_text': extracted_text,
            'word_count': len(extracted_text.split()),
            'skill_count': len(skills),
            'skills': skills
        }
    })


@resume_bp.route('/resume/result/<int:resume_id>', methods=['GET'])
@login_required
def resume_result(resume_id):
    """
    Renders normalized skills categorized by domain, skill confirmation controls,
    and extracted plain text preview.
    """
    user_id = session.get('user_id')
    resume_record = None

    if Database.check_connection():
        resume_record = Database.get_resume_by_id(resume_id, user_id)
        if not resume_record and not session.get(f'resume_text_{resume_id}'):
            flash('Resume document not found or access denied.', 'danger')
            return redirect(url_for('resume.upload_resume_page'))

    # Fallback to stored session text if DB offline
    extracted_text = (resume_record.get('extracted_text') if resume_record else session.get(f'resume_text_{resume_id}')) or ""
    original_filename = (resume_record.get('original_filename') if resume_record else "Uploaded_Resume.pdf")
    status = (resume_record.get('processing_status') if resume_record else "completed")
    file_type = (resume_record.get('file_type') if resume_record else "pdf")
    file_size = (resume_record.get('file_size') if resume_record else len(extracted_text))

    # Retrieve or execute skill extraction + normalization
    extracted_skills = session.get(f'resume_skills_{resume_id}')
    if not extracted_skills and extracted_text:
        extractor = SkillExtractor()
        raw_skills = extractor.extract_skills_structured(extracted_text)
        extracted_skills = SkillNormalizer.normalize_extracted_skills(raw_skills)
        session[f'resume_skills_{resume_id}'] = extracted_skills
    elif not extracted_skills:
        extracted_skills = []

    # Group skills by domain category
    categories_dict = {}
    for sk in extracted_skills:
        cat = sk.get('category', 'Technical')
        if cat not in categories_dict:
            categories_dict[cat] = []
        categories_dict[cat].append(sk)

    result_data = {
        'id': resume_id,
        'filename': original_filename,
        'file_type': file_type,
        'file_size': file_size,
        'status': status,
        'extracted_text': extracted_text,
        'raw_text_snippet': extracted_text[:2000],
        'character_count': len(extracted_text),
        'word_count': len(extracted_text.split()),
        'extracted_skills': extracted_skills,
        'categories_dict': categories_dict,
        'skill_count': len(extracted_skills)
    }

    return render_template('resume_result.html', result=result_data)


@resume_bp.route('/resume/confirm-skills', methods=['POST'])
@login_required
def confirm_skills():
    """
    Normalizes and saves candidate-confirmed extracted skills to user_skills table with source='Resume'.
    """
    user_id = session.get('user_id')
    confirmed_skills = request.form.getlist('confirmed_skills')

    if not confirmed_skills:
        flash('No skills selected.', 'info')
        return redirect(url_for('profile.profile'))

    saved_count = 0
    if Database.check_connection():
        Database.execute_query(
            "DELETE FROM user_skills WHERE user_id = %s AND source = 'Resume'",
            (user_id,),
            commit=True
        )
        for skill_name in confirmed_skills:
            skill_clean = skill_name.strip()
            if not skill_clean:
                continue

            # Step 1: Normalize to canonical taxonomy name
            canonical_name = SkillNormalizer.normalize_skill(skill_clean)
            norm_item = SkillNormalizer.normalize_skill_item(skill_clean)

            # Step 2: Find or insert in skills taxonomy table
            sk = Database.get_skill_by_name_or_alias(canonical_name)
            if not sk:
                sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = %s", (canonical_name.lower(),), fetchone=True)

            if isinstance(sk, dict) and 'id' in sk:
                skill_id = sk['id']
            elif isinstance(sk, (int, str)) and sk:
                skill_id = sk
            else:
                skill_id = Database.execute_query(
                    "INSERT INTO skills (name, category) VALUES (%s, %s)",
                    (canonical_name, norm_item.get('category', 'Technical')),
                    commit=True
                )

            if skill_id:
                # Save into user_skills with source='Resume'
                query = """
                    INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience, source)
                    VALUES (%s, %s, 'Intermediate', 1, 'Resume')
                    ON DUPLICATE KEY UPDATE source = 'Resume'
                """
                Database.execute_query(query, (user_id, skill_id), commit=True)
                saved_count += 1

        log_activity(user_id, 'PROFILE_UPDATED', 'Resume Skills Confirmed', f"Confirmed {saved_count} canonical skills from resume analysis")

    flash(f'{len(confirmed_skills)} canonical skills from your resume have been added to your profile!', 'success')
    return redirect(url_for('profile.profile'))


@resume_bp.route('/resume/preview/<int:resume_id>', methods=['GET'])
@login_required
def preview_resume(resume_id):
    """Alias route to view extracted resume text."""
    return redirect(url_for('resume.resume_result', resume_id=resume_id))


@resume_bp.route('/resume/delete/<int:resume_id>', methods=['POST'])
@login_required
def delete_resume(resume_id):
    """
    Deletes physical resume file and database record safely for the authenticated user.
    """
    user_id = session.get('user_id')

    if Database.check_connection():
        resume_record = Database.get_resume_by_id(resume_id, user_id)
        if resume_record:
            stored_name = resume_record.get('stored_filename')
            if stored_name:
                safe_name = os.path.basename(stored_name)
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes', safe_name)
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.warning(f"Failed to delete physical file {file_path}: {e}")

            Database.delete_resume_record(resume_id, user_id)
            log_activity(user_id, 'RESUME_ANALYZED', 'Resume Deleted', f"Deleted resume record #{resume_id}")

    flash('Resume file deleted successfully.', 'info')
    return redirect(url_for('resume.upload_resume_page'))


@resume_bp.route('/resume/reprocess/<int:resume_id>', methods=['POST'])
@login_required
def reprocess_resume(resume_id):
    """Reprocesses text extraction and NLP skill detection for an existing resume document."""
    user_id = session.get('user_id')

    if Database.check_connection():
        resume_record = Database.get_resume_by_id(resume_id, user_id)
        if resume_record:
            safe_name = os.path.basename(resume_record.get('stored_filename', ''))
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes', safe_name)
            if os.path.exists(file_path):
                try:
                    parser = ResumeParser()
                    text = parser.extract_resume_text(file_path, resume_record['file_type'])
                    cleaned = clean_resume_text(text)
                    extractor = SkillExtractor()
                    raw_skills = extractor.extract_skills_structured(cleaned)
                    normalized_skills = SkillNormalizer.normalize_extracted_skills(raw_skills)
                    Database.update_resume_status(resume_id, user_id, 'completed', cleaned)
                    session[f'resume_text_{resume_id}'] = cleaned
                    session[f'resume_skills_{resume_id}'] = normalized_skills
                    flash('Resume reprocessed and skills normalized successfully.', 'success')
                    return redirect(url_for('resume.resume_result', resume_id=resume_id))
                except Exception as e:
                    logger.error(f"Error re-extracting resume text: {e}")
                    Database.update_resume_status(resume_id, user_id, 'failed', '')
                    flash('Unable to reprocess this resume document.', 'danger')
                    return redirect(url_for('resume.upload_resume_page'))

    flash('Could not reprocess resume file.', 'danger')
    return redirect(url_for('resume.upload_resume_page'))
