import sqlite3
from datetime import datetime

DB_NAME = "workout_data.db"


def init_db():
    """Khởi tạo file cơ sở dữ liệu và tạo bảng nếu chưa có."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tạo bảng Training_History
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS training_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_time TEXT,
            exercise_name TEXT,
            result_text TEXT
        )
    ''')
    conn.commit()
    conn.close()


def save_workout(exercise_name, result_text):
    """Hàm lưu kết quả tập luyện vào bảng."""
    if not result_text or result_text == "0":
        return  # Nếu chưa tập gì thì bỏ qua, không lưu file rác

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Lấy giờ hệ thống hiện tại
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute('''
        INSERT INTO training_history (date_time, exercise_name, result_text)
        VALUES (?, ?, ?)
    ''', (now, exercise_name, result_text))

    conn.commit()
    conn.close()
    print(f"[HỆ THỐNG] Đã lưu vào Database: {exercise_name} - {result_text}")


def load_workout_history():
    """Hàm đọc toàn bộ lịch sử tập luyện từ Database trả về cho Giao diện."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Lấy tất cả dữ liệu, sắp xếp ID từ lớn đến nhỏ (mới nhất lên đầu)
    cursor.execute(
        "SELECT date_time, exercise_name, result_text FROM training_history ORDER BY id DESC")
    rows = cursor.fetchall()

    conn.close()
    return rows


def get_chart_data(exercise_name):
    """Lấy dữ liệu của một bài tập cụ thể để vẽ biểu đồ."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Lấy ngày giờ và kết quả, sắp xếp theo thời gian từ cũ đến mới (để vẽ từ trái qua phải)
    cursor.execute(
        "SELECT date_time, result_text FROM training_history WHERE exercise_name = ? ORDER BY id ASC", (exercise_name,))
    rows = cursor.fetchall()

    conn.close()
    return rows


def clear_database():
    """Xóa trắng toàn bộ lịch sử tập luyện và reset lại bảng."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Xóa hoàn toàn bảng cũ
    cursor.execute('DROP TABLE IF EXISTS training_history')
    conn.commit()
    conn.close()

    # Khởi tạo lại bảng mới tinh
    init_db()
    print("[HỆ THỐNG] Đã XÓA TRẮNG toàn bộ dữ liệu Database!")
