import os
import shutil

# Path หลัก
base_dir = "dataset"
img_train_dir = os.path.join(base_dir, "images/train")
img_val_dir = os.path.join(base_dir, "images/val")
label_src_dir = os.path.join(base_dir, "labels")  # ที่เก็บ .txt ทั้งหมดตอนนี้
label_train_dir = os.path.join(base_dir, "labels/train")
label_val_dir = os.path.join(base_dir, "labels/val")

os.makedirs(label_train_dir, exist_ok=True)
os.makedirs(label_val_dir, exist_ok=True)

def move_labels(img_dir, label_dest_dir):
    count = 0
    for img_file in os.listdir(img_dir):
        if not img_file.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        base = os.path.splitext(img_file)[0]
        label_file = f"{base}.txt"
        src_path = os.path.join(label_src_dir, label_file)
        dest_path = os.path.join(label_dest_dir, label_file)
        if os.path.exists(src_path):
            shutil.move(src_path, dest_path)
            count += 1
    print(f"✅ Moved {count} labels → {label_dest_dir}")

# ย้าย labels ให้ตรงกับ images
move_labels(img_train_dir, label_train_dir)
move_labels(img_val_dir, label_val_dir)
print("🎉 Done! Labels organized by train/val folders.")
