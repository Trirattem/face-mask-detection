import os
import pandas as pd
import shutil

df = pd.read_csv('models/annotations.csv')
image_dir = os.path.join('dataset', 'images')
output_dir = os.path.join('dataset', 'images_balanced')
os.makedirs(output_dir, exist_ok=True)

# นับจำนวนคลาส
counts = df['class'].value_counts()
max_count = counts.max()

print("⚖️ Oversampling minority classes...\n")
for cls in counts.index:
    cls_rows = df[df['class'] == cls]
    images = cls_rows['filename'].unique()
    repeat_factor = int(max_count / len(cls_rows))  # คูณซ้ำ
    print(f"{cls}: {len(cls_rows)} -> target {max_count} (×{repeat_factor})")

    for i in range(repeat_factor):
        for img in images:
            src = os.path.join(image_dir, img)
            if os.path.exists(src):
                dst_name = f"{cls}_{i}_{img}"
                dst = os.path.join(output_dir, dst_name)
                shutil.copy(src, dst)

print("\n✅ Balanced images saved in:", output_dir)
