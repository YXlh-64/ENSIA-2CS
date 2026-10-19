import cv2
import numpy as np
import os
from pathlib import Path

# Loop through each digit folder (0-9)
for digit_class in range(10):
    input_folder = f"collected_{digit_class}"
    output_folder = f"digit_{digit_class}"
    
    # Create output directory
    os.makedirs(output_folder, exist_ok=True)
    
    # Check if input folder exists
    if not os.path.isdir(input_folder):
        print(f"Folder '{input_folder}' not found, skipping...")
        continue
    
    # Get all image files in the collected folder
    image_files = [f for f in os.listdir(input_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    if not image_files:
        print(f"No images found in '{input_folder}', skipping...")
        continue
    
    print(f"\nProcessing '{input_folder}' ({len(image_files)} images)...")
    digit_index = 0
    
    # Process each image in the collected folder
    for image_file in image_files:
        input_path = os.path.join(input_folder, image_file)
        
        # Load image
        img = cv2.imread(input_path)
        if img is None:
            print(f"  Warning: Could not read {image_file}, skipping...")
            continue
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply threshold to isolate handwriting
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Find contours (each contour should be a digit)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)

            # Filter out tiny noise
            if w < 10 or h < 10:
                continue

            # Crop the digit
            digit = thresh[y:y+h, x:x+w]

            # Make square while keeping aspect ratio
            size = max(w, h)
            square = np.zeros((size, size), dtype=np.uint8)
            x_offset = (size - w) // 2
            y_offset = (size - h) // 2
            square[y_offset:y_offset+h, x_offset:x_offset+w] = digit

            # Resize to 24x24 to leave room for margin
            digit_resized = cv2.resize(square, (24, 24), interpolation=cv2.INTER_AREA)

            # Add margin (4 pixels on each side = 32x32 total)
            margin = 4
            final_digit = np.zeros((32, 32), dtype=np.uint8)
            final_digit[margin:margin+24, margin:margin+24] = digit_resized

            # Save the digit
            filename = f"{output_folder}/digit_{digit_class}_{digit_index:03d}.png"
            cv2.imwrite(filename, final_digit)
            digit_index += 1
        
    print(f"  Saved {digit_index} digit images into '{output_folder}'")