import shutil, os

aug_dir = 'dataset/images_augmented'
img_dir = 'dataset/images'
lbl_dir = 'dataset/labels'

for f in os.listdir(aug_dir):
    if f.endswith(('.png', '.jpg')):
        src = os.path.join(aug_dir, f)
        dst = os.path.join(img_dir, f)
        shutil.copy(src, dst)
        
        # copy label (.txt)
        base = os.path.splitext(f)[0]
        label_src = os.path.join(lbl_dir, base.split('_', 2)[-1] + '.txt')
        label_dst = os.path.join(lbl_dir, base + '.txt')
        if os.path.exists(label_src):
            shutil.copy(label_src, label_dst)

print("✅ Augmented images merged into main dataset.")
