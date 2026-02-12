import cv2
from ultralytics import YOLO
import serial
import time

# ===== TELEGRAM ADDITIONS (ASYNC + NO FREEZE) =====
import requests
import threading
from datetime import datetime

BOT_TOKEN = "8262915986:AAHnm69A0JODNTjYCq8bXV9OL_O_Y0zhYc4"   # 🔐 use NEW token
CHAT_ID = "5898763276"

def send_telegram_alert_with_image(frame):
    caption = (
        "🚨 THEFT ALERT 🚨\n"
        "Suspicious activity detected!\n"
        f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    try:
        # Encode image to JPEG in memory (NO disk write → no freeze)
        _, buffer = cv2.imencode(
            ".jpg",
            frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), 80]
        )

        files = {
            "photo": ("theft.jpg", buffer.tobytes())
        }

        data = {
            "chat_id": CHAT_ID,
            "caption": caption
        }

        requests.post(url, files=files, data=data, timeout=5)

    except:
        pass


def send_telegram_alert_with_image_async(frame):
    threading.Thread(
        target=send_telegram_alert_with_image,
        args=(frame.copy(),),
        daemon=True
    ).start()
# =================================================


def main():
    model = YOLO(r"C:\Users\govar\OneDrive\Desktop\Theft\runs\theft_v2\weights\best.pt")
    print("📌 CLASS NAMES USED IN MODEL:")
    print(model.names)

    # ---------- BUZZER SETUP ----------
    arduino = serial.Serial("COM3", 9600, timeout=1)
    time.sleep(2)

    ALERT_CLASSES = {
        "Theft - Person_Suspicious",
        "Theft-Person_Suspicious"
    }

    alarm_on = False
    image_sent = False   # 🔒 prevent duplicate images
    # ---------------------------------

    camera_index = 0
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # reduce lag

    if not cap.isOpened():
        print(f"Camera index {camera_index} not detected!")
        return

    print("Camera opened. Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        results = model(frame, stream=True, conf=0.25)

        annotated_frame = frame
        alert_detected = False

        for r in results:
            annotated_frame = r.plot()

            if r.boxes is not None:
                for cls_id in r.boxes.cls:
                    class_name = model.names[int(cls_id)]
                    if class_name in ALERT_CLASSES:
                        alert_detected = True

        # ---------- BUZZER + TELEGRAM IMAGE ----------
        if alert_detected and not alarm_on:
            arduino.write(b'1')   # 🔔 buzzer ON
            alarm_on = True

            if not image_sent:
                send_telegram_alert_with_image_async(frame)
                image_sent = True

        elif not alert_detected and alarm_on:
            arduino.write(b'0')   # 🔕 buzzer OFF
            alarm_on = False
            image_sent = False   # reset for next theft
        # --------------------------------------------

        cv2.imshow("YOLOv8 Theft Detection - Live Camera", annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # ---------- CLEANUP ----------
    arduino.write(b'0')
    arduino.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
