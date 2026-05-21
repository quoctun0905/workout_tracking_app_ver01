import cv2
import mediapipe as mp
import numpy as np  # Thư viện toán học

# Khởi tạo MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

# Hàm tính góc giữa 3 điểm A (điểm đầu), B (điểm giữa - khớp), C (điểm cuối)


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

        # --- LOGIC ĐO GÓC BẮT ĐẦU TỪ ĐÂY ---
        try:
            landmarks = results.pose_landmarks.landmark

            # Lấy tọa độ Vai trái, Khuỷu tay trái, Cổ tay trái
            shoulder = [landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                        landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
            elbow = [landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].x,
                     landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value].y]
            wrist = [landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].x,
                     landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value].y]

            # Tính toán góc
            angle = calculate_angle(shoulder, elbow, wrist)

            # Hiển thị số đo góc trực tiếp lên vị trí khuỷu tay trái trên màn hình
            # Cần nhân tọa độ (đang ở dạng 0-1) với chiều dài và rộng của khung hình để render đúng vị trí
            text_pos = tuple(np.multiply(
                elbow, [image.shape[1], image.shape[0]]).astype(int))

            cv2.putText(image, str(int(angle)),
                        text_pos,
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2, cv2.LINE_AA)

        except:
            # Bỏ qua nếu camera không nhìn thấy đủ 3 khớp
            pass
        # -----------------------------------

        # Vẽ bộ xương
        if results.pose_landmarks:
            mp_drawing.draw_landmarks(
                image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        cv2.imshow('AI Martial Arts Vision - Phase 1', image)

        if cv2.waitKey(10) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
