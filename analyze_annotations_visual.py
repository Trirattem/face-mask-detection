import os
import pandas as pd
import matplotlib.pyplot as plt

def analyze_and_visualize():
    csv_path = os.path.join(os.getcwd(), 'models', 'annotations.csv')

    if not os.path.exists(csv_path):
        print("❌ ไม่พบไฟล์ annotations.csv กรุณารัน convert_xml_to_csv.py ก่อน")
        return

    # โหลดข้อมูล
    df = pd.read_csv(csv_path)
    print("✅ โหลดข้อมูลสำเร็จ")
    print(f"📊 จำนวนข้อมูลทั้งหมด: {len(df)} แถว\n")

    # นับจำนวนแต่ละ class
    class_counts = df['class'].value_counts()
    print("📂 จำนวนข้อมูลแต่ละคลาส:")
    print(class_counts)
    print("\n")

    # --------------------------------------------------
    # 📈 แสดงกราฟแท่ง (Bar Chart)
    # --------------------------------------------------
    plt.figure(figsize=(7, 5))
    bars = plt.bar(class_counts.index, class_counts.values)
    plt.title('Number of Samples per Class in Dataset', fontsize=14)
    plt.xlabel('Class', fontsize=12)
    plt.ylabel('Count', fontsize=12)
    plt.grid(axis='y', linestyle='--', alpha=0.7)

    # ใส่ตัวเลขบนแท่ง
    for bar in bars:
        plt.text(
            bar.get_x() + bar.get_width()/2, 
            bar.get_height(), 
            str(bar.get_height()), 
            ha='center', va='bottom', fontsize=10
        )

    plt.tight_layout()
    plt.savefig(os.path.join('models', 'class_distribution_bar.png'))
    plt.show()

    # --------------------------------------------------
    # 🥧 แสดงกราฟวงกลม (Pie Chart)
    # --------------------------------------------------
    plt.figure(figsize=(6, 6))
    plt.pie(
        class_counts.values, 
        labels=class_counts.index, 
        autopct='%1.1f%%', 
        startangle=140, 
        colors=['#7ED957', '#FF5757', '#FFD966']
    )
    plt.title('Class Distribution (%)', fontsize=14)
    plt.tight_layout()
    plt.savefig(os.path.join('models', 'class_distribution_pie.png'))
    plt.show()

    print("📸 บันทึกกราฟแล้วที่: models/class_distribution_bar.png และ models/class_distribution_pie.png")

if __name__ == "__main__":
    analyze_and_visualize()
