# YouTube Video Search Website

A simple YouTube video search website built with Python Flask and yt-dlp for video proxying. No login required, no data collected.

## Features

- **Video Search**: Search YouTube videos with the YouTube Data API
- **Video Information Display**: Shows video title, channel name, published date, thumbnail, view count, and description
- **Copy Link**: One-click button to copy video links
- **Infinite Scroll**: 10 results per page with automatic pagination
- **Video/Thumbnail Proxy**: All media is proxied through the server using yt-dlp
- **Responsive Design**: Works on desktop and mobile devices

## Requirements

- Python 3.8+
- FFmpeg (required by yt-dlp for video processing)

## Installation

1. Clone or download this project
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install FFmpeg:
   - **Windows**: Download from https://ffmpeg.org/download.html and add to PATH
   - **macOS**: `brew install ffmpeg`
   - **Linux**: `sudo apt-get install ffmpeg` or `sudo yum install ffmpeg`

## Usage

1. Set up your environment variables (API key is already included in `.env`):
   ```bash
   # The API key is already set in the .env file
   # If you want to use your own, edit the .env file
   YOUTUBE_API_KEY=your_api_key_here
   ```

2. Run the application:
   ```bash
   python app.py
   ```

3. Open your browser and navigate to `http://localhost:5000`

## API Endpoints

- `GET /` - Main search interface
- `GET /search?q=query&pageToken=token` - Search YouTube videos
- `GET /proxy/thumbnail/<video_id>` - Proxy video thumbnails
- `GET /proxy/video/<video_id>` - Proxy video content

## Project Structure

```
youtube-search/
├── app.py                 # Flask application main file
├── requirements.txt       # Python dependencies
├── .env                  # Environment variables (API key)
├── templates/
│   └── index.html        # Frontend HTML template
└── README.md             # This file
```

## How it Works

1. **Search**: Uses YouTube Data API v3 to search for videos
2. **Proxy**: yt-dlp fetches video thumbnails and streams video content through the server
3. **Frontend**: Modern responsive interface with infinite scroll
4. **Privacy**: No user data is collected, all requests go through your server

## Notes

- The application limits video quality to 720p to manage bandwidth
- Thumbnails are processed and optimized before serving
- Video streaming is handled through yt-dlp's format selection
- The API key is included but you can replace it with your own from Google Cloud Console

## Troubleshooting

- **FFmpeg not found**: Make sure FFmpeg is installed and in your system PATH
- **API quota exceeded**: YouTube API has daily limits, you may need to wait or use a different API key
- **Video proxy fails**: Some videos may not be available for proxying due to YouTube's restrictions
