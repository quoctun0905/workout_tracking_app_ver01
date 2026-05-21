import cv2
import mediapipe as mp
import numpy as np
from utils import calculate_angle, COLOR_RED, COLOR_GREEN, COLOR_WHITE, COLOR_ORANGE


class Squat:
    def __init__(self):
        # Khai báo mảng 2 chiều: [Trái] và [Phải]. main_app sẽ check 1 trong 2
        self.req_indices = [
            [11, 23, 25, 27],  # Bên trái: Vai, Hông, Gối, Cổ chân
            [12, 24, 26, 28]  # Bên phải: Vai, Hông, Gối, Cổ chân
        ]
        self.mp_pose = mp.solutions.pose
        self.reset()

    def reset(self):
        self.rep_counter = 0
        self.stage = "UP"  # Bắt đầu ở trạng thái đứng
        self.form_status = "CHO..."
        self.current_color = COLOR_RED
        self.active_side = "LEFT"  # Mặc định hiển thị

    def pause_holding(self):
        self.form_status = "PAUSED"
        self.current_color = COLOR_RED

    def draw_static_hud(self, image):
        h, w, _ = image.shape
        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)
        cv2.putText(image, 'SQUAT REPS', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.rep_counter), (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STAGE', (160, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.stage), (160, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_WHITE, 2, cv2.LINE_AA)

        # Hiển thị thêm thông tin "Đang bắt nét bên nào" ở thanh dưới cùng
        cv2.rectangle(image, (0, h - 40), (w, h), (30, 30, 30), -1)
        cv2.putText(image, f"FORM: {self.form_status} | TRACKING: {self.active_side}", (
            20, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, self.current_color, 2, cv2.LINE_AA)

    def process(self, landmarks, image):
        h, w, _ = image.shape

        # --- AUTO-TRACKING BÊN TRÁI HOẶC BÊN PHẢI ---
        # Tính tổng điểm hiển thị (Visibility) của bên Trái và bên Phải
        left_vis = sum(
            [landmarks[idx].visibility for idx in self.req_indices[0]])
        right_vis = sum(
            [landmarks[idx].visibility for idx in self.req_indices[1]])

        # Tự động chọn bên rõ nét hơn để tính toán
        if left_vis >= right_vis:
            self.active_side = "LEFT"
            idx_shoulder, idx_hip, idx_knee, idx_ankle = 11, 23, 25, 27
        else:
            self.active_side = "RIGHT"
            idx_shoulder, idx_hip, idx_knee, idx_ankle = 12, 24, 26, 28

        # Gắn tọa độ theo bên đã chọn
        shoulder = [landmarks[idx_shoulder].x, landmarks[idx_shoulder].y]
        hip = [landmarks[idx_hip].x, landmarks[idx_hip].y]
        knee = [landmarks[idx_knee].x, landmarks[idx_knee].y]
        ankle = [landmarks[idx_ankle].x, landmarks[idx_ankle].y]

        knee_angle = calculate_angle(hip, knee, ankle)
        hip_angle = calculate_angle(shoulder, hip, knee)

        if hip_angle < 50:
            self.form_status = "SAI FORM (GAP LUNG QUA SAU)"
            self.current_color = COLOR_RED
        else:
            self.form_status = "CHUAN FORM"

            # --- LOGIC MÀU SẮC ĐỘNG (DYNAMIC COLOR) ---
            if knee_angle < 95:
                self.stage = "DOWN"
                self.current_color = COLOR_GREEN  # Xuống đủ sâu -> Đổi màu XANH!

            elif knee_angle > 160:
                if self.stage == 'DOWN':
                    self.rep_counter += 1
                self.stage = "UP"
                self.current_color = COLOR_RED  # Đứng lên -> Trở về màu ĐỎ chờ rep tiếp theo
            else:
                # Đang lơ lửng ở giữa (đang đi xuống hoặc đi lên), giữ nguyên màu của pha trước đó
                self.current_color = COLOR_GREEN if self.stage == "DOWN" else COLOR_RED

        self.draw_static_hud(image)

        text_pos_knee = tuple(np.multiply(knee, [w, h]).astype(int))
        cv2.putText(image, str(int(knee_angle)), text_pos_knee,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_WHITE, 2, cv2.LINE_AA)
        text_pos_hip = tuple(np.multiply(hip, [w, h]).astype(int))
        cv2.putText(image, str(int(hip_angle)), text_pos_hip,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_ORANGE, 2, cv2.LINE_AA)

        return self.current_color

    def get_result(self):
        if self.rep_counter > 0:
            return f"{self.rep_counter} reps"
        return None
