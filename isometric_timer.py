import cv2
import mediapipe as mp
import numpy as np
import time

mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose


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

# --- BIẾN CÀI ĐẶT ---
STABILIZE_THRESHOLD = 1.0  # Tăng thời gian yêu cầu ổn định lên 1 giây

# --- CÁC BIẾN QUẢN LÝ THỜI GIAN ---
total_hold_time = 0.0
is_holding = False
hold_start_time = None
form_start_time = None

cap = cv2.VideoCapture(0)

with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = pose.process(image)

        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        current_pose_color = COLOR_RED
        status_text = "REST"

        h, w, _ = image.shape

        try:
            landmarks = results.pose_landmarks.landmark

            hip = [landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].x *
                   w, landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y * h]
            knee = [landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].x *
                    w, landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value].y * h]
            ankle = [landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].x *
                     w, landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value].y * h]

            knee_angle = calculate_angle(hip, knee, ankle)

            shin_length = np.sqrt(
                (ankle[0] - knee[0])**2 + (ankle[1] - knee[1])**2)
            hip_height = ankle[1] - hip[1]

            is_angle_correct = 70 <= knee_angle <= 130
            is_height_correct = (
                0.5 * shin_length) < hip_height < (1.5 * shin_length)

            in_correct_form = is_angle_correct and is_height_correct

            # --- LOGIC DEBOUNCE ĐÃ ĐƯỢC NÂNG CẤP ---
            if in_correct_form:
                if form_start_time is None:
                    form_start_time = time.time()

                elapsed_stable_time = time.time() - form_start_time

                # Nếu đã giữ vững qua mốc 1 giây
                if elapsed_stable_time >= STABILIZE_THRESHOLD:
                    current_pose_color = COLOR_GREEN
                    status_text = "HOLDING"

                    if not is_holding:
                        hold_start_time = time.time()
                        is_holding = True
                    else:
                        now = time.time()
                        total_hold_time += now - hold_start_time
                        hold_start_time = now
                else:
                    # Nếu đang trong giai đoạn 1 giây thử thách
                    current_pose_color = COLOR_ORANGE
                    # Cập nhật status text để hiển thị % hoàn thành quá trình ổn định
                    status_text = f"STABLE {elapsed_stable_time:.1f}s"
                    is_holding = False
            else:
                # Trạng thái nghỉ hoặc sai form
                current_pose_color = COLOR_RED
                status_text = "REST"
                form_start_time = None
                is_holding = False
            # ----------------------------------------

            cv2.putText(image, f"Angle: {int(knee_angle)}", tuple(np.array(knee).astype(
                int)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_WHITE, 2, cv2.LINE_AA)
            ratio = hip_height / shin_length if shin_length > 0 else 0
            cv2.putText(image, f"Ratio: {ratio:.2f}", tuple(np.array(hip).astype(
                int)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)

        except:
            current_pose_color = COLOR_RED
            status_text = "REST"
            form_start_time = None
            is_holding = False

        # --- RENDER HUD ---
        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)

        cv2.putText(image, 'HOLD TIME', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, f"{total_hold_time:.1f}s", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)

        cv2.putText(image, 'STATUS', (160, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        # Chỉnh lại cỡ chữ của status một chút để vừa với dòng chữ "STABLE 0.xs"
        cv2.putText(image, status_text, (160, 60), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, current_pose_color, 2, cv2.LINE_AA)

        if results.pose_landmarks:
            mp_drawing.draw_landmarks(
                image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                mp_drawing.DrawingSpec(
                    color=current_pose_color, thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(
                    color=current_pose_color, thickness=2, circle_radius=2)
            )

        cv2.imshow('AI Martial Arts Vision - Debounced Isometric Timer', image)

        if cv2.waitKey(10) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
