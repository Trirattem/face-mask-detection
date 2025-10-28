import pandas as pd
import os

def analyze_csv():
    csv_path = os.path.join(os.getcwd(), 'models', 'annotations.csv')

    if not os.path.exists(csv_path):
        print("❌ ไม่พบไฟล์ annotations.csv กรุณารัน convert_xml_to_csv.py ก่อน")
        return

    df = pd.read_csv(csv_path)
    print("✅ โหลดข้อมูลสำเร็จ")
    print(f"📊 จำนวนข้อมูลทั้งหมด: {len(df)} แถว\n")

    # ตรวจสอบว่ามี class อะไรบ้างและจำนวนเท่าไร
    class_counts = df['class'].value_counts()
    print("📂 จำนวนข้อมูลแต่ละคลาส:")
    print(class_counts)
    print("\n")

    # สรุปสถิติพื้นฐาน (ขนาดภาพ, พิกัด bounding box)
    print("📏 ตัวอย่างสถิติของขนาดภาพและ bounding box:")
    print(df[['width', 'height', 'xmin', 'ymin', 'xmax', 'ymax']].describe())


if __name__ == "__main__":
    analyze_csv()
