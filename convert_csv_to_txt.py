import pandas as pd
import os

# โหลด CSV
df = pd.read_csv('models/train_labels.csv')

# class mapping
classes = {'mask': 0, 'no_mask': 1}

# สร้าง label txt
for _, row in df.iterrows():
    w = row['xmax'] - row['xmin']
    h = row['ymax'] - row['ymin']
    x_center = row['xmin'] + w / 2
    y_center = row['ymin'] + h / 2

    # normalize
    x_center /= row['width']
    y_center /= row['height']
    w /= row['width']
    h /= row['height']

    label_path = f"dataset/labels/train/{os.path.splitext(row['filename'])[0]}.txt"
    os.makedirs(os.path.dirname(label_path), exist_ok=True)

    with open(label_path, 'a') as f:
        f.write(f"{classes[row['class']]} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}\n")
print("✅ Converted CSV annotations to YOLO txt format.")