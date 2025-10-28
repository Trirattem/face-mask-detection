import os, random, shutil

IMG_DIR = 'dataset/images'
LBL_DIR = 'dataset/labels'
OUT_DIR = 'dataset'

train_ratio = 0.8
images = [f for f in os.listdir(IMG_DIR) if f.endswith(('.png', '.jpg'))]
random.shuffle(images)

split = int(len(images) * train_ratio)
train_files = images[:split]
val_files = images[split:]

for sub in ['images/train', 'images/val', 'labels/train', 'labels/val']:
    os.makedirs(os.path.join(OUT_DIR, sub), exist_ok=True)

for img in train_files:
    base = os.path.splitext(img)[0]
    shutil.copy(os.path.join(IMG_DIR, img), os.path.join(OUT_DIR, 'images/train', img))
    if os.path.exists(os.path.join(LBL_DIR, base + '.txt')):
        shutil.copy(os.path.join(LBL_DIR, base + '.txt'), os.path.join(OUT_DIR, 'labels/train', base + '.txt'))

for img in val_files:
    base = os.path.splitext(img)[0]
    shutil.copy(os.path.join(IMG_DIR, img), os.path.join(OUT_DIR, 'images/val', img))
    if os.path.exists(os.path.join(LBL_DIR, base + '.txt')):
        shutil.copy(os.path.join(LBL_DIR, base + '.txt'), os.path.join(OUT_DIR, 'labels/val', base + '.txt'))

print(f"✅ Train: {len(train_files)} | Val: {len(val_files)}")
