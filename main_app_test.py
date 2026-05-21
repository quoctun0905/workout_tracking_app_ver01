import tkinter as tk
from tkinter import ttk
import cv2
import mediapipe as mp
import numpy as np
from PIL import Image, ImageTk
import time

# --- CÁC HÀM TOÁN HỌC VÀ CẤU HÌNH ---


def calculate_angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - \
        np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians*180.0/np.pi)
    if angle > 180.0:
        angle = 360 - angle
    return angle


COLOR_RED = (0, 0, 255)
COLOR_GREEN = (0, 255, 0)
COLOR_ORANGE = (0, 165, 255)
COLOR_WHITE = (255, 255, 255)
COLOR_YELLOW = (0, 255, 255)


class MartialArtsVisionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Martial Arts Tracker - Pro Version")
        self.root.geometry("1000x650")

        # --- CÁC BIẾN QUẢN LÝ TRẠNG THÁI ---
        self.current_exercise = tk.StringVar(value="Bicep Curl (Đếm Rep)")

        # 1. Trạng thái chuẩn bị (Đếm ngược 10s)
        self.is_preparing = True
        self.prep_start_time = time.time()
        self.PREP_DURATION = 10.0  # 10 giây chuẩn bị

        # 2. Ngưỡng hiển thị cơ thể (Visibility Threshold)
        self.VISIBILITY_THRESHOLD = 0.7

        # Biến cho Bicep Curl
        self.rep_counter = 0
        self.bicep_stage = None

        # Biến cho Kiba Dachi
        self.total_hold_time = 0.0
        self.is_holding = False
        self.hold_start_time = None
        self.form_start_time = None
        self.STABILIZE_THRESHOLD = 1.0

        # Khởi tạo Camera và MediaPipe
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

        tk.Label(control_frame, text="AI VISION TACTICAL", font=(
            "Arial", 16, "bold"), fg="white", bg="#2c3e50").pack(pady=20)
        tk.Label(control_frame, text="Chọn bài tập:", font=(
            "Arial", 12), fg="white", bg="#2c3e50").pack(pady=5)

        exercise_cb = ttk.Combobox(control_frame, textvariable=self.current_exercise, values=[
                                   "Bicep Curl (Đếm Rep)", "Kiba Dachi (Đếm Giờ)"], state="readonly", font=("Arial", 12))
        exercise_cb.pack(padx=10, pady=5, fill=tk.X)
        exercise_cb.bind("<<ComboboxSelected>>", self.reset_stats)

        btn_frame = tk.Frame(control_frame, bg="#2c3e50")
        btn_frame.pack(pady=30)

        tk.Button(btn_frame, text="Reset & Chuẩn bị", command=self.reset_stats,
                  bg="#e74c3c", fg="white", width=15, font=("Arial", 12)).pack(pady=10)
        tk.Button(btn_frame, text="Thoát", command=self.on_closing,
                  bg="#7f8c8d", fg="white", width=15, font=("Arial", 12)).pack(pady=10)

        self.video_label = tk.Label(self.root, bg="black")
        self.video_label.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def reset_stats(self, event=None):
        # Khi đổi bài hoặc bấm nút, kích hoạt lại bộ đếm 10 giây
        self.is_preparing = True
        self.prep_start_time = time.time()

        self.rep_counter = 0
        self.bicep_stage = None
        self.total_hold_time = 0.0
        self.is_holding = False
        self.hold_start_time = None
        self.form_start_time = None

    # HÀM KIỂM TRA ĐỘ HIỂN THỊ CỦA CƠ THỂ
    def check_visibility(self, landmarks, required_indices):
        for idx in required_indices:
            if landmarks[idx].visibility < self.VISIBILITY_THRESHOLD:
                return False
        return True

    def process_bicep_curl(self, landmarks, image):
        shoulder = [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                    landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
        elbow = [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x,
                 landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y]
        wrist = [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x,
                 landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y]

        angle = calculate_angle(shoulder, elbow, wrist)

        current_pose_color = COLOR_GREEN
        if angle > 120:
            current_pose_color = COLOR_RED
            self.bicep_stage = "DOWN"
        else:
            current_pose_color = COLOR_GREEN

        if angle < 45 and self.bicep_stage == 'DOWN':
            self.bicep_stage = "UP"
            self.rep_counter += 1

        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)
        cv2.putText(image, 'REPS', (15, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.rep_counter), (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STAGE', (120, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.bicep_stage), (120, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)

        text_pos = tuple(np.multiply(
            elbow, [image.shape[1], image.shape[0]]).astype(int))
        cv2.putText(image, str(int(angle)), text_pos,
                    cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_WHITE, 2, cv2.LINE_AA)

        return current_pose_color

    def process_kiba_dachi(self, landmarks, image):
        h, w, _ = image.shape
        hip = [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x *
               w, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y * h]
        knee = [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x *
                w, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y * h]
        ankle = [landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].x *
                 w, landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h]

        knee_angle = calculate_angle(hip, knee, ankle)
        shin_length = np.sqrt((ankle[0] - knee[0])
                              ** 2 + (ankle[1] - knee[1])**2)
        hip_height = ankle[1] - hip[1]

        in_correct_form = (70 <= knee_angle <= 130) and (
            (0.5 * shin_length) < hip_height < (1.5 * shin_length))

        current_pose_color = COLOR_RED
        status_text = "REST"

        if in_correct_form:
            if self.form_start_time is None:
                self.form_start_time = time.time()

            elapsed_stable_time = time.time() - self.form_start_time

            if elapsed_stable_time >= self.STABILIZE_THRESHOLD:
                current_pose_color = COLOR_GREEN
                status_text = "HOLDING"
                if not self.is_holding:
                    self.hold_start_time = time.time()
                    self.is_holding = True
                else:
                    now = time.time()
                    self.total_hold_time += now - self.hold_start_time
                    self.hold_start_time = now
            else:
                current_pose_color = COLOR_ORANGE
                status_text = f"STABLE {elapsed_stable_time:.1f}s"
                self.is_holding = False
        else:
            current_pose_color = COLOR_RED
            status_text = "REST"
            self.form_start_time = None
            self.is_holding = False

        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)
        cv2.putText(image, 'HOLD TIME', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, f"{self.total_hold_time:.1f}s", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STATUS', (160, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, status_text, (160, 60), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, current_pose_color, 2, cv2.LINE_AA)

        return current_pose_color

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image.flags.writeable = False
            results = self.pose.process(image)
            image.flags.writeable = True
            image_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            h, w, _ = image_bgr.shape
            mode = self.current_exercise.get()

            # --- KIỂM TRA TRẠNG THÁI CHUẨN BỊ 10 GIÂY ---
            if self.is_preparing:
                elapsed = time.time() - self.prep_start_time
                remaining = max(0, int(self.PREP_DURATION - elapsed))

                if remaining == 0:
                    self.is_preparing = False  # Hết giờ chuẩn bị -> Bắt đầu Track
                else:
                    # Hiển thị số giây đếm ngược to giữa màn hình
                    overlay = image_bgr.copy()
                    cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
                    image_bgr = cv2.addWeighted(
                        overlay, 0.6, image_bgr, 0.4, 0)  # Làm tối nền

                    cv2.putText(image_bgr, "CHUAN BI...", (w//2 - 150, h//2 - 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, COLOR_YELLOW, 3, cv2.LINE_AA)
                    cv2.putText(image_bgr, str(remaining), (w//2 - 50, h//2 + 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 3.0, COLOR_WHITE, 5, cv2.LINE_AA)

                    # Vẫn vẽ khung xương mờ mờ để bro canh dáng
                    if results.pose_landmarks:
                        self.mp_drawing.draw_landmarks(
                            image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS)

            # --- KHI ĐÃ HẾT 10 GIÂY CHUẨN BỊ ---
            else:
                if results.pose_landmarks:
                    landmarks = results.pose_landmarks.landmark

                    # Xác định các điểm khớp BẮT BUỘC phải có mặt trong khung hình
                    if mode == "Bicep Curl (Đếm Rep)":
                        # Cần Vai trái(11), Khuỷu trái(13), Cổ tay trái(15) và Hông trái(23) để làm gốc
                        req_indices = [11, 13, 15, 23]
                    elif mode == "Kiba Dachi (Đếm Giờ)":
                        # Cần Vai trái(11), Hông trái(23), Gối trái(25), Cổ chân trái(27)
                        req_indices = [11, 23, 25, 27]

                    # Kiểm tra độ hiển thị của cơ thể
                    is_visible = self.check_visibility(landmarks, req_indices)

                    if not is_visible:
                        # Mất dấu một phần cơ thể -> Dừng AI, hiện cảnh báo
                        self.form_start_time = None  # Hủy trạng thái debouncing đang dang dở
                        self.is_holding = False  # Tạm dừng đếm giờ
                        cv2.putText(image_bgr, "CANH BAO: KHUAT CAMERA!", (w//2 - 250, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, COLOR_RED, 3, cv2.LINE_AA)

                        # Vẽ khung xương màu xám cảnh báo
                        self.mp_drawing.draw_landmarks(
                            image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                            self.mp_drawing.DrawingSpec(
                                color=(100, 100, 100), thickness=2, circle_radius=2),
                            self.mp_drawing.DrawingSpec(
                                color=(100, 100, 100), thickness=2, circle_radius=2)
                        )
                    else:
                        # Cơ thể hiển thị đầy đủ -> Chạy AI bình thường
                        try:
                            if mode == "Bicep Curl (Đếm Rep)":
                                current_pose_color = self.process_bicep_curl(
                                    landmarks, image_bgr)
                            elif mode == "Kiba Dachi (Đếm Giờ)":
                                current_pose_color = self.process_kiba_dachi(
                                    landmarks, image_bgr)
                        except Exception as e:
                            current_pose_color = COLOR_RED

                        # Vẽ khung xương theo logic màu của bài tập
                        self.mp_drawing.draw_landmarks(
                            image_bgr, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                            self.mp_drawing.DrawingSpec(
                                color=current_pose_color, thickness=2, circle_radius=2),
                            self.mp_drawing.DrawingSpec(
                                color=current_pose_color, thickness=2, circle_radius=2)
                        )

            # Đẩy hình lên giao diện Tkinter
            image_rgb_final = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(image_rgb_final)
            img_tk = ImageTk.PhotoImage(image=img_pil)

            self.video_label.imgtk = img_tk
            self.video_label.configure(image=img_tk)

        self.root.after(15, self.update_frame)

    def on_closing(self):
        self.cap.release()
        self.pose.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = MartialArtsVisionApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
