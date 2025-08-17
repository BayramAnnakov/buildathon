from flask import Flask, request, jsonify, send_file, render_template_string
from flask_cors import CORS
import os
import tempfile
import json
import uuid
from werkzeug.utils import secure_filename
from openai import OpenAI
from pathlib import Path
import re
import base64
import logging
from datetime import datetime
import traceback
from io import BytesIO
from dotenv import load_dotenv
import threading
import time

load_dotenv()

# Configure logging
log_filename = f"app_v2_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info(f"Starting Voice-to-Slide V2 app, logging to {log_filename}")

app = Flask(__name__)
CORS(app)

# Initialize OpenAI client
try:
    client = OpenAI()
    logger.info("OpenAI client initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize OpenAI client: {str(e)}")
    raise

# Configure paths
# Use persistent directories in temp folder
UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'slide_uploads')
JOBS_FOLDER = os.path.join(tempfile.gettempdir(), 'slide_jobs')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(JOBS_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'mp3', 'wav', 'ogg', 'm4a', 'webm', 'mp4'}
app.config['MAX_CONTENT_LENGTH'] = 25 * 1024 * 1024  # 25MB max

# Job storage (in production, use Redis or database)
jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_job_status(job_id, status_data):
    """Save job status to file for persistence"""
    job_file = os.path.join(JOBS_FOLDER, f"{job_id}.json")
    with open(job_file, 'w') as f:
        json.dump(status_data, f)
    jobs[job_id] = status_data

def get_job_status(job_id):
    """Get job status from memory or file"""
    if job_id in jobs:
        return jobs[job_id]
    
    job_file = os.path.join(JOBS_FOLDER, f"{job_id}.json")
    if os.path.exists(job_file):
        with open(job_file, 'r') as f:
            jobs[job_id] = json.load(f)
            return jobs[job_id]
    
    return None

@app.route('/')
def index():
    return send_file('index_v2.html')

@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio():
    """Step 1: Quick transcription only"""
    try:
        logger.info("=== Starting transcription ===")
        
        if 'audio' not in request.files:
            logger.error("No audio file in request")
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        logger.info(f"Received file: {audio_file.filename}, content-type: {audio_file.content_type}")
        
        # Handle filename and extension
        original_filename = audio_file.filename or ''
        if original_filename and '.' in original_filename:
            ext = original_filename.rsplit('.', 1)[1].lower()
            base_name = secure_filename(original_filename.rsplit('.', 1)[0]) or 'audio'
            filename = f"{base_name}.{ext}"
        else:
            # Try to detect from content type
            content_type = audio_file.content_type or ''
            type_to_ext = {
                'audio/mp4': 'm4a',
                'audio/x-m4a': 'm4a',
                'audio/m4a': 'm4a',
                'audio/mpeg': 'mp3',
                'audio/mp3': 'mp3',
                'audio/wav': 'wav',
                'audio/x-wav': 'wav',
                'audio/webm': 'webm',
                'audio/ogg': 'ogg'
            }
            ext = type_to_ext.get(content_type, 'wav')
            filename = f"audio.{ext}"
        
        # Save and transcribe
        temp_path = os.path.join(UPLOAD_FOLDER, filename)
        audio_file.save(temp_path)
        file_size = os.path.getsize(temp_path)
        logger.info(f"File saved: {temp_path}, size: {file_size} bytes")
        
        # Transcribe with Whisper
        logger.info("Transcribing with OpenAI Whisper...")
        with open(temp_path, 'rb') as audio_file_obj:
            audio_data = audio_file_obj.read()
        
        audio_file_obj = BytesIO(audio_data)
        audio_file_obj.name = filename
        
        transcript_response = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file_obj,
            response_format="text"
        )
        
        transcript = transcript_response
        logger.info(f"Transcription successful, length: {len(transcript)} chars")
        
        # Calculate estimates
        word_count = len(transcript.split())
        estimated_slides = min(max(5, word_count // 120), 10)  # 120 words per slide average
        
        # Clean up
        os.remove(temp_path)
        
        return jsonify({
            'success': True,
            'transcript': transcript,
            'word_count': word_count,
            'estimated_slides': estimated_slides,
            'processing_time': 2.5  # Average transcription time
        })
        
    except Exception as e:
        logger.error(f"Transcription error: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate-slides', methods=['POST'])
def generate_slides():
    """Step 2: Generate slides asynchronously"""
    try:
        data = request.json
        transcript = data.get('transcript', '')
        options = data.get('options', {})
        
        if not transcript:
            return jsonify({'error': 'No transcript provided'}), 400
        
        # Create job
        job_id = str(uuid.uuid4())
        job_status = {
            'id': job_id,
            'status': 'processing',
            'stage': 'initializing',
            'progress': 0,
            'slides': [],
            'error': None,
            'created_at': datetime.now().isoformat(),
            'options': options
        }
        
        save_job_status(job_id, job_status)
        
        # Start async processing
        thread = threading.Thread(
            target=process_slides_async,
            args=(job_id, transcript, options)
        )
        thread.start()
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'estimated_time': 180 if options.get('generate_images') else 30
        })
        
    except Exception as e:
        logger.error(f"Generate slides error: {str(e)}")
        return jsonify({'error': str(e)}), 500

def process_slides_async(job_id, transcript, options):
    """Process slides in background"""
    try:
        job_status = get_job_status(job_id)
        
        # Stage 1: Generate slide content
        job_status['stage'] = 'generating_content'
        job_status['progress'] = 20
        save_job_status(job_id, job_status)
        
        slides = generate_slide_content(transcript, options)
        
        job_status['slides'] = slides
        job_status['stage'] = 'content_ready'
        job_status['progress'] = 40
        job_status['images_completed'] = 0
        job_status['images_total'] = len([s for s in slides if s.get('image_prompt')])
        save_job_status(job_id, job_status)
        
        # Stage 2: Generate images in parallel if requested
        if options.get('generate_images', False):
            job_status['stage'] = 'generating_images'
            save_job_status(job_id, job_status)
            
            from concurrent.futures import ThreadPoolExecutor, as_completed
            
            def generate_image_for_slide(index, slide):
                """Generate image for a single slide"""
                if not slide.get('image_prompt'):
                    return index, None
                    
                logger.info(f"Starting image generation for slide {index+1}")
                try:
                    image_data = generate_slide_image(slide['image_prompt'])
                    logger.info(f"Completed image generation for slide {index+1}")
                    return index, image_data
                except Exception as img_error:
                    logger.warning(f"Image generation failed for slide {index+1}: {img_error}")
                    return index, None
            
            # Use ThreadPoolExecutor for parallel image generation
            with ThreadPoolExecutor(max_workers=3) as executor:
                # Submit all image generation tasks
                future_to_slide = {}
                for i, slide in enumerate(slides):
                    if slide.get('image_prompt'):
                        future = executor.submit(generate_image_for_slide, i, slide)
                        future_to_slide[future] = i
                
                # Process completed images as they finish
                images_completed = 0
                for future in as_completed(future_to_slide):
                    slide_index = future_to_slide[future]
                    try:
                        index, image_data = future.result()
                        slides[index]['image'] = image_data
                        
                        # Update progress and save slide with image immediately
                        images_completed += 1
                        job_status['images_completed'] = images_completed
                        job_status['progress'] = 40 + (50 * images_completed / job_status['images_total'])
                        job_status['slides'] = slides  # Update slides with new image
                        save_job_status(job_id, job_status)
                        
                        logger.info(f"Saved image for slide {index+1}, progress: {images_completed}/{job_status['images_total']}")
                    except Exception as e:
                        logger.error(f"Error processing image future for slide {slide_index+1}: {e}")
                        slides[slide_index]['image'] = None
        
        # Stage 3: Generate presentation HTML
        job_status['stage'] = 'finalizing'
        job_status['progress'] = 90
        save_job_status(job_id, job_status)
        
        theme = job_status.get('theme', 'default')
        presentation_html = create_presentation(slides, theme)
        pdf_html = create_pdf_version(slides)
        
        # Save presentations
        presentation_path = os.path.join(UPLOAD_FOLDER, f"{job_id}_presentation.html")
        pdf_path = os.path.join(UPLOAD_FOLDER, f"{job_id}_pdf.html")
        
        with open(presentation_path, 'w') as f:
            f.write(presentation_html)
        with open(pdf_path, 'w') as f:
            f.write(pdf_html)
        
        # Complete
        job_status['status'] = 'completed'
        job_status['stage'] = 'done'
        job_status['progress'] = 100
        job_status['presentation_path'] = presentation_path
        job_status['pdf_path'] = pdf_path
        save_job_status(job_id, job_status)
        
        logger.info(f"Job {job_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Job {job_id} failed: {str(e)}")
        job_status = get_job_status(job_id)
        job_status['status'] = 'failed'
        job_status['error'] = str(e)
        save_job_status(job_id, job_status)

@app.route('/api/job-status/<job_id>', methods=['GET'])
def check_job_status(job_id):
    """Check the status of a slide generation job"""
    job_status = get_job_status(job_id)
    
    if not job_status:
        return jsonify({'error': 'Job not found'}), 404
    
    return jsonify(job_status)

@app.route('/api/regenerate-image', methods=['POST'])
def regenerate_image():
    """Regenerate a single slide's image"""
    try:
        data = request.json
        job_id = data.get('job_id')
        slide_index = data.get('slide_index')
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        slide = job_status['slides'][slide_index]
        if slide.get('image_prompt'):
            image_data = generate_slide_image(slide['image_prompt'])
            slide['image'] = image_data
            save_job_status(job_id, job_status)
            
            return jsonify({'success': True, 'image': image_data})
        
        return jsonify({'error': 'No image prompt for this slide'}), 400
        
    except Exception as e:
        logger.error(f"Regenerate image error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/presentation/<job_id>')
def view_presentation(job_id):
    """View the generated presentation"""
    job_status = get_job_status(job_id)
    if job_status and job_status.get('slides'):
        # Generate or regenerate if needed
        if not job_status.get('presentation_path') or not os.path.exists(job_status.get('presentation_path', '')):
            logger.info(f"Regenerating presentation for job {job_id}")
            theme = job_status.get('theme', 'default')
            presentation_html = create_presentation(job_status['slides'], theme)
            
            # Save to new path
            presentation_path = os.path.join(UPLOAD_FOLDER, f"{job_id}_presentation.html")
            with open(presentation_path, 'w') as f:
                f.write(presentation_html)
            
            # Update job status with new path
            job_status['presentation_path'] = presentation_path
            job_status['status'] = 'completed'  # Mark as completed if it has slides
            save_job_status(job_id, job_status)
            
        return send_file(job_status['presentation_path'])
    return "Presentation not found", 404

@app.route('/pdf/<job_id>')
def download_pdf(job_id):
    """Download the PDF version"""
    job_status = get_job_status(job_id)
    if job_status and job_status.get('slides'):
        # Generate or regenerate if needed
        if not job_status.get('pdf_path') or not os.path.exists(job_status.get('pdf_path', '')):
            logger.info(f"Regenerating PDF for job {job_id}")
            pdf_html = create_pdf_version(job_status['slides'])
            
            # Save to new path
            pdf_path = os.path.join(UPLOAD_FOLDER, f"{job_id}_pdf.html")
            with open(pdf_path, 'w') as f:
                f.write(pdf_html)
            
            # Update job status with new path
            job_status['pdf_path'] = pdf_path
            job_status['status'] = 'completed'  # Mark as completed if it has slides
            save_job_status(job_id, job_status)
            
        return send_file(job_status['pdf_path'])
    return "PDF not found", 404

@app.route('/api/update-slide', methods=['POST'])
def update_slide():
    """Update a single slide's content"""
    try:
        data = request.json
        job_id = data.get('job_id')
        slide_index = data.get('slide_index')
        updates = data.get('updates', {})
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        # Update slide content
        if 0 <= slide_index < len(job_status['slides']):
            slide = job_status['slides'][slide_index]
            if 'title' in updates:
                slide['title'] = updates['title']
            if 'content' in updates:
                slide['content'] = updates['content']
            if 'speaker_notes' in updates:
                slide['speaker_notes'] = updates['speaker_notes']
            
            save_job_status(job_id, job_status)
            
            # Regenerate presentation files
            theme = job_status.get('theme', 'default')
            presentation_html = create_presentation(job_status['slides'], theme)
            pdf_html = create_pdf_version(job_status['slides'])
            
            with open(job_status['presentation_path'], 'w') as f:
                f.write(presentation_html)
            with open(job_status['pdf_path'], 'w') as f:
                f.write(pdf_html)
            
            return jsonify({'success': True, 'slide': slide})
        
        return jsonify({'error': 'Invalid slide index'}), 400
        
    except Exception as e:
        logger.error(f"Update slide error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/reorder-slides', methods=['POST'])
def reorder_slides():
    """Reorder slides"""
    try:
        data = request.json
        job_id = data.get('job_id')
        new_order = data.get('order', [])
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        # Reorder slides based on new indices
        old_slides = job_status['slides']
        new_slides = []
        for index in new_order:
            if 0 <= index < len(old_slides):
                new_slides.append(old_slides[index])
        
        job_status['slides'] = new_slides
        save_job_status(job_id, job_status)
        
        # Regenerate presentation files
        theme = job_status.get('theme', 'default')
        presentation_html = create_presentation(job_status['slides'], theme)
        pdf_html = create_pdf_version(job_status['slides'])
        
        with open(job_status['presentation_path'], 'w') as f:
            f.write(presentation_html)
        with open(job_status['pdf_path'], 'w') as f:
            f.write(pdf_html)
        
        return jsonify({'success': True, 'slides': new_slides})
        
    except Exception as e:
        logger.error(f"Reorder slides error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete-slide', methods=['POST'])
def delete_slide():
    """Delete a slide"""
    try:
        data = request.json
        job_id = data.get('job_id')
        slide_index = data.get('slide_index')
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        if len(job_status['slides']) <= 1:
            return jsonify({'error': 'Cannot delete the last slide'}), 400
        
        if 0 <= slide_index < len(job_status['slides']):
            job_status['slides'].pop(slide_index)
            save_job_status(job_id, job_status)
            
            # Regenerate presentation files
            theme = job_status.get('theme', 'default')
            presentation_html = create_presentation(job_status['slides'], theme)
            pdf_html = create_pdf_version(job_status['slides'])
            
            with open(job_status['presentation_path'], 'w') as f:
                f.write(presentation_html)
            with open(job_status['pdf_path'], 'w') as f:
                f.write(pdf_html)
            
            return jsonify({'success': True, 'slides': job_status['slides']})
        
        return jsonify({'error': 'Invalid slide index'}), 400
        
    except Exception as e:
        logger.error(f"Delete slide error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/duplicate-slide', methods=['POST'])
def duplicate_slide():
    """Duplicate a slide"""
    try:
        data = request.json
        job_id = data.get('job_id')
        slide_index = data.get('slide_index')
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        if 0 <= slide_index < len(job_status['slides']):
            slide_copy = job_status['slides'][slide_index].copy()
            slide_copy['title'] = slide_copy['title'] + ' (Copy)'
            job_status['slides'].insert(slide_index + 1, slide_copy)
            save_job_status(job_id, job_status)
            
            # Regenerate presentation files
            theme = job_status.get('theme', 'default')
            presentation_html = create_presentation(job_status['slides'], theme)
            pdf_html = create_pdf_version(job_status['slides'])
            
            with open(job_status['presentation_path'], 'w') as f:
                f.write(presentation_html)
            with open(job_status['pdf_path'], 'w') as f:
                f.write(pdf_html)
            
            return jsonify({'success': True, 'slides': job_status['slides']})
        
        return jsonify({'error': 'Invalid slide index'}), 400
        
    except Exception as e:
        logger.error(f"Duplicate slide error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/add-slide', methods=['POST'])
def add_slide():
    """Add a new slide"""
    try:
        data = request.json
        job_id = data.get('job_id')
        position = data.get('position', -1)  # -1 means append at end
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        new_slide = {
            'title': 'New Slide',
            'content': '• Add your first point\n• Add your second point\n• Add your third point',
            'speaker_notes': 'Add speaker notes here',
            'image_prompt': '',
            'image': None
        }
        
        if position == -1 or position >= len(job_status['slides']):
            job_status['slides'].append(new_slide)
        else:
            job_status['slides'].insert(position, new_slide)
        
        save_job_status(job_id, job_status)
        
        # Regenerate presentation files
        theme = job_status.get('theme', 'default')
        presentation_html = create_presentation(job_status['slides'], theme)
        pdf_html = create_pdf_version(job_status['slides'])
        
        with open(job_status['presentation_path'], 'w') as f:
            f.write(presentation_html)
        with open(job_status['pdf_path'], 'w') as f:
            f.write(pdf_html)
        
        return jsonify({'success': True, 'slides': job_status['slides']})
        
    except Exception as e:
        logger.error(f"Add slide error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/enhance-content', methods=['POST'])
def enhance_content():
    """Use AI to enhance slide content"""
    try:
        data = request.json
        job_id = data.get('job_id')
        slide_index = data.get('slide_index')
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        if 0 <= slide_index < len(job_status['slides']):
            slide = job_status['slides'][slide_index]
            
            prompt = f"""
            Improve this presentation slide to be more engaging and professional:
            
            Title: {slide['title']}
            Content: {slide['content']}
            
            Provide improved versions with:
            1. A more engaging title (max 6 words)
            2. Clearer, more impactful bullet points (3-4 points, max 15 words each)
            3. Enhanced speaker notes (2-3 sentences)
            
            Format as JSON with keys: title, bullets (array), speaker_notes
            """
            
            response = client.chat.completions.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are a presentation expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            enhanced = response.choices[0].message.content
            enhanced = enhanced.strip()
            if enhanced.startswith('```json'):
                enhanced = enhanced[7:]
            if enhanced.startswith('```'):
                enhanced = enhanced[3:]
            if enhanced.endswith('```'):
                enhanced = enhanced[:-3]
            
            enhanced_data = json.loads(enhanced)
            
            suggestions = {
                'title': enhanced_data.get('title', slide['title']),
                'content': '\n'.join([f"• {bullet}" for bullet in enhanced_data.get('bullets', [])]),
                'speaker_notes': enhanced_data.get('speaker_notes', slide['speaker_notes'])
            }
            
            return jsonify({'success': True, 'suggestions': suggestions})
        
        return jsonify({'error': 'Invalid slide index'}), 400
        
    except Exception as e:
        logger.error(f"Enhance content error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/change-theme', methods=['POST'])
def change_theme():
    """Change presentation theme"""
    try:
        data = request.json
        job_id = data.get('job_id')
        theme = data.get('theme', 'default')
        
        job_status = get_job_status(job_id)
        if not job_status:
            return jsonify({'error': 'Job not found'}), 404
        
        # Store theme preference
        job_status['theme'] = theme
        save_job_status(job_id, job_status)
        
        # Regenerate presentation with new theme
        presentation_html = create_presentation(job_status['slides'], theme)
        pdf_html = create_pdf_version(job_status['slides'])
        
        with open(job_status['presentation_path'], 'w') as f:
            f.write(presentation_html)
        with open(job_status['pdf_path'], 'w') as f:
            f.write(pdf_html)
        
        return jsonify({'success': True, 'theme': theme})
        
    except Exception as e:
        logger.error(f"Change theme error: {str(e)}")
        return jsonify({'error': str(e)}), 500

def generate_slide_content(transcript, options):
    """Generate slide content using GPT-4.1"""
    
    num_slides = options.get('num_slides', 7)
    include_speaker_notes = options.get('speaker_notes', True)
    
    prompt = f"""
    Create a presentation with exactly {num_slides} slides from this transcript.
    
    Format your response as a JSON array of slides, where each slide has:
    - title: A concise, engaging title (max 6 words)
    - bullets: An array of 3-4 bullet points (each max 15 words)
    {"- speaker_notes: Detailed speaker notes (2-3 sentences)" if include_speaker_notes else ""}
    {"- image_prompt: A descriptive prompt for generating a relevant image (20-50 words, visual and specific)" if options.get('generate_images') else ""}
    
    Make the slides clear, professional, and well-structured.
    Focus on key points and main ideas.
    
    Transcript:
    {transcript}
    
    Respond with ONLY the JSON array, no other text.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "You are a professional presentation designer."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        slides_json = response.choices[0].message.content
        slides_json = slides_json.strip()
        if slides_json.startswith('```json'):
            slides_json = slides_json[7:]
        if slides_json.startswith('```'):
            slides_json = slides_json[3:]
        if slides_json.endswith('```'):
            slides_json = slides_json[:-3]
        
        slides_data = json.loads(slides_json)
        
        # Convert to our format
        slides = []
        for slide in slides_data:
            content = '\n'.join([f"• {bullet}" for bullet in slide.get('bullets', [])])
            slides.append({
                'title': slide.get('title', 'Slide'),
                'content': content,
                'speaker_notes': slide.get('speaker_notes', ''),
                'image_prompt': slide.get('image_prompt', ''),
                'image': None
            })
        
        return slides
        
    except Exception as e:
        logger.error(f"Error generating slides: {str(e)}")
        raise

def generate_slide_image(prompt):
    """Generate an image for a slide using gpt-image-1"""
    try:
        cleaned_prompt = prompt[:1000] if len(prompt) > 1000 else prompt
        
        response = client.images.generate(
            model="gpt-image-1",
            prompt=cleaned_prompt,
            n=1,
            size="1024x1024",
            background="transparent",
            quality="high",
            output_format="png"
        )
        
        image_b64 = response.data[0].b64_json
        return f"data:image/png;base64,{image_b64}"
        
    except Exception as e:
        logger.warning(f"Error generating image: {str(e)}")
        return None

def create_presentation(slides, theme='default'):
    """Create HTML presentation using reveal.js"""
    
    # Theme definitions
    themes = {
        'default': {
            'bg': '#ffffff',
            'text': '#333333',
            'heading': '#2c3e50',
            'accent': '#667eea',
            'font': '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        },
        'corporate': {
            'bg': '#f8f9fa',
            'text': '#2c3e50',
            'heading': '#1e3a8a',
            'accent': '#3b82f6',
            'font': '"Helvetica Neue", Arial, sans-serif'
        },
        'creative': {
            'bg': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            'text': '#ffffff',
            'heading': '#ffffff',
            'accent': '#fbbf24',
            'font': '"Poppins", "Segoe UI", sans-serif'
        },
        'minimal': {
            'bg': '#ffffff',
            'text': '#4a5568',
            'heading': '#1a202c',
            'accent': '#ed8936',
            'font': '"Inter", -apple-system, sans-serif'
        },
        'dark': {
            'bg': '#1a1a2e',
            'text': '#e0e0e0',
            'heading': '#f39c12',
            'accent': '#e74c3c',
            'font': '"SF Pro Display", -apple-system, sans-serif'
        },
        'academic': {
            'bg': '#fefefe',
            'text': '#2c3e50',
            'heading': '#34495e',
            'accent': '#27ae60',
            'font': '"Georgia", "Times New Roman", serif'
        }
    }
    
    current_theme = themes.get(theme, themes['default'])
    
    html_template = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generated Presentation</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@4.3.1/dist/reveal.css">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@4.3.1/dist/theme/white.css">
    <style>
        /* Theme-specific styles */
        .reveal {
            background: ''' + current_theme['bg'] + ''';
            font-family: ''' + current_theme['font'] + ''';
        }
        .reveal .slides {
            text-align: left;
            color: ''' + current_theme['text'] + ''';
        }
        .reveal .slides section {
            top: 0 !important;
            padding: 20px;
            background: ''' + current_theme['bg'] + ''';
        }
        .reveal h2 { 
            color: ''' + current_theme['heading'] + '''; 
            text-align: center;
            font-size: 2em !important;
            margin-bottom: 30px;
            font-family: ''' + current_theme['font'] + ''';
        }
        .reveal ul { 
            display: block; 
            margin-left: 1em;
            font-size: 0.9em;
        }
        .reveal li { 
            margin: 0.5em 0; 
            font-size: 1.1em;
            line-height: 1.4;
            color: ''' + current_theme['text'] + ''';
        }
        .slide-image { 
            max-width: 45%; 
            max-height: 350px; 
            margin: 20px auto; 
            display: block; 
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        /* Ensure content fits on screen */
        .reveal .slide-content {
            max-height: 100vh;
            overflow-y: auto;
        }
        /* Theme accent colors */
        .reveal .progress {
            color: ''' + current_theme['accent'] + ''';
        }
        .reveal .controls button {
            color: ''' + current_theme['accent'] + ''';
        }
    </style>
</head>
<body>
    <div class="reveal">
        <div class="slides">%%SLIDES%%</div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/reveal.js@4.3.1/dist/reveal.js"></script>
    <script>
        Reveal.initialize({
            hash: true,
            controls: true,
            progress: true,
            center: false,
            transition: 'slide',
            width: '100%',
            height: '100%',
            margin: 0.04,
            minScale: 0.2,
            maxScale: 2.0,
            autoSlide: 0,
            mouseWheel: false,
            disableLayout: false
        });
    </script>
</body>
</html>'''
    
    slides_html = ''
    for slide in slides:
        slide_content = slide['content'].replace('•', '<li>').replace('\n<li>', '</li><li>')
        if '<li>' in slide_content:
            slide_content = f'<ul>{slide_content}</li></ul>'
        
        image_html = f'<img src="{slide["image"]}" class="slide-image">' if slide.get('image') else ''
        
        slides_html += f'''
        <section>
            <div class="slide-content">
                <h2>{slide['title']}</h2>
                {image_html}
                {slide_content}
            </div>
            <aside class="notes">{slide['speaker_notes']}</aside>
        </section>
        '''
    
    return html_template.replace('%%SLIDES%%', slides_html)

def create_pdf_version(slides):
    """Create a printable HTML version"""
    
    html_template = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Presentation - PDF Version</title>
    <style>
        @page { size: A4; margin: 0; }
        body { font-family: Arial, sans-serif; margin: 0; padding: 0; }
        .slide {
            page-break-after: always;
            min-height: 100vh;
            padding: 60px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        h2 { color: #2c3e50; font-size: 2.5em; text-align: center; margin-bottom: 40px; }
        ul { line-height: 2; font-size: 1.3em; max-width: 800px; margin: 0 auto; }
        li { margin: 20px 0; }
        .slide-image { max-width: 500px; max-height: 350px; margin: 20px auto; display: block; }
        .speaker-notes {
            margin-top: auto;
            padding: 20px;
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            font-style: italic;
            font-size: 0.9em;
        }
        @media print { .speaker-notes { display: none; } }
    </style>
</head>
<body>%%SLIDES%%</body>
</html>'''
    
    slides_html = ''
    for slide in slides:
        slide_content = slide['content'].replace('•', '<li>').replace('\n<li>', '</li><li>')
        if '<li>' in slide_content:
            slide_content = f'<ul>{slide_content}</li></ul>'
        
        image_html = f'<img src="{slide["image"]}" class="slide-image">' if slide.get('image') else ''
        
        slides_html += f'''
        <div class="slide">
            <h2>{slide['title']}</h2>
            {image_html}
            {slide_content}
            <div class="speaker-notes">
                <h4>Speaker Notes:</h4>
                {slide['speaker_notes']}
            </div>
        </div>
        '''
    
    return html_template.replace('%%SLIDES%%', slides_html)

if __name__ == '__main__':
    app.run(debug=True, port=5010)