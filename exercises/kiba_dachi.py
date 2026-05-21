import cv2
import mediapipe as mp
import numpy as np
import time
from utils import calculate_angle, COLOR_RED, COLOR_GREEN, COLOR_ORANGE, COLOR_WHITE


class KibaDachi:
    def __init__(self):
        self.req_indices = [11, 23, 25, 27]
        self.mp_pose = mp.solutions.pose
        self.STABILIZE_THRESHOLD = 1.0
        self.reset()

    def reset(self):
        self.total_hold_time = 0.0
        self.is_holding = False
        self.hold_start_time = None
        self.form_start_time = None
        self.status_text = "REST"
        self.current_color = COLOR_RED

    def pause_holding(self):
        # Hàm đóng băng đồng hồ khi bị khuất camera
        self.is_holding = False
        self.form_start_time = None
        self.status_text = "PAUSED"
        self.current_color = COLOR_RED

    def draw_static_hud(self, image):
        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)
        cv2.putText(image, 'HOLD TIME', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, f"{self.total_hold_time:.1f}s", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(image, 'STATUS', (160, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, self.status_text, (160, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, self.current_color, 2, cv2.LINE_AA)

    def process(self, landmarks, image):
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

        if in_correct_form:
            if self.form_start_time is None:
                self.form_start_time = time.time()
            elapsed_stable_time = time.time() - self.form_start_time
            if elapsed_stable_time >= self.STABILIZE_THRESHOLD:
                self.current_color = COLOR_GREEN
                self.status_text = "HOLDING"
                if not self.is_holding:
                    self.hold_start_time = time.time()
                    self.is_holding = True
                else:
                    now = time.time()
                    self.total_hold_time += now - self.hold_start_time
                    self.hold_start_time = now
            else:
                self.current_color = COLOR_ORANGE
                self.status_text = f"STABLE {elapsed_stable_time:.1f}s"
                self.is_holding = False
        else:
            self.form_start_time = None
            self.is_holding = False
            self.status_text = "REST"
            self.current_color = COLOR_RED

        self.draw_static_hud(image)
        cv2.putText(image, f"Angle: {int(knee_angle)}", tuple(np.array(knee).astype(
            int)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_WHITE, 2, cv2.LINE_AA)

        return self.current_color

    def get_result(self):
        if self.total_hold_time > 0:
            return f"{self.total_hold_time:.1f} giây"
        return None
