import os
import requests
import yt_dlp
from flask import Flask, render_template, request, jsonify, send_file, Response
from dotenv import load_dotenv
import tempfile
import io
from PIL import Image
import re
from urllib.parse import urlparse

load_dotenv()

app = Flask(__name__)

YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY')
YOUTUBE_API_URL = 'https://www.googleapis.com/youtube/v3/search'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search_videos():
    query = request.args.get('q', '')
    page_token = request.args.get('pageToken', '')
    
    if not query:
        return jsonify({'error': 'Query parameter is required'}), 400
    
    params = {
        'part': 'snippet',
        'q': query,
        'type': 'video',
        'maxResults': 50,
        'key': YOUTUBE_API_KEY,
        'pageToken': page_token
    }
    
    try:
        response = requests.get(YOUTUBE_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Get video statistics for view counts
        video_ids = []
        for item in data.get('items', []):
            if item['id'].get('videoId'):
                video_ids.append(item['id']['videoId'])
        
        if video_ids:
            stats_params = {
                'part': 'statistics',
                'id': ','.join(video_ids),
                'key': YOUTUBE_API_KEY
            }
            stats_response = requests.get('https://www.googleapis.com/youtube/v3/videos', params=stats_params)
            stats_response.raise_for_status()
            stats_data = stats_response.json()
            
            # Map statistics to videos
            stats_map = {}
            for item in stats_data.get('items', []):
                stats_map[item['id']] = item['statistics']
            
            # Add statistics to video data
            for item in data.get('items', []):
                video_id = item['id'].get('videoId')
                if video_id and video_id in stats_map:
                    item['statistics'] = stats_map[video_id]
        
        return jsonify(data)
    
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'API request failed: {str(e)}'}), 500

@app.route('/proxy/thumbnail/<video_id>')
def proxy_thumbnail(video_id):
    try:
        # Get thumbnail URL using yt-dlp
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f'https://www.youtube.com/watch?v={video_id}', download=False)
            thumbnail_url = info.get('thumbnail')
            
            if not thumbnail_url:
                return jsonify({'error': 'Thumbnail not found'}), 404
            
            # Download and serve thumbnail
            response = requests.get(thumbnail_url, timeout=10)
            response.raise_for_status()
            
            # Process image to ensure it's valid
            img = Image.open(io.BytesIO(response.content))
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='JPEG', quality=85)
            img_buffer.seek(0)
            
            return send_file(
                img_buffer,
                mimetype='image/jpeg',
                as_attachment=False,
                download_name=f'{video_id}_thumbnail.jpg'
            )
    
    except Exception as e:
        return jsonify({'error': f'Failed to proxy thumbnail: {str(e)}'}), 500

@app.route('/proxy/video/<video_id>')
def proxy_video(video_id):
    try:
        # Get video info using yt-dlp
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'format': 'best[height<=720]/best',  # Limit to 720p for bandwidth, fallback to best
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f'https://www.youtube.com/watch?v={video_id}', download=False)
            
            if not info:
                return jsonify({'error': 'Video not found or unavailable'}), 404
            
            # Get the best format URL
            formats = info.get('formats', [])
            best_format = None
            
            # Try to find format with both video and audio
            for fmt in formats:
                has_video = fmt.get('vcodec') != 'none' and fmt.get('vcodec') is not None
                has_audio = fmt.get('acodec') != 'none' and fmt.get('acodec') is not None
                if has_video and has_audio:
                    if best_format is None or fmt.get('height', 0) > best_format.get('height', 0):
                        best_format = fmt
            
            # If no combined format found, try just video formats
            if not best_format:
                for fmt in formats:
                    if fmt.get('vcodec') != 'none' and fmt.get('vcodec') is not None:
                        if best_format is None or fmt.get('height', 0) > best_format.get('height', 0):
                            best_format = fmt
            
            if not best_format:
                return jsonify({'error': 'No suitable video format found'}), 404
            
            video_url = best_format['url']
            
            # Stream the video
            def generate():
                try:
                    with requests.get(video_url, stream=True, timeout=30) as r:
                        r.raise_for_status()
                        for chunk in r.iter_content(chunk_size=8192):
                            if chunk:
                                yield chunk
                except requests.exceptions.RequestException as e:
                    app.logger.error(f"Error streaming video {video_id}: {str(e)}")
                    return
            
            return Response(
                generate(),
                mimetype=best_format.get('mimetype', 'video/mp4'),
                headers={
                    'Content-Disposition': 'inline',
                    'Accept-Ranges': 'bytes'
                }
            )
    
    except yt_dlp.utils.DownloadError as e:
        app.logger.error(f"yt-dlp error for video {video_id}: {str(e)}")
        return jsonify({'error': 'Video not available for proxying'}), 403
    except Exception as e:
        app.logger.error(f"Failed to proxy video {video_id}: {str(e)}")
        return jsonify({'error': f'Failed to proxy video: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
