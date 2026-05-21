import cv2
import mediapipe as mp
import numpy as np
from utils import calculate_angle, COLOR_RED, COLOR_GREEN, COLOR_WHITE, COLOR_ORANGE


class PushUp:
    def __init__(self):
        self.req_indices = [
            [11, 13, 15, 23, 27],  # Bên trái: Vai, Khuỷu, Cổ tay, Hông, Cổ chân
            [12, 14, 16, 24, 28]  # Bên phải: Vai, Khuỷu, Cổ tay, Hông, Cổ chân
        ]
        self.mp_pose = mp.solutions.pose
        self.reset()

    def reset(self):
        self.rep_counter = 0
        self.stage = "UP"
        self.form_status = "CHO..."
        self.current_color = COLOR_RED
        self.active_side = "LEFT"

    def pause_holding(self):
        self.form_status = "PAUSED"
        self.current_color = COLOR_RED

    def draw_static_hud(self, image):
        h, w, _ = image.shape
        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)
        cv2.putText(image, 'PUSH-UP REPS', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.rep_counter), (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STAGE', (160, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.stage), (160, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_WHITE, 2, cv2.LINE_AA)

        cv2.rectangle(image, (0, h - 40), (w, h), (30, 30, 30), -1)
        cv2.putText(image, f"FORM: {self.form_status} | TRACKING: {self.active_side}", (
            20, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, self.current_color, 2, cv2.LINE_AA)

    def process(self, landmarks, image):
        h, w, _ = image.shape

        # --- AUTO-TRACKING BÊN TRÁI HOẶC BÊN PHẢI ---
        left_vis = sum(
            [landmarks[idx].visibility for idx in self.req_indices[0]])
        right_vis = sum(
            [landmarks[idx].visibility for idx in self.req_indices[1]])

        if left_vis >= right_vis:
            self.active_side = "LEFT"
            idx_shoulder, idx_elbow, idx_wrist, idx_hip, idx_ankle = 11, 13, 15, 23, 27
        else:
            self.active_side = "RIGHT"
            idx_shoulder, idx_elbow, idx_wrist, idx_hip, idx_ankle = 12, 14, 16, 24, 28

        shoulder = [landmarks[idx_shoulder].x, landmarks[idx_shoulder].y]
        elbow = [landmarks[idx_elbow].x, landmarks[idx_elbow].y]
        wrist = [landmarks[idx_wrist].x, landmarks[idx_wrist].y]
        hip = [landmarks[idx_hip].x, landmarks[idx_hip].y]
        ankle = [landmarks[idx_ankle].x, landmarks[idx_ankle].y]

        elbow_angle = calculate_angle(shoulder, elbow, wrist)
        body_angle = calculate_angle(shoulder, hip, ankle)

        if body_angle < 150:
            self.form_status = "SAI FORM (VONG LUNG / NHO MONG)"
            self.current_color = COLOR_RED
        else:
            self.form_status = "CHUAN FORM"

            # --- LOGIC MÀU SẮC ĐỘNG ---
            if elbow_angle < 90:
                self.stage = "DOWN"
                # Xuống sâu chạm ngực -> Màu Xanh báo hiệu bật lên
                self.current_color = COLOR_GREEN

            elif elbow_angle > 160:
                if self.stage == 'DOWN':
                    self.rep_counter += 1
                self.stage = "UP"
                self.current_color = COLOR_RED  # Đẩy lên đỉnh -> Màu Đỏ chờ nhịp tiếp theo
            else:
                self.current_color = COLOR_GREEN if self.stage == "DOWN" else COLOR_RED

        self.draw_static_hud(image)

        text_pos_elbow = tuple(np.multiply(elbow, [w, h]).astype(int))
        cv2.putText(image, str(int(elbow_angle)), text_pos_elbow,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_WHITE, 2, cv2.LINE_AA)
        text_pos_hip = tuple(np.multiply(hip, [w, h]).astype(int))
        cv2.putText(image, str(int(body_angle)), text_pos_hip,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_ORANGE, 2, cv2.LINE_AA)

        return self.current_color

    def get_result(self):
        if self.rep_counter > 0:
            return f"{self.rep_counter} reps"
        return None
