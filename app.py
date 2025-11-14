from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
import os
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from backend.resumer import parse_resume
from backend.feature import skill_score, final_score
from backend.utils import normalize_skills, allowed_file
from backend.nlp_eng import calculate_similarity, model
import io
import logging
from datetime import timedelta, datetime
from werkzeug.utils import secure_filename
import uuid
import traceback

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'rtf'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
MAX_FILES = 20

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = os.urandom(24)
app.permanent_session_lifetime = timedelta(hours=1)

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('logs', exist_ok=True)

if model is None:
    logger.error("NLP model failed to load. Some features may not work correctly.")

def cleanup_temp_files(max_age_minutes=30):
    """Clean up temp files older than max_age_minutes"""
    now = datetime.now()
    try:
        for filename in os.listdir(app.config['UPLOAD_FOLDER']):
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            if os.path.isfile(file_path):
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                age = (now - file_mtime).total_seconds() / 60
                if age > max_age_minutes:
                    os.remove(file_path)
                    logger.info(f"Removed old temp file: {filename}")
    except Exception as e:
        logger.error(f"Error cleaning up temp files: {str(e)}")

@app.route('/')
def landing():
    cleanup_temp_files()
    return render_template('landing.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload_page():
    if request.method == 'POST':
        try:
            logger.info("Form submission received")

            session.pop('candidate_results', None)
            session.pop('export_format', None)

            job_title = request.form.get('job_title', '').strip()
            job_skills = request.form.get('job_skills', '').strip()
            experience = request.form.get('experience', type=int)
            export_format = request.form.get('export_format')

            if not job_title or not job_skills:
                flash('Job title and skills are required')
                return redirect(url_for('upload_page'))

            if not export_format:
                flash('Please select an export format (Excel or PDF)')
                return redirect(url_for('upload_page'))

            files = request.files.getlist('resumes')
            if not files or all(file.filename == '' for file in files):
                flash('Please select at least one resume file')
                return redirect(url_for('upload_page'))

            if len(files) > MAX_FILES:
                flash(f'Maximum {MAX_FILES} files allowed')
                return redirect(url_for('upload_page'))

            candidate_results = []
            required_skills = normalize_skills(job_skills.split(',')) if job_skills else []
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

            processed_files = 0
            skipped_files = 0
            error_files = 0

            for file in files:
                logger.info(f"Processing file: {file.filename}")
                logger.debug(f"File content type: {file.content_type}")
                
                # Check if file exists and has a filename
                if not file or not file.filename:
                    logger.warning("Empty file or filename")
                    continue
                
                # Get file extension
                file_ext = os.path.splitext(file.filename)[1].lower().lstrip('.')
                logger.info(f"File extension: {file_ext}")
                
                if file_ext in ALLOWED_EXTENSIONS:
                    try:
                        # Secure the filename and add UUID to avoid collisions
                        orig_filename = secure_filename(file.filename)
                        unique_filename = f"{uuid.uuid4().hex}_{orig_filename}"
                        save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)

                        logger.info(f"Processing file: {orig_filename}")
                        logger.debug(f"File extension: {file_ext}")
                        logger.debug(f"File size: {file.content_length if hasattr(file, 'content_length') else 'unknown'}")

                        # Save file temporarily
                        file.save(save_path)

                        # Check file size after saving
                        size = os.path.getsize(save_path)
                        if size > MAX_FILE_SIZE:
                            flash(f'File {orig_filename} is too large. Maximum size is 5MB.')
                            os.remove(save_path)
                            skipped_files += 1
                            continue

                        # Parse resume
                        logger.info(f"Processing file: {orig_filename}")
                        try:
                            parsed = parse_resume(save_path, required_skills)
                            
                            # Skip if name is not found or is "Error"
                            if parsed['name'] in ['Error', 'Name Not Found']:
                                flash(f'Could not extract name from {orig_filename}. Please ensure the resume has a clear name section.')
                                os.remove(save_path)
                                skipped_files += 1
                                continue

                            # Calculate similarity
                            if model is None:
                                sim_score = 0.5
                                flash('Warning: NLP model is not available. Using default similarity score.')
                            else:
                                sim_score = calculate_similarity(job_title + ' ' + ' '.join(required_skills), parsed['text'])
                                logger.info(f"Similarity score for {orig_filename}: {sim_score}")
                            
                            # Calculate skill match
                            skillmatch = skill_score(required_skills, parsed['skills'])
                            score = final_score(sim_score, skillmatch)
                            logger.info(f"Skill match for {orig_filename}: {skillmatch}, Final score: {score}")

                            parsed_exp = parsed.get('experience', 0)
                            if experience and parsed_exp < experience:
                                flash(f'Skipped {orig_filename}: Experience requirement not met (Required: {experience} years, Found: {parsed_exp} years)')
                                os.remove(save_path)
                                skipped_files += 1
                                continue

                            candidate_results.append({
                                'name': parsed['name'],
                                'email': parsed['email'],
                                'address': parsed.get('address', 'Not provided'),
                                'phone': parsed['phone'],
                                'skills': parsed['skills'],
                                'experience': parsed_exp,
                                'similarity': sim_score,
                                'skill_score': skillmatch,
                                'final_score': score,
                                'filename': orig_filename
                            })
                            processed_files += 1
                            logger.info(f"Successfully processed {orig_filename}")
                        except Exception as e:
                            error_msg = f'Error processing {orig_filename}: {str(e)}'
                            flash(error_msg)
                            logger.error(error_msg)
                            logger.error(traceback.format_exc())
                            error_files += 1
                            if os.path.exists(save_path):
                                os.remove(save_path)
                            continue
                    except Exception as e:
                        error_msg = f'Error processing {orig_filename}: {str(e)}'
                        flash(error_msg)
                        logger.error(error_msg)
                        logger.error(traceback.format_exc())
                        error_files += 1
                    finally:
                        if os.path.exists(save_path):
                            os.remove(save_path)
                else:
                    flash(f"File {file.filename} has unsupported format. Allowed formats: {', '.join(ALLOWED_EXTENSIONS)}")
                    skipped_files += 1
                    logger.warning(f"Unsupported file format: {file_ext} for file: {file.filename}")

            if not candidate_results:
                flash(f'No valid resumes were processed. Processed: {processed_files}, Skipped: {skipped_files}, Errors: {error_files}')
                return redirect(url_for('upload_page'))

            # Lower the threshold to include more candidates
            MIN_SCORE_THRESHOLD = 0.1  # Changed from 0.2 to 0.1 to be more lenient
            candidate_results = [c for c in candidate_results if c['final_score'] >= MIN_SCORE_THRESHOLD]
            
            # Sort by final score and then by skill match for better ranking
            candidate_results.sort(key=lambda x: (x['final_score'], x['skill_score']), reverse=True)

            if not candidate_results:
                flash('No resumes met the minimum score threshold. Try adjusting the job requirements or being more lenient with the skills.')
                return redirect(url_for('upload_page'))

            session['candidate_results'] = candidate_results
            session['export_format'] = export_format

            flash(f'Successfully processed {processed_files} resumes. Skipped: {skipped_files}, Errors: {error_files}')
            return render_template('result.html', resumes=candidate_results, job_title=job_title, export_format=export_format)

        except Exception as e:
            error_msg = f"Unexpected error in upload_page: {str(e)}"
            logger.error(error_msg)
            logger.error(traceback.format_exc())
            flash('An unexpected error occurred. Please try again.')
            return redirect(url_for('upload_page'))

    return render_template('index.html')

@app.route('/filter_results', methods=['GET'])
def filter_results():
    candidate_results = session.get('candidate_results', [])
    search_term = request.args.get('skills', '').lower()

    if search_term:
        filtered_results = []
        for candidate in candidate_results:
            if (search_term in candidate['name'].lower() or
                search_term in candidate['email'].lower() or
                search_term in candidate['address'].lower() or
                any(search_term in skill.lower() for skill in candidate['skills'])):
                filtered_results.append(candidate)
        candidate_results = filtered_results

    return render_template('result.html', resumes=candidate_results)

@app.route('/export_excel', methods=['POST'])
def export_excel():
    candidate_results = session.get('candidate_results', [])
    if not candidate_results:
        flash('No results to export')
        return redirect(url_for('upload_page'))

    df = pd.DataFrame(candidate_results)
    df['final_score'] = df['final_score'].apply(lambda x: f"{x*100:.2f}%")
    df['skills'] = df['skills'].apply(lambda x: ', '.join(x))

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Resume Results', index=False)
        worksheet = writer.sheets['Resume Results']
        for i, col in enumerate(df.columns):
            max_length = max(df[col].astype(str).apply(len).max(), len(col)) + 2
            worksheet.set_column(i, i, max_length)
    output.seek(0)
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='resume_results.xlsx'
    )

@app.route('/export_pdf', methods=['POST'])
def export_pdf():
    candidate_results = session.get('candidate_results', [])
    if not candidate_results:
        flash('No results to export')
        return redirect(url_for('upload_page'))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []

    data = [['Name', 'Email', 'Address', 'Phone', 'Score', 'Experience', 'Skills']]
    for candidate in candidate_results:
        data.append([
            candidate['name'],
            candidate['email'],
            candidate['address'],
            candidate['phone'],
            f"{candidate['final_score']*100:.2f}%",
            str(candidate['experience']),
            ', '.join(candidate['skills'])
        ])

    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name='resume_results.pdf'
    )

if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    app.run(debug=True)
 