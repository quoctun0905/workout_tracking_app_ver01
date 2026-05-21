import cv2
import mediapipe as mp
import numpy as np
from utils import calculate_angle, COLOR_RED, COLOR_GREEN, COLOR_WHITE


class BicepCurl:
    def __init__(self):
        self.req_indices = [11, 13, 15, 12, 14, 16]
        self.mp_pose = mp.solutions.pose
        self.reset()

    def reset(self):
        self.rep_counter_left = 0
        self.stage_left = None
        self.rep_counter_right = 0
        self.stage_right = None

    def draw_static_hud(self, image):
        # Hàm vẽ HUD cố định hiển thị data kể cả khi không track được người
        h, w, _ = image.shape
        # Trái
        cv2.rectangle(image, (0, 0), (220, 73), (40, 40, 40), -1)
        cv2.putText(image, 'LEFT REPS', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.rep_counter_left), (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STAGE', (120, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.stage_left), (120, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_WHITE, 2, cv2.LINE_AA)
        # Phải
        cv2.rectangle(image, (w - 220, 0), (w, 73), (40, 40, 40), -1)
        cv2.putText(image, 'RIGHT REPS', (w - 205, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.rep_counter_right), (w - 210, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STAGE', (w - 100, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(self.stage_right), (w - 100, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_WHITE, 2, cv2.LINE_AA)

    def process(self, landmarks, image):
        h, w, _ = image.shape
        l_shoulder = [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                      landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
        l_elbow = [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x,
                   landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y]
        l_wrist = [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x,
                   landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y]

        r_shoulder = [landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x,
                      landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
        r_elbow = [landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW.value].x,
                   landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW.value].y]
        r_wrist = [landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST.value].x,
                   landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST.value].y]

        angle_left = calculate_angle(l_shoulder, l_elbow, l_wrist)
        angle_right = calculate_angle(r_shoulder, r_elbow, r_wrist)

        if angle_left > 150:
            self.stage_left = "DOWN"
        if angle_left < 60 and self.stage_left == 'DOWN':
            self.stage_left = "UP"
            self.rep_counter_left += 1

        if angle_right > 150:
            self.stage_right = "DOWN"
        if angle_right < 60 and self.stage_right == 'DOWN':
            self.stage_right = "UP"
            self.rep_counter_right += 1

        current_color = COLOR_GREEN if (
            angle_left <= 120 or angle_right <= 120) else COLOR_RED

        self.draw_static_hud(image)

        text_pos_l = tuple(np.multiply(l_elbow, [w, h]).astype(int))
        cv2.putText(image, str(int(angle_left)), text_pos_l,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, COLOR_WHITE, 2, cv2.LINE_AA)
        text_pos_r = tuple(np.multiply(r_elbow, [w, h]).astype(int))
        cv2.putText(image, str(int(angle_right)), text_pos_r,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, COLOR_WHITE, 2, cv2.LINE_AA)

        return current_color

    def get_result(self):
        # Trả về kết quả đếm của 2 tay
        if self.rep_counter_left > 0 or self.rep_counter_right > 0:
            return f"Trái: {self.rep_counter_left} reps | Phải: {self.rep_counter_right} reps"
        return None
