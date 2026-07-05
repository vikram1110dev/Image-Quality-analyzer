import io
import math
import numpy as np
import cv2
from PIL import Image
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Image Analyzer API")

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def analyze_image_quality(image_bytes: bytes):
    # Convert bytes to PIL Image, then to OpenCV format (BGR)
    try:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as e:
        raise ValueError("Invalid image file format.")
    
    # Store dimensions
    width, height = pil_image.size
    
    # Convert to numpy array (RGB to BGR for OpenCV compatibility)
    open_cv_image = np.array(pil_image)
    open_cv_image = open_cv_image[:, :, ::-1].copy() # Convert RGB to BGR
    
    # Convert to grayscale for quality analysis
    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
    
    # 1. Sharpness/Blur Analysis (Laplacian Variance method)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    # Normalize sharpness: Laplacian variance of 200+ is generally considered sharp.
    # We will use logarithmic or linear mapping capped at 100.
    # 0 -> 0, 100 -> 70, 300 -> 100
    if laplacian_var <= 0:
        sharpness_score = 0
    else:
        sharpness_score = min(100.0, float(100 * (1 - math.exp(-laplacian_var / 80.0))))
    sharpness_score = round(sharpness_score, 1)

    # 2. Brightness/Exposure Analysis
    mean_brightness = float(np.mean(gray))
    # Ideal brightness is around 127 (range 0-255).
    # Calculate score based on distance from the ideal midpoint (127.5)
    brightness_dev = abs(mean_brightness - 127.5)
    brightness_score = max(0.0, 100.0 - (brightness_dev / 127.5) * 100.0)
    brightness_score = round(brightness_score, 1)

    # 3. Contrast Analysis (Standard Deviation of pixels)
    contrast_val = float(np.std(gray))
    # Contrast value (std dev) usually ranges from 0 to 127.
    # An image with a standard deviation of 60+ generally has good contrast.
    contrast_score = min(100.0, float((contrast_val / 65.0) * 100.0))
    contrast_score = round(contrast_score, 1)

    # 4. Noise Estimation
    # Compute the average difference between the image and a smoothed version of itself
    blurred = cv2.medianBlur(gray, 3)
    noise_diff = cv2.absdiff(gray, blurred)
    noise_mean = float(np.mean(noise_diff))
    # noise_mean ranges usually from 0 (no noise) to 20+ (extremely noisy/textured)
    # A value of < 1 is very clean, > 5 starts getting noisy.
    noise_score = max(0.0, 100.0 - (noise_mean * 15.0))
    noise_score = round(noise_score, 1)

    # Overall Score calculation (Weighted combination)
    # Blur: 40%, Contrast: 25%, Brightness: 20%, Noise: 15%
    overall_score = (sharpness_score * 0.40) + (contrast_score * 0.25) + (brightness_score * 0.20) + (noise_score * 0.15)
    overall_score = round(overall_score, 1)

    # Determine tags and qualitative feedback comments
    comments = []
    
    # Sharpness tags
    if sharpness_score < 30:
        comments.append({"metric": "Blur", "status": "poor", "text": "Very Blurry: The image lacks focus and fine details."})
    elif sharpness_score < 60:
        comments.append({"metric": "Blur", "status": "fair", "text": "Slightly Blurry: The image could be sharper."})
    else:
        comments.append({"metric": "Blur", "status": "good", "text": "Sharp: The image has good focus and detail."})
        
    # Brightness tags
    if mean_brightness < 60:
        comments.append({"metric": "Exposure", "status": "poor", "text": "Too Dark: Underexposed, details in shadows are lost."})
    elif mean_brightness > 200:
        comments.append({"metric": "Exposure", "status": "poor", "text": "Too Bright: Overexposed, highlights are blown out."})
    elif mean_brightness < 90:
        comments.append({"metric": "Exposure", "status": "fair", "text": "Slightly Dark: A bit underexposed."})
    elif mean_brightness > 165:
        comments.append({"metric": "Exposure", "status": "fair", "text": "Slightly Bright: A bit overexposed."})
    else:
        comments.append({"metric": "Exposure", "status": "good", "text": "Well Exposed: Balanced lighting and brightness."})

    # Contrast tags
    if contrast_score < 40:
        comments.append({"metric": "Contrast", "status": "poor", "text": "Low Contrast: Colors look washed out or flat."})
    elif contrast_score < 70:
        comments.append({"metric": "Contrast", "status": "fair", "text": "Moderate Contrast: Acceptable, but colors could pop more."})
    else:
        comments.append({"metric": "Contrast", "status": "good", "text": "Good Contrast: Rich range of colors and tones."})

    # Noise tags
    if noise_score < 45:
        comments.append({"metric": "Noise", "status": "poor", "text": "Very Noisy: Visible pixelation or grain."})
    elif noise_score < 75:
        comments.append({"metric": "Noise", "status": "fair", "text": "Moderate Noise: Slight grain/compression artifacts."})
    else:
        comments.append({"metric": "Noise", "status": "good", "text": "Clean: Very little noise or grain."})

    # Overall category
    if overall_score >= 80:
        quality_label = "Excellent"
        quality_color = "emerald"
    elif overall_score >= 60:
        quality_label = "Good"
        quality_color = "blue"
    elif overall_score >= 40:
        quality_label = "Fair"
        quality_color = "yellow"
    else:
        quality_label = "Poor"
        quality_color = "red"

    return {
        "score": overall_score,
        "label": quality_label,
        "color": quality_color,
        "dimensions": f"{width}x{height}",
        "metrics": {
            "sharpness": sharpness_score,
            "brightness": brightness_score,
            "contrast": contrast_score,
            "noise": noise_score,
        },
        "comments": comments
    }

@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file is not an image.")
    
    contents = await file.read()
    try:
        results = analyze_image_quality(contents)
        return results
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error processing image: {str(e)}")

# Serve frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")
