import cv2

cap = cv2.VideoCapture('dataset/personnel-intrusion-detection/0_te10.mp4')   # 打开视频

# 方法1：跳转到指定帧号（例如第300帧）
cap.set(cv2.CAP_PROP_POS_FRAMES, 1)
ret, frame = cap.read()

# 方法2：跳转到指定时间（秒）（例如第10秒）
# fps = cap.get(cv2.CAP_PROP_FPS)
# cap.set(cv2.CAP_PROP_POS_MSEC, 10 * 1000)   # 毫秒
# ret, frame = cap.read()

if ret:
    cv2.imwrite('single_frame1.jpg', frame)   # 保存为图片
else:
    print("无法提取该帧")

cap.release()