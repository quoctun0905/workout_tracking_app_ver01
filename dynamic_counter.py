import cv2
import mediapipe as mp
import numpy as np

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
COLOR_WHITE = (255, 255, 255)

# --- BIẾN TOÀN CỤC CHO BỘ ĐẾM ---
counter = 0
stage = None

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

        current_pose_color = COLOR_GREEN

        try:
            landmarks = results.pose_landmarks.landmark

            shoulder = [landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                        landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
            elbow = [landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x,
                     landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y]
            wrist = [landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x,
                     landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y]

            angle = calculate_angle(shoulder, elbow, wrist)

            # --- 1. LOGIC MÀU SẮC (GIỮ NGUYÊN) ---
            if angle > 150:
                current_pose_color = COLOR_RED   # Duỗi -> Nghỉ
            else:
                current_pose_color = COLOR_GREEN  # Gập -> Hoạt động

            # --- 2. LOGIC ĐẾM REP (CHỖ NÀY LÀ NÃO BỘ NÈ) ---
            # Nếu tay duỗi quá 120 độ -> Đánh dấu là đang ở pha DOWN (Nghỉ)
            if angle > 150:
                stage = "DOWN"

            # Nếu tay gập sâu hơn 45 độ (lên đỉnh) VÀ trước đó đang ở pha DOWN
            # -> Đếm 1 rep và đổi trạng thái thành UP
            if angle < 60 and stage == 'DOWN':
                stage = "UP"
                counter += 1

            # Hiển thị số góc
            text_pos = tuple(np.multiply(
                elbow, [image.shape[1], image.shape[0]]).astype(int))
            cv2.putText(image, str(int(angle)),
                        text_pos,
                        cv2.FONT_HERSHEY_SIMPLEX, 1, COLOR_WHITE, 2, cv2.LINE_AA)

        except:
            pass

        # --- 3. RENDER BẢNG HIỂN THỊ (HUD) ---
        # Vẽ khung nền màu cam/đen trên góc trái
        cv2.rectangle(image, (0, 0), (280, 73), (40, 40, 40), -1)

        # In chữ 'REPS'
        cv2.putText(image, 'REPS', (15, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(counter),
                    (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)

        # In chữ 'STAGE'
        cv2.putText(image, 'STAGE', (120, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(image, str(stage),
                    (120, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2, cv2.LINE_AA)

        # Vẽ khung xương
        if results.pose_landmarks:
            mp_drawing.draw_landmarks(
                image,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                mp_drawing.DrawingSpec(
                    color=current_pose_color, thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(
                    color=current_pose_color, thickness=2, circle_radius=2)
            )

        cv2.imshow('AI Martial Arts Vision - Bicep Rep Counter', image)

        if cv2.waitKey(10) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
