import albumentations as A
import cv2
import os
import pandas as pd
import shutil

augmentor = A.Compose([
    A.HorizontalFlip(p=0.5),
    A.RandomBrightnessContrast(p=0.5),
    A.Rotate(limit=10, p=0.5),
    A.Blur(blur_limit=3, p=0.3)
])

df = pd.read_csv('models/annotations.csv')
target_class = 'mask_weared_incorrect'
output_dir = 'dataset/images_augmented'
os.makedirs(output_dir, exist_ok=True)

cls_rows = df[df['class'] == target_class]['filename'].unique()

print(f"Augmenting {target_class} ({len(cls_rows)} images)...")

for img_name in cls_rows:
    img_path = os.path.join('dataset/images', img_name)
    if not os.path.exists(img_path):
        continue
    img = cv2.imread(img_path)
    for i in range(5):  # augment 5 variations per image
        augmented = augmentor(image=img)
        aug_img = augmented['image']
        out_name = f"{target_class}_{i}_{img_name}"
        cv2.imwrite(os.path.join(output_dir, out_name), aug_img)

print("✅ Augmented images saved in:", output_dir)
