import re
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import mediapipe as mp
from PIL import Image, ImageTk
import time
from utils import COLOR_RED, COLOR_WHITE, COLOR_YELLOW, COLOR_ORANGE

# IMPORT CÁC THƯ VIỆN CỦA DỰ ÁN
import database
from exercises.bicep_curl import BicepCurl
from exercises.kiba_dachi import KibaDachi
from exercises.push_up import PushUp
from exercises.squat import Squat


class MartialArtsVisionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Martial Arts Tracker - Tactical Dashboard")
        self.root.geometry("1000x650")

        # Khởi tạo Database
        database.init_db()

        # ĐĂNG KÝ BÀI TẬP VÀO DICTIONARY
        self.exercise_modules = {
            "Bicep Curl (Đếm Rep)": BicepCurl(),
            "Kiba Dachi (Đếm Giờ)": KibaDachi(),
            "Hít Đất (Đếm Rep)": PushUp(),
            "Squat (Đếm Rep)": Squat()
        }

        self.current_exercise = tk.StringVar(
            value=list(self.exercise_modules.keys())[0])

        self.app_started = False
        self.is_preparing = False
        self.prep_start_time = None
        self.PREP_DURATION = 10.0
        self.VISIBILITY_THRESHOLD = 0.7

        self.cap = cv2.VideoCapture(0)
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=0.5, min_tracking_confidence=0.5)

        self.setup_ui()
        self.update_frame()

    def setup_ui(self):
        control_frame = tk.Frame(self.root, width=250, bg="#2c3e50")
        control_frame.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(control_frame, text="AI TACTICAL HUB", font=(
            "Arial", 16, "bold"), fg="white", bg="#2c3e50").pack(pady=20)

        exercise_names = list(self.exercise_modules.keys())
        self.exercise_cb = ttk.Combobox(control_frame, textvariable=self.current_exercise,
                                        values=exercise_names, state="readonly", font=("Arial", 12))
        self.exercise_cb.pack(padx=10, pady=5, fill=tk.X)
        self.exercise_cb.bind("<<ComboboxSelected>>", self.on_exercise_change)

        self.btn_frame = tk.Frame(control_frame, bg="#2c3e50")
        self.btn_frame.pack(pady=20)

        # CÁC NÚT BẤM ĐIỀU KHIỂN GIAO DIỆN
        self.btn_start = tk.Button(self.btn_frame, text="Bắt Đầu Tập", command=self.start_training,
                                   bg="#2ecc71", fg="white", width=15, font=("Arial", 12, "bold"))
        self.btn_start.pack(pady=8)

        # NÚT XEM LỊCH SỬ TẬP LUYỆN (MỚI THÊM)
        tk.Button(self.btn_frame, text="Xem Lịch Sử SQL", command=self.open_history_window,
                  bg="#9b59b6", fg="white", width=15, font=("Arial", 12, "bold")).pack(pady=8)
        tk.Button(self.btn_frame, text="Xem Biểu Đồ", command=self.open_chart_window,
                  bg="#3498db", fg="white", width=15, font=("Arial", 12, "bold")).pack(pady=8)
        tk.Button(self.btn_frame, text="Reset Số Liệu", command=self.manual_reset,
                  bg="#e74c3c", fg="white", width=15, font=("Arial", 12)).pack(pady=8)
        tk.Button(self.btn_frame, text="Xóa Sạch Lịch Sử", command=self.clear_all_data,
                  bg="#c0392b", fg="white", width=15, font=("Arial", 12, "bold")).pack(pady=8)
        tk.Button(self.btn_frame, text="Thoát App", command=self.on_closing,
                  bg="#7f8c8d", fg="white", width=15, font=("Arial", 12)).pack(pady=8)
            
        self.video_label = tk.Label(self.root, bg="black")
        self.video_label.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def open_history_window(self):
        """Hàm mở một cửa sổ phụ hiển thị bảng Lịch sử Gọi từ SQL ra."""
        history_win = tk.Toplevel(self.root)
        history_win.title("LOG LỊCH SỬ TẬP LUYỆN (CSDL SQLITE)")
        history_win.geometry("600x400")

        tk.Label(history_win, text="NHẬT KÝ LUYỆN VÕ REAL-TIME",
                 font=("Arial", 14, "bold"), fg="#2c3e50").pack(pady=10)

        # Thiết kế cấu trúc bảng hiển thị gồm 3 cột
        columns = ('date_time', 'exercise', 'result')
        tree = ttk.Treeview(history_win, columns=columns, show='headings')

        # Định nghĩa tiêu đề cột
        tree.heading('date_time', text='Ngày & Giờ Hệ Thống')
        tree.heading('exercise', text='Bài Tập Võ Thuật')
        tree.heading('result', text='Thành Tích Thực Tế')

        # Chỉnh độ rộng cột cho cân đối
        tree.column('date_time', width=150, anchor=tk.CENTER)
        tree.column('exercise', width=200, anchor=tk.W)
        tree.column('result', width=200, anchor=tk.CENTER)

        # --- GỌI DỮ LIỆU TỪ SQL RA ĐÂY ---
        history_data = database.load_workout_history()
        for row in history_data:
            tree.insert('', tk.END, values=row)

        # Thêm thanh cuộn (Scrollbar) đề phòng bro tập quá nhiều dòng
        scrollbar = ttk.Scrollbar(
            history_win, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
    
    def open_chart_window(self):
        """Hàm vẽ biểu đồ tiến độ thông minh: Tách 2 tay độc lập hoặc Đánh giá Tăng tiến/Thụt lùi."""
        current_ex = self.current_exercise.get()
        chart_data = database.get_chart_data(current_ex)

        if not chart_data or len(chart_data) == 0:
            print("[CẢNH BÁO] Chưa có dữ liệu để vẽ biểu đồ!")
            return

        chart_win = tk.Toplevel(self.root)
        chart_win.title(f"PHÂN TÍCH TIẾN ĐỘ - {current_ex}")
        chart_win.geometry("750x550")

        fig, ax = plt.subplots(figsize=(7, 4.5), dpi=100)
        trend_status = ""
        trend_color = "#34495e"  # Màu mặc định nếu chỉ có 1 dữ liệu

        # ================= TRƯỜNG HỢP 1: BÀI TẬP CÔ LẬP BICEP CURL =================
        if "Bicep Curl" in current_ex:
            times = []
            left_values = []
            right_values = []

            for row in chart_data:
                dt_str, res_str = row[0], row[1]
                short_time = dt_str.split(" ")[1][:5]
                times.append(short_time)

                # Trích xuất dữ liệu Trái/Phải bằng Regex
                # Chuỗi mẫu: "Trái: 10 reps | Phải: 12 reps"
                matches = re.findall(r"\d+", res_str)
                if len(matches) >= 2:
                    left_values.append(int(matches[0]))
                    right_values.append(int(matches[1]))
                elif len(matches) == 1:  # Đề phòng chỉ có 1 số
                    left_values.append(int(matches[0]))
                    right_values.append(0)
                else:
                    left_values.append(0)
                    right_values.append(0)

            # Vẽ đường Tay Trái - Màu Xanh Lá
            ax.plot(times, left_values, marker='o', linestyle='-',
                    color='#2ecc71', linewidth=2.5, label='Tay Trái (Left)')
            # Vẽ đường Tay Phải - Màu Xanh Dương
            ax.plot(times, right_values, marker='s', linestyle='-',
                    color='#3498db', linewidth=2.5, label='Tay Phải (Right)')

            ax.legend(loc='upper left')  # Hiển thị bảng chú thích tên đường
            trend_status = "Đang phân tích độc lập hai chi"
            trend_color = "#16a085"

        # ================= TRƯỜNG HỢP 2: CÁC BÀI TẬP ĐỐI XỨNG CÒN LẠI =================
        else:
            times = []
            values = []

            for row in chart_data:
                dt_str, res_str = row[0], row[1]
                short_time = dt_str.split(" ")[1][:5]
                times.append(short_time)

                # Lấy con số đầu tiên xuất hiện (Reps hoặc Giây)
                match = re.search(r"[-+]?(?:\d*\.*\d+)", res_str)
                values.append(float(match.group()) if match else 0.0)

            # Tính toán xu hướng nếu có từ 2 phiên tập trở lên
            if len(values) >= 2:
                last_val = values[-1]
                prev_val = values[-2]
                diff = last_val - prev_val

                if diff >= 0:
                    trend_status = f"XU HƯỚNG: TĂNG TIẾN (+{diff:.1f}) xuong mau XANH LA 📈"
                    trend_color = "#2ecc71"  # Màu xanh lá cho sự phát triển
                else:
                    trend_status = f"XU HƯỚNG: THỤT LÙI ({diff:.1f}) xuong mau ĐỎ 📉"
                    trend_color = "#e74c3c"  # Màu đỏ cảnh báo thụt lùi
            else:
                trend_status = "Cần thêm phiên tập để đánh giá xu hướng"
                trend_color = "#7f8c8d"

            # Vẽ đường biểu đồ với màu sắc động dựa trên xu hướng
            ax.plot(times, values, marker='o', linestyle='-',
                    color=trend_color, linewidth=2.5)

        # Cấu hình làm đẹp đồ thị
        ax.set_title(f"Lịch sử thành tích: {current_ex}",
                     fontsize=13, fontweight='bold', color='#2c3e50')
        ax.set_xlabel("Thời gian tập", fontsize=10)
        ax.set_ylabel("Thành tích (Reps / Giây)", fontsize=10)
        ax.grid(True, linestyle='--', alpha=0.5)
        plt.xticks(rotation=30)
        plt.tight_layout()

        # Thêm nhãn chữ hiển thị Xu hướng ở phía trên cùng của cửa sổ phụ
        top_label = tk.Label(chart_win, text=trend_status, font=(
            "Arial", 12, "bold"), fg=trend_color, bg="#f8f9fa", pady=8)
        top_label.pack(fill=tk.X)

        # Nhúng vào Tkinter
        canvas = FigureCanvasTkAgg(fig, master=chart_win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def start_training(self):
        self.app_started = True
        self.is_preparing = True
        self.prep_start_time = time.time()
        self.btn_start.config(state=tk.DISABLED)
        self.exercise_cb.config(state=tk.DISABLED)

    def on_exercise_change(self, event=None):
        self.manual_reset()

    def manual_reset(self):
        active_module = self.exercise_modules[self.current_exercise.get()]
        result = active_module.get_result()
        if result:
            database.save_workout(self.current_exercise.get(), result)

        self.app_started = False
        self.is_preparing = False
        self.btn_start.config(state=tk.NORMAL)
        self.exercise_cb.config(state="readonly")
        active_module.reset()
    
    def clear_all_data(self):
        """Hộp thoại xác nhận trước khi xóa trắng Database."""
        # Hiện bảng hỏi Yes/No
        confirm = messagebox.askyesno(
            "Cảnh báo nguy hiểm", "Bro có chắc chắn muốn xóa SẠCH toàn bộ lịch sử tập luyện không?\n\nDữ liệu này không thể khôi phục lại được đâu nhé!")

        if confirm:
            database.clear_database()  # Gọi hàm xóa
            messagebox.showinfo(
                "Thành công", "Đã xóa trắng Database. Sổ cái đã sẵn sàng cho một khởi đầu mới!")

    def check_visibility(self, landmarks, required_indices):
        if len(required_indices) > 0 and isinstance(required_indices[0], list):
            for side_indices in required_indices:
                if all(landmarks[idx].visibility >= self.VISIBILITY_THRESHOLD for idx in side_indices):
                    return True
            return False
        for idx in required_indices:
            if landmarks[idx].visibility < self.VISIBILITY_THRESHOLD:
                return False
        return True

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image.flags.writeable = False
            results = self.pose.process(image)
            image.flags.writeable = True
            image_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            h, w, _ = image_bgr.shape
            active_module = self.exercise_modules[self.current_exercise.get()]

            if not self.app_started:
                cv2.rectangle(image_bgr, (0, 0), (w, h), (30, 30, 30), 2)
                cv2.putText(image_bgr, "HE THONG DANG CHO...", (40, h - 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, COLOR_WHITE, 1, cv2.LINE_AA)
                active_module.draw_static_hud(image_bgr)
                if results.pose_landmarks:
                    self.mp_drawing.draw_landmarks(image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                                                   self.mp_drawing.DrawingSpec(
                                                       color=(200, 200, 200), thickness=1, circle_radius=1),
                                                   self.mp_drawing.DrawingSpec(color=(200, 200, 200), thickness=1, circle_radius=1))
            elif self.is_preparing:
                elapsed = time.time() - self.prep_start_time
                remaining = max(0, int(self.PREP_DURATION - elapsed))
                if remaining == 0:
                    self.is_preparing = False
                else:
                    overlay = image_bgr.copy()
                    cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
                    image_bgr = cv2.addWeighted(
                        overlay, 0.6, image_bgr, 0.4, 0)
                    cv2.putText(image_bgr, "READY...", (w//2 - 80, h//2 - 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, COLOR_YELLOW, 3, cv2.LINE_AA)
                    cv2.putText(image_bgr, str(remaining), (w//2 - 30, h//2 + 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 3.0, COLOR_WHITE, 5, cv2.LINE_AA)
                    active_module.draw_static_hud(image_bgr)
                    if Antiquated := results.pose_landmarks:
                        self.mp_drawing.draw_landmarks(
                            image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS)
            else:
                if results.pose_landmarks:
                    landmarks = results.pose_landmarks.landmark
                    if not self.check_visibility(landmarks, active_module.req_indices):
                        if hasattr(active_module, 'pause_holding'):
                            active_module.pause_holding()
                        cv2.putText(image_bgr, "CANH BAO: KHUAT CAMERA! (TAM DUNG)", (
                            w//2 - 320, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_RED, 2, cv2.LINE_AA)
                        active_module.draw_static_hud(image_bgr)
                        self.mp_drawing.draw_landmarks(image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                                                       self.mp_drawing.DrawingSpec(
                                                           color=(100, 100, 100), thickness=2, circle_radius=2),
                                                       self.mp_drawing.DrawingSpec(color=(100, 100, 100), thickness=2, circle_radius=2))
                    else:
                        try:
                            current_pose_color = active_module.process(
                                landmarks, image_bgr)
                        except Exception:
                            current_pose_color = COLOR_RED
                        self.mp_drawing.draw_landmarks(image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                                                       self.mp_drawing.DrawingSpec(
                                                           color=current_pose_color, thickness=2, circle_radius=2),
                                                       self.mp_drawing.DrawingSpec(color=current_pose_color, thickness=2, circle_radius=2))
                else:
                    if hasattr(active_module, 'pause_holding'):
                        active_module.pause_holding()
                    active_module.draw_static_hud(image_bgr)
                    cv2.putText(image_bgr, "KHONG TIM THAY NGUOI DUNG", (w//2 - 250, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_RED, 2, cv2.LINE_AA)

            img_pil = Image.fromarray(
                cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))
            img_tk = ImageTk.PhotoImage(image=img_pil)
            self.video_label.imgtk = img_tk
            self.video_label.configure(image=img_tk)

        self.root.after(15, self.update_frame)

    def on_closing(self):
        active_module = self.exercise_modules[self.current_exercise.get()]
        result = active_module.get_result()
        if result:
            database.save_workout(self.current_exercise.get(), result)
        self.cap.release()
        self.pose.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = MartialArtsVisionApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
