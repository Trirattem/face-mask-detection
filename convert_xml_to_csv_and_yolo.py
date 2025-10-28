import os
import glob
import pandas as pd
import xml.etree.ElementTree as ET

# -------------------------------------------------------
# STEP 1 : XML → CSV
# -------------------------------------------------------
def xml_to_csv(path):
    xml_list = []
    for xml_file in glob.glob(path + '/*.xml'):
        tree = ET.parse(xml_file)
        root = tree.getroot()
        filename = root.find('filename').text

        # ขนาดภาพ
        width = int(root.find('size')[0].text)
        height = int(root.find('size')[1].text)

        for member in root.findall('object'):
            label = member.find('name').text
            bbox = member.find('bndbox')
            xmin = int(bbox.find('xmin').text)
            ymin = int(bbox.find('ymin').text)
            xmax = int(bbox.find('xmax').text)
            ymax = int(bbox.find('ymax').text)
            xml_list.append((filename, width, height, label, xmin, ymin, xmax, ymax))

    column_name = ['filename', 'width', 'height', 'class', 'xmin', 'ymin', 'xmax', 'ymax']
    xml_df = pd.DataFrame(xml_list, columns=column_name)
    return xml_df

# -------------------------------------------------------
# STEP 2 : CSV → YOLO TXT
# -------------------------------------------------------
def csv_to_yolo(df, output_dir):
    class_mapping = {
        "with_mask": 0,
        "without_mask": 1,
        "mask_weared_incorrect": 2
    }

    yolo_label_dir = os.path.join(output_dir, "labels")
    os.makedirs(yolo_label_dir, exist_ok=True)

    grouped = df.groupby("filename")
    for filename, group in grouped:
        txt_name = os.path.splitext(filename)[0] + ".txt"
        txt_path = os.path.join(yolo_label_dir, txt_name)

        with open(txt_path, "w") as f:
            for _, row in group.iterrows():
                class_id = class_mapping[row["class"]]
                x_center = ((row["xmin"] + row["xmax"]) / 2) / row["width"]
                y_center = ((row["ymin"] + row["ymax"]) / 2) / row["height"]
                w = (row["xmax"] - row["xmin"]) / row["width"]
                h = (row["ymax"] - row["ymin"]) / row["height"]
                f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}\n")

    print(f"✅ YOLO label files saved in: {yolo_label_dir}")

# -------------------------------------------------------
# MAIN FUNCTION
# -------------------------------------------------------
def main():
    annotations_path = os.path.join(os.getcwd(), 'dataset', 'annotations')
    models_dir = os.path.join(os.getcwd(), 'models')
    os.makedirs(models_dir, exist_ok=True)

    # 1️⃣ แปลง XML → CSV
    xml_df = xml_to_csv(annotations_path)
    csv_output_path = os.path.join(models_dir, 'annotations.csv')
    xml_df.to_csv(csv_output_path, index=False, encoding='utf-8-sig')
    print(f'✅ XML annotations converted → {csv_output_path}')

    # 2️⃣ แปลง CSV → YOLO TXT
    csv_to_yolo(xml_df, os.path.join(os.getcwd(), 'dataset'))


if __name__ == '__main__':
    main()
