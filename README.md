# Background Removal Service 🎨

A cost-effective, self-hosted background removal service similar to remove.bg, built with FastAPI and Rembg. Perfect for integrating with other applications or running batch jobs locally.

## Features ✨

- 🚀 **Fast API endpoints** for real-time processing
- 🎯 **High-quality background removal** using AI (U2-Net model)
- 🎨 **Apply custom backgrounds** (solid colors or images)
- ✨ **Realistic shadow effects** - Perfect for vehicles and products!
- 📦 **Batch processing** for local/scheduled jobs
- 💰 **Cost-effective** - no per-image API fees
- 🔧 **Easy integration** with existing FastAPI applications
- 🖼️ **Multiple output formats** (PNG, JPEG, WebP)

## Installation 🛠️

### Prerequisites

- Python 3.8 or higher
- (Optional) CUDA-compatible GPU for faster processing

### Setup

1. **Clone or navigate to the project directory**:
```bash
cd /Users/apple/Documents/Git/removebg
```

2. **Create a virtual environment** (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
```

3. **Install dependencies**:

For **GPU support** (faster):
```bash
pip install -r requirements.txt
```

For **CPU only** (modify requirements.txt first):
```bash
# Change rembg[gpu] to rembg in requirements.txt
pip install -r requirements.txt
```

## Usage 📖

### 1. Run as FastAPI Service

Start the server:
```bash
python app.py
```

Or with uvicorn:
```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

#### API Documentation
- Interactive docs: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`

### 2. API Endpoints

#### Remove Background Only
```bash
curl -X POST "http://localhost:8000/remove-background" \
  -F "file=@image.jpg" \
  -F "output_format=png"
```

#### Remove Background and Apply Color
```bash
curl -X POST "http://localhost:8000/remove-and-replace" \
  -F "file=@image.jpg" \
  -F "background_color=#FFFFFF" \
  -F "output_format=png"
```

#### Remove Background and Apply Image
```bash
curl -X POST "http://localhost:8000/remove-and-replace" \
  -F "file=@image.jpg" \
  -F "background_image=@background.jpg" \
  -F "output_format=png"
```

#### Remove Background with Shadow Effect (Perfect for Vehicles!)
```bash
curl -X POST "http://localhost:8000/remove-and-replace" \
  -F "file=@vehicle.jpg" \
  -F "background_color=#FFFFFF" \
  -F "add_shadow=true" \
  -F "shadow_blur=20" \
  -F "shadow_opacity=150"
```

### 3. Batch Processing (Local/Scheduled)

Process multiple images at once:

```bash
# Basic usage - remove backgrounds only
python batch_process.py --input-dir ./images --output-dir ./output

# Apply white background
python batch_process.py --input-dir ./images --output-dir ./output --background-color "#FFFFFF"

# Apply custom image background
python batch_process.py --input-dir ./images --output-dir ./output --background-image bg.jpg

# Add realistic shadow effect (great for vehicles!)
python batch_process.py --input-dir ./images --output-dir ./output --background-color "#FFFFFF" --shadow

# TRANSPARENT background with shadow (PNG output)
python batch_process.py --input-dir ./images --output-dir ./output --shadow --output-format png

# Custom shadow settings (blur and opacity)
python batch_process.py --input-dir ./images --output-dir ./output --background-color "#FFFFFF" --shadow --shadow-blur 20 --shadow-opacity 180

# Use more workers for faster processing
python batch_process.py --input-dir ./images --output-dir ./output --workers 8

# Use different model (faster but lower quality)
python batch_process.py --input-dir ./images --output-dir ./output --model u2netp
```

#### Batch Processing Options:
- `--input-dir, -i`: Directory with input images
- `--output-dir, -o`: Directory for processed images
- `--background-color, -c`: Hex color code (e.g., #FF0000)
- `--background-image, -b`: Path to background image
- `--output-format, -f`: Output format (png, jpg, webp)
- `--shadow, -s`: Add realistic shadow effect (perfect for vehicles!)
- `--shadow-blur`: Shadow blur radius (default: 15)
- `--shadow-opacity`: Shadow opacity 0-255 (default: 128)
- `--workers, -w`: Number of parallel workers (default: 4)
- `--model, -m`: AI model to use (see Models section)

### 4. Integration with Other FastAPI Apps

```python
from fastapi import FastAPI
import httpx

app = FastAPI()

@app.post("/process-vendor-image")
async def process_vendor_image(image_url: str):
    # Download image from vendor
    async with httpx.AsyncClient() as client:
        response = await client.get(image_url)
        image_data = response.content
    
    # Send to background removal service
    files = {"file": ("image.jpg", image_data, "image/jpeg")}
    data = {"background_color": "#FFFFFF"}
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/remove-and-replace",
            files=files,
            data=data
        )
    
    return response.content
```

## Configuration ⚙️

### Environment Variables

Create a `.env` file:

```env
# Server settings
HOST=0.0.0.0
PORT=8000
DEBUG=False

# CORS settings
ALLOWED_ORIGINS=*

# Model selection
REMBG_MODEL=u2net

# File size limits
MAX_FILE_SIZE_MB=10

# Batch processing
BATCH_WORKERS=4
```

### Available Models

| Model | Speed | Quality | Use Case | Edge Detection |
|-------|-------|---------|----------|----------------|
| `u2net` (default) | Medium | **Best** | General purpose | **Excellent** - Best for vehicles |
| `u2netp` | Fast | Good | Quick processing | Good |
| `u2net_human_seg` | Medium | **Best** | Human portraits | **Excellent** |
| `u2net_cloth_seg` | Medium | **Best** | Clothing/fashion | **Excellent** |
| `silueta` | Fast | Good | Simple objects | Basic |

**💡 For highest quality vehicle images:** Use `u2net` (default) - it provides the best edge detection for complex shapes like cars.

Change model in `.env`:
```env
REMBG_MODEL=u2net_human_seg
```

## Scheduling Daily Batch Jobs 🕐

### Using Cron (macOS/Linux)

Edit crontab:
```bash
crontab -e
```

Add daily job at 2 AM:
```cron
0 2 * * * cd /Users/apple/Documents/Git/removebg && /path/to/venv/bin/python batch_process.py --input-dir ./images --output-dir ./output
```

### Using launchd (macOS)

Create `~/Library/LaunchAgents/com.backgroundremoval.daily.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.backgroundremoval.daily</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/venv/bin/python</string>
        <string>/Users/apple/Documents/Git/removebg/batch_process.py</string>
        <string>--input-dir</string>
        <string>./images</string>
        <string>--output-dir</string>
        <string>./output</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>2</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
</dict>
</plist>
```

Load the job:
```bash
launchctl load ~/Library/LaunchAgents/com.backgroundremoval.daily.plist
```

## Project Structure 📁

```
removebg/
├── app.py                  # FastAPI application
├── batch_process.py        # Batch processing script
├── config.py              # Configuration settings
├── utils.py               # Image processing utilities
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── .env                  # Environment variables (create this)
├── temp/                 # Temporary files (auto-created)
├── output/               # Default output directory (auto-created)
└── images/               # Place images here for batch processing
```

## Quality & Transparency Guide 🎨

### Getting the Best Quality Results

1. **Use the right model:**
   ```bash
   # For vehicles (best edge detection)
   --model u2net
   
   # For people
   --model u2net_human_seg
   ```

2. **Transparent Background (No White Background):**
   ```bash
   # Just DON'T specify --background-color
   python batch_process.py --input-dir ./images --output-dir ./output --shadow
   
   # This creates PNG with transparent background + shadow!
   ```

3. **Output Format Matters:**
   - **PNG**: Supports transparency, best for web, highest quality
   - **WebP**: Smaller file size, supports transparency
   - **JPEG**: No transparency, use only with background colors

### Common Quality Issues & Fixes

| Issue | Solution |
|-------|----------|
| White background instead of transparent | Remove `--background-color` parameter and use PNG format |
| Poor edge detection | Use `u2net` model (default) for best results |
| Rough edges | Already using best model; this is AI limitation |
| Shadow not visible | Use light background color like `#F5F5F5` or transparent PNG |

## Performance Tips 🚀

1. **Use GPU**: Install CUDA and use `rembg[gpu]` for 5-10x faster processing
2. **Adjust workers**: For batch processing, use `--workers N` where N = number of CPU cores
3. **Use u2netp model**: If speed is more important than quality
4. **Resize images**: Large images take longer; resize if high resolution isn't needed
5. **Batch processing**: Process multiple images during off-peak hours

## Cost Comparison 💰

| Service | 1,000 images/month | 10,000 images/month |
|---------|-------------------|---------------------|
| remove.bg API | ~$200 | ~$2,000 |
| Self-hosted (CPU) | ~$30 | ~$50 |
| Self-hosted (GPU) | ~$100 | ~$150 |

**Savings**: Up to 95% compared to remove.bg API!

## Troubleshooting 🔧

### Import errors
```bash
# Make sure you're in the virtual environment
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Out of memory
```bash
# Reduce batch workers
python batch_process.py --input-dir ./images --output-dir ./output --workers 2

# Or use lighter model
python batch_process.py --input-dir ./images --output-dir ./output --model u2netp
```

### Slow processing
```bash
# Use GPU version (if you have CUDA)
pip install rembg[gpu]

# Or use faster model
python batch_process.py --input-dir ./images --output-dir ./output --model u2netp
```

## Examples 🖼️

### Python Client Example

```python
import requests

# Remove background only
with open('image.jpg', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/remove-background', files=files)
    
with open('output.png', 'wb') as f:
    f.write(response.content)

# With white background
with open('image.jpg', 'rb') as f:
    files = {'file': f}
    data = {'background_color': '#FFFFFF'}
    response = requests.post('http://localhost:8000/remove-and-replace', 
                           files=files, data=data)
    
with open('output_white.png', 'wb') as f:
    f.write(response.content)
```

### JavaScript/Node.js Example

```javascript
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

const form = new FormData();
form.append('file', fs.createReadStream('image.jpg'));
form.append('background_color', '#FFFFFF');

axios.post('http://localhost:8000/remove-and-replace', form, {
    headers: form.getHeaders(),
    responseType: 'arraybuffer'
})
.then(response => {
    fs.writeFileSync('output.png', response.data);
})
.catch(error => {
    console.error('Error:', error);
});
```

## License 📄

This project uses open-source libraries:
- FastAPI (MIT)
- Rembg (MIT)
- Pillow (PIL License)

## Support 💬

For issues or questions:
1. Check the troubleshooting section
2. Review API docs at `http://localhost:8000/docs`
3. Check Rembg documentation: https://github.com/danielgatis/rembg

---

**Ready to save money and process images at scale!** 🚀
